"""Rotas do fluxo da escola: professor registra, coordenação aprova e gera o documento."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Request

from app.routers.predicao import checar_coerencia
from app.chaves import CHAVES
from app.schemas import (Acesso, Aluno, Boletim, ChaveOcorrida, DadosEstudante, MudancaDeSituacao, PainelDeChaves, Documento, LoginCoordenacao, LoginProfessor,
                         NovoRegistro, PasseCoordenacao, PasseProfessor, Professor, Registro, RegistroEnviado,
                         Saida)

router = APIRouter(prefix="/v1", tags=["escola"])
MESES = {"fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12}


def _dono_do_passe(request: Request, authorization: str | None) -> dict | None:
    """O passe vem no cabeçalho: Authorization: Bearer <passe>. Devolve a pessoa e o papel dela."""
    passe = (authorization or "").removeprefix("Bearer ").strip()
    return request.app.state.sessoes.quem(passe) if passe else None


def coordenacao_logada(request: Request, authorization: str | None = Header(None)) -> dict:
    """Só a coordenação logada passa. Passe de professor não abre estas rotas."""
    pessoa = _dono_do_passe(request, authorization)
    if pessoa is None:
        raise HTTPException(401, "Faça o login da coordenação.")
    if pessoa["papel"] != "coordenacao":
        raise HTTPException(403, "Só a coordenação tem acesso a esta parte.")
    return pessoa


def professor_logado(request: Request, authorization: str | None = Header(None)) -> dict:
    pessoa = _dono_do_passe(request, authorization)
    if pessoa is None or pessoa["papel"] != "professor":
        raise HTTPException(401, "Faça o login do professor.")
    return pessoa


def conferir_login(request: Request, chave: tuple, autenticar):
    """Bloqueia depois de 5 senhas erradas seguidas (429); senão, autentica e conta o erro ou zera a conta."""
    tentativas = request.app.state.tentativas
    minutos = tentativas.minutos_de_bloqueio(chave)
    if minutos:
        raise HTTPException(429, f"Muitas senhas erradas. Tente de novo em {minutos} min.")
    pessoa = autenticar()
    if pessoa is None:
        tentativas.falhou(chave)
    else:
        tentativas.limpar(chave)
    return pessoa


def alguem_logado(request: Request, authorization: str | None = Header(None)) -> dict:
    """Professor ou coordenação: o cadastro dos alunos não fica aberto para quem não entrou."""
    pessoa = _dono_do_passe(request, authorization)
    if pessoa is None:
        raise HTTPException(401, "Faça o login para ver os alunos.")
    return pessoa


def _com_chaves(escola, registros: list[dict]) -> list[dict]:
    """Junta a cada relato os temas do banco de chaves e marca o alerta de perigo iminente."""
    por_registro = escola.chaves_por_registro()
    for reg in registros:
        achadas = por_registro.get(reg["id"], [])
        reg["chaves"] = [CHAVES[c["chave"]][0] for c in achadas]
        # O trecho que disparou cada chave: a tela do caso mostra o porquê ao lado do tema.
        reg["trechos"] = [{"id": c["id"], "nome": CHAVES[c["chave"]][0], "trecho": c["trecho"]} for c in achadas]
        reg["alerta"] = any(c["gravidade"] == "imediata" for c in achadas)
    return registros


def _nome_sem_titulo(nome: str) -> str:
    """Compara nomes sem ligar para maiúscula, espaço sobrando ou o título (Prof., Prof.ª)."""
    partes = nome.casefold().split()
    if partes and partes[0].startswith("prof"):
        partes = partes[1:]
    return " ".join(partes)


@router.get("/alunos", response_model=list[Aluno])
def listar_alunos(request: Request, quem: dict = Depends(alguem_logado)):
    """A coordenação vê a escola toda; o professor, só os alunos das turmas dele."""
    escola = request.app.state.escola
    if quem["papel"] == "professor":
        return escola.alunos(turmas=escola.turmas_do_professor(quem["id"]))
    return escola.alunos()


@router.get("/professores", response_model=list[Professor])
def listar_professores(request: Request):
    return request.app.state.escola.professores()


@router.get("/coordenacao", response_model=list[Professor])
def listar_coordenacao(request: Request):
    return request.app.state.escola.coordenacao()


@router.post("/coordenacao/login", response_model=PasseCoordenacao)
def login_coordenacao(login: LoginCoordenacao, request: Request):
    pessoa = conferir_login(request, ("coordenacao", login.coordenador_id),
                            lambda: request.app.state.escola.autenticar_coordenacao(login.coordenador_id, login.senha))
    if pessoa is None:
        raise HTTPException(401, "Coordenação ou senha incorretas.")
    passe, expira = request.app.state.sessoes.abrir({**pessoa, "papel": "coordenacao"})
    return PasseCoordenacao(passe=passe, nome=pessoa["nome"], expira_em=expira)


@router.post("/professores/login", response_model=PasseProfessor)
def login_professor(login: LoginProfessor, request: Request):
    pessoa = conferir_login(request, ("professor", login.professor_id),
                            lambda: request.app.state.escola.autenticar(login.professor_id, login.senha))
    if pessoa is None:
        # Mesma resposta para professor inexistente e senha errada: não revela quem existe.
        raise HTTPException(401, "Professor ou senha incorretos.")
    passe, expira = request.app.state.sessoes.abrir({**pessoa, "papel": "professor"})
    return PasseProfessor(passe=passe, nome=pessoa["nome"], expira_em=expira)


@router.post("/registros", response_model=RegistroEnviado, status_code=201)
def registrar(novo: NovoRegistro, request: Request, professor: dict = Depends(professor_logado)):
    """O professor entrou com a senha, escreve o acompanhamento e assina com o nome completo."""
    if _nome_sem_titulo(novo.nome_completo) != _nome_sem_titulo(professor["nome"]):
        raise HTTPException(403, "O nome digitado não confere com o professor que entrou. Nada foi enviado.")
    aluno = request.app.state.escola.aluno(novo.aluno_id)
    if aluno is None:
        raise HTTPException(404, f"Aluno {novo.aluno_id} não encontrado.")
    if aluno["turma"] not in request.app.state.escola.turmas_do_professor(professor["id"]):
        raise HTTPException(403, "Este aluno não é de uma turma sua. Nada foi enviado.")
    # O modelo recebe só os dados acadêmicos: nunca o nome, nunca o texto do professor.
    dados = DadosEstudante(**aluno["dados"])
    checar_coerencia(dados)
    predicao = request.app.state.modelo.prever(dados)
    registro = request.app.state.escola.novo_registro(
        novo.aluno_id, professor["nome"], novo.acompanhamento, predicao.model_dump(), novo.idioma)
    request.app.state.escola.registrar_acesso(novo.aluno_id, registro["id"], "relatorio_enviado", professor["nome"])
    return RegistroEnviado(id=registro["id"], status=registro["status"],
                           mensagem="Relatório enviado à coordenação.")


@router.get("/registros", response_model=list[Registro])
def listar_registros(request: Request, status: str | None = None, quem: dict = Depends(coordenacao_logada)):
    if status not in (None, "aguardando_coordenacao", "aprovado"):
        raise HTTPException(400, "status deve ser 'aguardando_coordenacao' ou 'aprovado'.")
    escola = request.app.state.escola
    registros = escola.registros(status)
    # A fila já mostra o nível de risco de cada aluno: cada um que aparece nela vai para a trilha.
    for reg in registros:
        escola.registrar_acesso(reg["aluno_id"], reg["id"], "fila_vista", quem["nome"])
    return _com_chaves(escola, registros)


@router.get("/registros/{registro_id}", response_model=Registro)
def abrir_ficha(registro_id: int, request: Request, quem: dict = Depends(coordenacao_logada)):
    """Abre a ficha completa de um registro. Cada abertura fica na trilha de auditoria."""
    escola = request.app.state.escola
    reg = escola.registro(registro_id)
    if reg is None:
        raise HTTPException(404, f"Registro {registro_id} não encontrado.")
    escola.registrar_acesso(reg["aluno_id"], registro_id, "ficha_aberta", quem["nome"])
    return _com_chaves(escola, [reg])[0]


@router.get("/alunos/{aluno_id}/chaves", response_model=list[ChaveOcorrida])
def chaves_do_aluno(aluno_id: str, request: Request, quem: dict = Depends(coordenacao_logada)):
    """As chaves do aluno ao longo do tempo, com o trecho do relato e a situação de cada uma."""
    escola = request.app.state.escola
    if escola.aluno(aluno_id) is None:
        raise HTTPException(404, f"Aluno {aluno_id} não encontrado.")
    escola.registrar_acesso(aluno_id, None, "chaves_vistas", quem["nome"])
    return escola.chaves_do_aluno(aluno_id)


@router.post("/chaves/{chave_id}/situacao", response_model=ChaveOcorrida)
def mudar_situacao(chave_id: int, mudanca: MudancaDeSituacao, request: Request,
                   quem: dict = Depends(coordenacao_logada)):
    """A coordenação marca a situação como solucionada, descarta a chave que o motor errou ou reabre."""
    escola = request.app.state.escola
    c = escola.chave(chave_id)
    if c is None:
        raise HTTPException(404, f"Chave {chave_id} não encontrada.")
    escola.registrar_acesso(c["aluno_id"], c["registro_id"], f"chave_{mudanca.situacao}", quem["nome"])
    return escola.mudar_situacao(chave_id, mudanca.situacao, quem["nome"])


@router.get("/indicadores/chaves", response_model=PainelDeChaves)
def painel_de_chaves(request: Request, ano: int | None = None, quem: dict = Depends(coordenacao_logada)):
    """A vista da escola: quantas vezes cada chave apareceu em cada mês letivo. Nenhum nome, nenhum relato."""
    ano = ano or date.today().year
    contagem = {(r["chave"], r["mes"]): r["n"] for r in request.app.state.escola.contagem_de_chaves(ano)}
    series = []
    for chave, (nome, gravidade, _) in CHAVES.items():
        por_mes = [contagem.get((chave, numero), 0) for numero in MESES.values()]
        series.append({"chave": chave, "nome": nome, "gravidade": gravidade, "por_mes": por_mes, "total": sum(por_mes)})
    return PainelDeChaves(ano_letivo=ano, meses=list(MESES), chaves=series)


@router.get("/alunos/{aluno_id}/acessos", response_model=list[Acesso])
def listar_acessos(aluno_id: str, request: Request, quem: dict = Depends(coordenacao_logada)):
    """Trilha de auditoria do aluno: quem enviou, abriu, aprovou ou gerou documento, e quando.

    Ver a trilha também fica gravado; aparece na próxima consulta.
    """
    escola = request.app.state.escola
    if escola.aluno(aluno_id) is None:
        raise HTTPException(404, f"Aluno {aluno_id} não encontrado.")
    trilha = escola.acessos(aluno_id)
    escola.registrar_acesso(aluno_id, None, "historico_aberto", quem["nome"])
    return trilha


@router.get("/alunos/{aluno_id}/boletim", response_model=Boletim)
def boletim(aluno_id: str, request: Request, quem: dict = Depends(coordenacao_logada)):
    """Boletim do ano letivo, mês a mês, em dois semestres. Abrir o boletim também fica na trilha."""
    escola = request.app.state.escola
    b = escola.boletim(aluno_id)
    if b is None:
        raise HTTPException(404, f"Boletim do aluno {aluno_id} não encontrado.")
    def media(notas):
        com_nota = [n for n in notas if n is not None]
        return round(sum(com_nota) / len(com_nota), 1) if com_nota else None

    semestres = (range(0, 5), range(5, 10))  # fevereiro a junho; agosto a dezembro
    corte, linha = b["media_aprovacao"], []
    for d in b["disciplinas"]:
        m = media(d["notas"])
        if m is None:
            situacao = "sem nota"
        elif b["fechado"]:
            situacao = "aprovado" if m >= corte else "em recuperação"
        else:
            situacao = "acima da média" if m >= corte else "abaixo da média"
        linha.append({**d, "medias_semestre": [media([d["notas"][i] for i in s]) for s in semestres],
                      "media_ano": m, "total_faltas": sum(f for f in d["faltas"] if f is not None),
                      "situacao": situacao})
    todas = lambda i: [d["notas"][i] for d in b["disciplinas"]]
    medias_mes = [media(todas(i)) for i in range(10)]
    medias_semestre = [media([n for i in s for n in todas(i)]) for s in semestres]
    meses_com_aula = sum(f is not None for f in b["disciplinas"][0]["faltas"])
    aulas = b["aulas_por_mes"] * meses_com_aula * len(b["disciplinas"])
    frequencia = round(100 * (1 - sum(d["total_faltas"] for d in linha) / aulas))
    atualizado = date.fromisoformat(b["atualizado_em"])
    mes_atual = next((i for i, nome in enumerate(b["meses"]) if MESES[nome] == atualizado.month), None)
    escola.registrar_acesso(aluno_id, None, "boletim_aberto", quem["nome"])
    return Boletim(aluno_id=aluno_id, ano_letivo=b["ano_letivo"], meses=b["meses"],
                   mes_atual=None if b["fechado"] else mes_atual, atualizado_em=atualizado, fechado=b["fechado"],
                   media_aprovacao=corte, disciplinas=linha, medias_mes=medias_mes,
                   medias_semestre=medias_semestre, frequencia=frequencia, fonte=b["fonte"])


@router.post("/registros/{registro_id}/aprovar", response_model=Registro)
def aprovar(registro_id: int, request: Request, quem: dict = Depends(coordenacao_logada)):
    escola = request.app.state.escola
    reg = escola.registro(registro_id)
    if reg is None:
        raise HTTPException(404, f"Registro {registro_id} não encontrado.")
    if reg["status"] == "aprovado":
        raise HTTPException(400, f"Registro {registro_id} já foi aprovado.")
    escola.registrar_acesso(reg["aluno_id"], registro_id, "aprovado", quem["nome"])
    return escola.aprovar(registro_id, quem["nome"])


@router.get("/registros/{registro_id}/documento", response_model=Documento)
def documento(registro_id: int, request: Request, modelo: Literal["convite", "convite_boletim"] = "convite",
              quem: dict = Depends(coordenacao_logada)):
    """Convite para a conversa com o responsável: só sai depois da aprovação.

    O relato do professor e a previsão ficam no banco, na ficha do aluno; não vão para a família.
    """
    escola = request.app.state.escola
    reg = escola.registro(registro_id)
    if reg is None:
        raise HTTPException(404, f"Registro {registro_id} não encontrado.")
    if reg["status"] != "aprovado":
        raise HTTPException(400, "O documento só sai depois da aprovação da coordenação.")
    aluno = escola.aluno(reg["aluno_id"])
    escola.registrar_acesso(reg["aluno_id"], registro_id, "documento_gerado", quem["nome"])
    # O convite é só a formalidade. O boletim, quando vai, vai como anexo, à parte do texto.
    ano, mes, dia = reg["aprovado_em"][:10].split("-")
    texto = (
        f"Prezada família de {aluno['nome']} ({aluno['turma']}),\n\n"
        f"Queremos marcar uma conversa com vocês sobre o ano de {aluno['nome']} na escola.\n\n"
        f"É um encontro para trocar impressões e combinar juntos como apoiar {aluno['nome']} daqui para frente. "
        f"Fiquem à vontade para sugerir o dia e o horário que forem melhores.\n\n"
        f"Até breve,\n"
        f"Coordenação ({reg['aprovado_por']}), {dia}/{mes}/{ano}"
    )
    return Documento(registro_id=registro_id, para=aluno["email_responsavel"],
                     assunto=f"Acompanhamento de {aluno['nome']}", texto=texto,
                     anexo="boletim" if modelo == "convite_boletim" else None)


@router.post("/registros/{registro_id}/saida", response_model=Saida, status_code=201)
def registrar_saida(registro_id: int, saida: Saida, request: Request, quem: dict = Depends(coordenacao_logada)):
    """A tela avisa quando a coordenação imprime o documento ou abre o e-mail para o responsável."""
    escola = request.app.state.escola
    reg = escola.registro(registro_id)
    if reg is None:
        raise HTTPException(404, f"Registro {registro_id} não encontrado.")
    if reg["status"] != "aprovado":
        raise HTTPException(400, "O documento só sai depois da aprovação da coordenação.")
    escola.registrar_acesso(reg["aluno_id"], registro_id, saida.tipo, quem["nome"])
    return saida
