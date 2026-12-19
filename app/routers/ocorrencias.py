"""O banco de ocorrências da escola, encaminhar e notificar a entidade.

Entra no banco, sozinho, todo relato com chave imediata aberta (ameaça, arma, fala em se machucar,
desmaio, febre alta): em emergência ninguém espera. O resto entra quando a coordenação encaminha.
A coordenação manda o banco ao centro da entidade (rota /v1/centro); lá ficam os profissionais, a
administração e a trilha de quem viu cada caso.
"""
from fastapi import APIRouter, Depends, HTTPException, Request

from app.routers.escola import coordenacao_logada
from app.schemas import Encaminhar, Ocorrencia

router = APIRouter(prefix="/v1", tags=["ocorrencias"])


@router.get("/ocorrencias", response_model=list[Ocorrencia])
def banco_de_ocorrencias(request: Request, quem: dict = Depends(coordenacao_logada)):
    """A pauta da entidade: imediata primeiro, depois saúde, depois o resto. Cada caso visto vai para a trilha."""
    escola = request.app.state.escola
    casos = escola.banco_de_ocorrencias()
    for c in casos:
        escola.registrar_acesso(c["matricula"], c["registro_id"], "banco_visto", quem["nome"])
    return casos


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
