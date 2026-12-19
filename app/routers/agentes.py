"""Rotas dos agentes: a pauta da coordenação, o alerta de cenário e a tradução do relato."""
import os
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request

from app.agentes import cenario, coordenacao, guarda, kmd, modelo, padroes
from app.agentes.esquemas import AlertaDeCenario, PautaDaCoordenacao, PedidoDeTraducao, Traducao
from app.routers.clima import _previsao
from app.routers.escola import alguem_logado, coordenacao_logada

router = APIRouter(prefix="/v1/agentes", tags=["agentes"])

INSTRUCAO_DE_TRADUCAO = ("Translate the teacher's report in 'texto' from '{de}' to '{para}' (pt = Portuguese, "
                         "en = English, sw = Swahili). Keep names, dates and facts exactly as written. Do not add, "
                         "remove or interpret anything. Answer with the translation only.")


def _nomes_do_cadastro(escola) -> list[str]:
    """Todo nome que o texto do modelo não pode trazer: alunos, professores e coordenação."""
    return ([a["nome"] for a in escola.alunos()] + [p["nome"] for p in escola.professores()]
            + [c["nome"] for c in escola.coordenacao()])


def _idioma(idioma: str | None) -> str:
    escolhido = (idioma or os.getenv("CEF_IDIOMA", "pt")).lower()
    return escolhido if escolhido in ("pt", "en") else "pt"


CANAIS = ("whatsapp", "sms", "email", "nenhum")


def _canal() -> str:
    """O canal com que a coordenação avisa a entidade, escolhido pela organização no .env.
    Sem escolha (ou com um valor desconhecido) fica "nenhum": a tela só mostra o texto para copiar."""
    escolhido = os.getenv("CEF_CANAL", "nenhum").strip().lower()
    return escolhido if escolhido in CANAIS else "nenhum"


def _local() -> str:
    return os.getenv("CEF_LOCAL_DO_CENARIO", "quenia").lower()


def _avisos_da_escola(escola, idioma: str) -> list[dict]:
    """Fome coletiva e, onde há malária, o lembrete depois da chuva forte. Falha da fonte não derruba a pauta."""
    avisos, local = [], _local()
    humana = padroes.leitura_humana(escola, idioma)
    if humana:
        avisos.append(humana)
    if local in padroes.LOCAIS_COM_MALARIA:
        try:
            padroes.guardar_chuvas(escola, local, kmd.chuvas_recentes(*cenario.coordenadas_da_escola()))
        except Exception as erro:  # sem rede, feed fora do ar ou coordenadas faltando
            texto = (f"Official rain source unavailable now ({type(erro).__name__}): the malaria reminder uses only "
                     "the alerts already saved." if idioma == "en" else
                     f"Fonte oficial de chuva indisponível agora ({type(erro).__name__}): o lembrete da malária usa "
                     "só os alertas já guardados.")
            avisos.append({"tipo": "fonte_indisponivel", "ate": None, "texto": texto})
        lembrete = padroes.lembrete_malaria(escola, local, idioma)
        if lembrete:
            avisos.append(lembrete)
    fome = padroes.fome_coletiva(escola, idioma)
    if fome:
        avisos.append(fome)
    return avisos


@router.get("/configuracao")
def configuracao(quem: dict = Depends(alguem_logado)):
    """O que a tela precisa saber do .env: o local (o painel de mar e chuva existe para o Quênia)
    se a tradução está ligada (só com modelo local) e o canal de contato da organização. Nenhuma chave ou segredo sai daqui."""
    return {"local": _local(), "painel_mar_e_chuva": _local() == "quenia",
            "texto_escrito_por": modelo.assinatura(), "traducao": modelo.provedor() != "nenhum" and modelo.eh_local(),
            "local_first": modelo.eh_local(), "canal": _canal()}


@router.get("/coordenacao", response_model=PautaDaCoordenacao)
def pauta_da_coordenacao(request: Request, idioma: Literal["pt", "en"] | None = None,
                         quem: dict = Depends(coordenacao_logada)):
    """A pauta da semana: casos em ordem de prioridade, alertas, encaminhamentos e os padrões da escola."""
    escola = request.app.state.escola
    pauta = coordenacao.pauta(escola, _nomes_do_cadastro(escola), _idioma(idioma))
    for aluno_id in pauta.pop("_alunos_na_pauta"):
        escola.registrar_acesso(aluno_id, None, "pauta_do_agente", quem["nome"])
    pauta["avisos_da_escola"] = _avisos_da_escola(escola, _idioma(idioma))
    return pauta


@router.get("/cenario", response_model=AlertaDeCenario)
def alerta_de_cenario(request: Request, idioma: Literal["pt", "en"] | None = None,
                      quem: dict = Depends(alguem_logado)):
    """O alerta coletivo do tempo. Professor e coordenação veem o mesmo comunicado. Se a fonte falhar,
    vale o último quadro guardado, com a hora da leitura; sem nenhum guardado, 503."""
    local, escola = _local(), request.app.state.escola
    lido_em = None
    adaptador = cenario.LOCAIS.get(local)
    if adaptador is None:
        raise HTTPException(501, f"Sem fonte oficial de avisos para '{local}'. "
                                 "Falta o adaptador desse lugar em app/agentes/cenario.py.")
    try:
        quadro = adaptador(lambda: _previsao(request))
    except cenario.FaltaConfigurar as erro:
        raise HTTPException(501, str(erro))
    except HTTPException:
        raise
    except Exception as erro:  # rede, tempo esgotado ou formato novo na fonte
        guardado = cenario.ultimo(escola, local)
        if guardado is None:
            raise HTTPException(503, f"Avisos oficiais indisponíveis agora ({type(erro).__name__}).")
        quadro, lido_em = guardado
    else:
        cenario.guardar_ultimo(escola, local, quadro)
    resposta = cenario.alerta(quadro, len(escola.professores()), _nomes_do_cadastro(escola), _idioma(idioma))
    resposta["lido_em"] = lido_em
    return resposta


@router.post("/traducao", response_model=Traducao)
def traduzir_relato(pedido: PedidoDeTraducao, request: Request, quem: dict = Depends(coordenacao_logada)):
    """Traduz o relato para a coordenação. SÓ com modelo local (Ollama, ou compatível em localhost): o relato
    tem nome e situação do aluno e não sai da máquina. Com modelo na nuvem ou sem modelo, vale o original."""
    if modelo.provedor() == "nenhum" or not modelo.eh_local():
        raise HTTPException(409, "Tradução desligada: só funciona com modelo local (Ollama ou compatível em localhost), porque o relato "
                                 "não sai da máquina. Leia o original.")
    escola = request.app.state.escola
    reg = escola.registro(pedido.registro_id)
    if reg is None:
        raise HTTPException(404, f"Registro {pedido.registro_id} não encontrado.")
    if reg["idioma"] == pedido.para:
        raise HTTPException(400, "O relato já está nesse idioma.")
    texto = modelo.escrever(INSTRUCAO_DE_TRADUCAO.format(de=reg["idioma"], para=pedido.para),
                            {"texto": reg["acompanhamento"]})
    if not texto or len(texto) > guarda.MAX_CARACTERES:
        raise HTTPException(503, "O modelo local não respondeu. Leia o original.")
    escola.registrar_acesso(reg["aluno_id"], reg["id"], "relato_traduzido", quem["nome"])
    return Traducao(registro_id=reg["id"], de=reg["idioma"], para=pedido.para, texto=texto,
                    traduzido_por=modelo.assinatura(),
                    aviso="Tradução automática. Na dúvida, vale o original do professor.")
