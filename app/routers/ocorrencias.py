"""O banco de ocorrências da escola, encaminhar e notificar a entidade.

Entra no banco, sozinho, todo relato com chave imediata aberta (ameaça, arma, fala em se machucar,
desmaio, febre alta): em emergência ninguém espera. O resto entra quando a coordenação encaminha.
A coordenação manda o banco ao centro da entidade (rota /v1/centro); lá ficam os profissionais, a
administração e a trilha de quem viu cada caso.
"""
from fastapi import APIRouter, Depends, HTTPException, Request

from app import corneteiro
from app.routers.escola import coordenacao_logada
from app.schemas import Assumido, Encaminhar, Ocorrencia, Sino

router = APIRouter(prefix="/v1", tags=["ocorrencias"])


@router.get("/ocorrencias", response_model=list[Ocorrencia])
def banco_de_ocorrencias(request: Request, quem: dict = Depends(coordenacao_logada)):
    """A pauta da entidade: imediata primeiro, depois saúde, depois o resto. Cada caso visto vai para a trilha."""
    escola = request.app.state.escola
    casos = escola.banco_de_ocorrencias()
    for c in casos:
        escola.registrar_acesso(c["matricula"], c["registro_id"], "banco_visto", quem["nome"])
    return casos


@router.get("/corneteiro", response_model=list[Sino])
def sino(request: Request, quem: dict = Depends(coordenacao_logada)):
    """Os casos graves em aberto. A tela pergunta a cada 10 segundos; sem nome de aluno, não vai para a trilha."""
    return corneteiro.avisos(request.app.state.escola.imediatos_em_aberto())


@router.post("/registros/{registro_id}/assumir", response_model=Assumido)
def assumir(registro_id: int, request: Request, quem: dict = Depends(coordenacao_logada)):
    """"Está comigo": o sino deste caso cala, o aviso fica até encaminhar ou rever, e a trilha guarda quem assumiu. Vale o primeiro."""
    escola = request.app.state.escola
    reg = escola.registro(registro_id)
    if reg is None:
        raise HTTPException(404, f"Registro {registro_id} não encontrado.")
    if not escola.tem_chave_imediata(registro_id):
        raise HTTPException(409, "Este relato não é um caso imediato.")
    dono, novo = escola.assumir(registro_id, quem["nome"])
    if novo:
        escola.registrar_acesso(reg["aluno_id"], registro_id, "caso_assumido", quem["nome"])
    return dono


@router.post("/registros/{registro_id}/encaminhar", response_model=list[Ocorrencia])
def encaminhar(registro_id: int, pedido: Encaminhar, request: Request, quem: dict = Depends(coordenacao_logada)):
    """A coordenação manda o caso para o banco da entidade ou para o profissional de saúde."""
    escola = request.app.state.escola
    reg = escola.registro(registro_id)
    if reg is None:
        raise HTTPException(404, f"Registro {registro_id} não encontrado.")
    escola.encaminhar(registro_id, reg["aluno_id"], pedido.destino, quem["nome"])
    escola.registrar_acesso(reg["aluno_id"], registro_id, f"encaminhado_{pedido.destino}", quem["nome"])
    return [c for c in escola.banco_de_ocorrencias() if c["registro_id"] == registro_id]


@router.post("/registros/{registro_id}/notificacao", status_code=204)
def notificacao(registro_id: int, request: Request, quem: dict = Depends(coordenacao_logada)):
    """A tela avisa quando a coordenação abre a notificação para a entidade, pelo canal da organização. Fica na trilha."""
    escola = request.app.state.escola
    reg = escola.registro(registro_id)
    if reg is None:
        raise HTTPException(404, f"Registro {registro_id} não encontrado.")
    escola.registrar_acesso(reg["aluno_id"], registro_id, "notificacao_aberta", quem["nome"])
