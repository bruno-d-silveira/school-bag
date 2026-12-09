"""Centro da entidade: a API onde a administração registra escolas, alunos, responsáveis,
consentimentos e funcionários, com o banco cifrado e cada ação na trilha.

Rodar:   uvicorn centro.main:app --port 8030
Swagger: http://127.0.0.1:8030/docs  (botão "Authorize": cole o passe do login)

Antes da primeira vez: CEF_CENTRO_CHAVE no .env e `python -m centro.primeiro_acesso` para criar a
primeira pessoa da administração.
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

import json

from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile
import csv
import io

from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.agentes.modelo import carregar_env
from app.seguranca import TentativasDeLogin
from app.sessoes import Sessoes
from centro import agente
from centro import schemas as s
from centro.banco import AssinaturaNaoConfere, Centro, Recusado, agora

RAIZ = Path(__file__).resolve().parents[1]
carregar_env(RAIZ / ".env")


def abrir_centro() -> Centro:
    caminho = Path(os.getenv("CEF_CENTRO_BANCO") or RAIZ / "data" / "centro.db")
    return Centro(caminho, os.getenv("CEF_CENTRO_CHAVE", ""))


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.centro = abrir_centro()
    app.state.centro.preparar()  # sem chave, ou com a chave errada, o centro não sobe
    app.state.sessoes = Sessoes()
    app.state.tentativas = TentativasDeLogin()
    yield
    app.state.centro.fechar()


app = FastAPI(
    title="Centro da entidade",
    description="Registro declarado de escolas, alunos, responsáveis, consentimentos e funcionários. "
                "Banco cifrado (SQLCipher); toda ação vai para a trilha. Kenya Data Protection Act 2019, seção 33.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.exception_handler(Recusado)
async def recusado(_: Request, erro: Recusado):
    return JSONResponse(status_code=422, content={"detail": str(erro)})


@app.exception_handler(AssinaturaNaoConfere)
async def assinatura(_: Request, erro: AssinaturaNaoConfere):
    return JSONResponse(status_code=401, content={"detail": str(erro)})


@app.exception_handler(LookupError)
async def nao_achado(_: Request, erro: LookupError):
    return JSONResponse(status_code=404, content={"detail": str(erro)})


def agora_data() -> str:
    return agora()[:10]


# ---------- quem está pedindo ----------

_bearer = HTTPBearer(auto_error=False, description="O passe que o POST /v1/login devolve.")


def logado(request: Request, cred: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> dict:
    pessoa = request.app.state.sessoes.quem(cred.credentials) if cred else None
    if pessoa is None:
        raise HTTPException(401, "Faça o login: passe ausente ou vencido.")
    atual = request.app.state.centro.funcionario(pessoa["id"])
    if atual is None or not atual["ativo"]:
        raise HTTPException(401, "Acesso revogado.")
    return pessoa


def administracao(pessoa: dict = Depends(logado)) -> dict:
    if pessoa["papel"] != "administracao":
        raise HTTPException(403, "Só a administração faz isso.")
    return pessoa


def gestao(pessoa: dict = Depends(logado)) -> dict:
    """Administração e proteção de dados: o registro, a trilha e o livro. O profissional vê só os casos."""
    if pessoa["papel"] not in ("administracao", "protecao_de_dados"):
        raise HTTPException(403, "O profissional vê só os casos.")
    return pessoa


def centro(request: Request) -> Centro:
    return request.app.state.centro


# ---------- rotas ----------

PAINEL = Path(__file__).parent / "painel.html"


@app.get("/", include_in_schema=False)
def inicio():
    return RedirectResponse("/painel")


@app.get("/painel", include_in_schema=False)
def painel():
    """O painel da administração: a mesma API, em tela. O Swagger continua em /docs."""
    return FileResponse(PAINEL, media_type="text/html; charset=utf-8")


@app.get("/health")
def saude(c: Centro = Depends(centro)):
    return {"status": "ok", "banco_cifrado": True, "cifra": f"SQLCipher {c.versao_da_cifra()}"}


@app.post("/v1/login", response_model=s.Passe, tags=["acesso"])
def login(dados: s.Login, request: Request, c: Centro = Depends(centro)):
    chave = ("centro", dados.funcionario_id)
    tentativas = request.app.state.tentativas
    if minutos := tentativas.minutos_de_bloqueio(chave):
        raise HTTPException(429, f"Muitas senhas erradas. Tente de novo em {minutos} min.")
    pessoa = c.autenticar(dados.funcionario_id, dados.senha)
    if pessoa is None:
        tentativas.falhou(chave)
        raise HTTPException(401, "Funcionário ou senha não conferem.")
    tentativas.limpar(chave)
    passe, expira = request.app.state.sessoes.abrir(pessoa)
    c.anotar(pessoa["id"], "entrou", "centro")
    return s.Passe(passe=passe, nome=pessoa["nome"], papel=pessoa["papel"], expira_em=expira)


@app.get("/v1/funcionarios", response_model=list[s.Funcionario], tags=["funcionários"])
def listar_funcionarios(_: dict = Depends(gestao), c: Centro = Depends(centro)):
    return c.funcionarios()


@app.post("/v1/funcionarios", response_model=s.Funcionario, status_code=201, tags=["funcionários"])
def cadastrar_funcionario(dados: s.NovoFuncionario, eu: dict = Depends(administracao), c: Centro = Depends(centro)):
    return c.novo_funcionario(dados.nome, dados.papel, dados.senha, por=eu["id"])


@app.patch("/v1/funcionarios/{funcionario_id}", response_model=s.Funcionario, tags=["funcionários"])
def mudar_funcionario(funcionario_id: str, dados: s.MudarAtivo, eu: dict = Depends(administracao),
                      c: Centro = Depends(centro)):
    return c.mudar_funcionario(funcionario_id, dados.ativo, por=eu["id"])


@app.get("/v1/escolas", response_model=list[s.Escola], tags=["escolas"])
def listar_escolas(_: dict = Depends(gestao), c: Centro = Depends(centro)):
    return c.escolas()


@app.post("/v1/escolas", response_model=s.EscolaRegistrada, status_code=201, tags=["escolas"])
def registrar_escola(dados: s.NovaEscola, eu: dict = Depends(administracao), c: Centro = Depends(centro)):
    escola, chave = c.nova_escola(dados.nome, dados.local, por=eu["id"])
    return s.EscolaRegistrada(escola=escola, chave=chave)


@app.post("/v1/escolas/{escola_id}/chave", response_model=s.EscolaRegistrada, tags=["escolas"])
def trocar_chave_da_escola(escola_id: str, eu: dict = Depends(administracao), c: Centro = Depends(centro)):
    """Chave nova para a mesma escola, com o mesmo código. A antiga para de valer na hora."""
    escola, chave = c.trocar_chave_da_escola(escola_id, por=eu["id"])
    return s.EscolaRegistrada(escola=escola, chave=chave)


@app.patch("/v1/escolas/{escola_id}", response_model=s.Escola, tags=["escolas"])
def mudar_escola(escola_id: str, dados: s.MudarAtivo, eu: dict = Depends(administracao), c: Centro = Depends(centro)):
    return c.mudar_escola(escola_id, dados.ativo, por=eu["id"])


@app.get("/v1/alunos", response_model=list[s.AlunoNaLista], tags=["alunos"])
def listar_alunos(escola_id: str | None = None, eu: dict = Depends(gestao), c: Centro = Depends(centro)):
    c.anotar(eu["id"], "listou_alunos", escola_id or "todas as escolas")
    return c.alunos(escola_id)


@app.post("/v1/alunos", response_model=s.Aluno, status_code=201, tags=["alunos"])
def registrar_aluno(dados: s.NovoAluno, eu: dict = Depends(administracao), c: Centro = Depends(centro)):
    responsavel = dados.responsavel.model_dump() if dados.responsavel else None
    return c.novo_aluno(dados.escola_id, dados.matricula, dados.nome, dados.nascimento, responsavel,
                        dados.finalidades, por=eu["id"])


@app.get("/v1/alunos/{aluno_id}", response_model=s.Aluno, tags=["alunos"])
def ver_aluno(aluno_id: int, eu: dict = Depends(gestao), c: Centro = Depends(centro)):
    aluno = c.aluno(aluno_id)
    if aluno is None:
        raise HTTPException(404, "Aluno não encontrado.")
    c.anotar(eu["id"], "abriu_aluno", f"aluno {aluno_id}")
    return aluno


@app.post("/v1/alunos/{aluno_id}/responsaveis", response_model=s.Aluno, status_code=201, tags=["alunos"])
def registrar_responsavel(aluno_id: int, dados: s.NovoResponsavel, eu: dict = Depends(administracao),
                          c: Centro = Depends(centro)):
    return c.novo_responsavel(aluno_id, dados.model_dump(), por=eu["id"])


@app.post("/v1/alunos/{aluno_id}/consentimentos", response_model=s.Aluno, status_code=201, tags=["consentimento"])
def registrar_consentimento(aluno_id: int, dados: s.NovoConsentimento, eu: dict = Depends(administracao),
                            c: Centro = Depends(centro)):
    return c.consentir(aluno_id, dados.finalidade, dados.responsavel_id, por=eu["id"])


@app.post("/v1/consentimentos/{consentimento_id}/revogar", response_model=s.Aluno, tags=["consentimento"])
def revogar_consentimento(consentimento_id: int, eu: dict = Depends(administracao), c: Centro = Depends(centro)):
    return c.revogar(consentimento_id, por=eu["id"])


@app.get("/v1/trilha", response_model=list[s.LinhaDaTrilha], tags=["trilha"])
def ver_trilha(limite: int = 200, _: dict = Depends(gestao), c: Centro = Depends(centro)):
    return c.trilha(min(max(limite, 1), 1000))


# ---------- remessas das escolas (fase 2) ----------

@app.post("/v1/remessas", response_model=s.RemessaRecebida, tags=["remessas"])
def receber_pela_internet(remessa: s.Remessa, x_chave_da_escola: str = Header(..., description="A chave da escola."),
                          c: Centro = Depends(centro)):
    """A escola manda a remessa assinada, com a chave dela no cabeçalho X-Chave-Da-Escola."""
    escola = c.escola_da_chave(x_chave_da_escola)
    if escola is None:
        raise HTTPException(401, "Chave de escola desconhecida ou escola desligada.")
    return c.receber_remessa(remessa.model_dump(mode="json"), via="internet", por=escola["id"],
                             escola_que_mandou=escola["id"])


@app.post("/v1/remessas/pen-drive", response_model=s.RemessaRecebida, tags=["remessas"])
async def receber_do_pen_drive(arquivo: UploadFile = File(..., description="O .json que a escola gerou."),
                               eu: dict = Depends(administracao), c: Centro = Depends(centro)):
    """Escola sem internet: a administração sobe o arquivo do pen drive. A assinatura é conferida igual."""
    bruto = await arquivo.read(5_000_001)
    if len(bruto) > 5_000_000:
        raise HTTPException(413, "Arquivo maior que 5 MB.")
    try:
        remessa = s.Remessa.model_validate(json.loads(bruto.decode("utf-8")))
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as erro:
        raise HTTPException(422, "O arquivo não é uma remessa da escola.") from erro
    return c.receber_remessa(remessa.model_dump(mode="json"), via="pen_drive", por=eu["id"])


@app.get("/v1/remessas", response_model=list[s.RemessaRecebida], tags=["remessas"])
def listar_remessas(escola_id: str | None = None, _: dict = Depends(gestao), c: Centro = Depends(centro)):
    return c.remessas(escola_id)


@app.get("/v1/escolas/{escola_id}/numeros", response_model=s.NumerosDaEscola, tags=["escolas"])
def numeros_da_escola(escola_id: str, _: dict = Depends(gestao), c: Centro = Depends(centro)):
    if c.escola(escola_id) is None:
        raise HTTPException(404, "Escola não encontrada.")
    return c.numeros(escola_id)


@app.get("/v1/casos", response_model=list[s.Caso], tags=["casos"])
def listar_casos(escola_id: str | None = None, eu: dict = Depends(logado), c: Centro = Depends(centro)):
    c.anotar(eu["id"], "listou_casos", escola_id or "todas as escolas")
    return c.casos(escola_id)


@app.get("/v1/casos/{caso_id}", response_model=s.Caso, tags=["casos"])
def ver_caso(caso_id: int, eu: dict = Depends(logado), c: Centro = Depends(centro)):
    caso = c.caso(caso_id)
    if caso is None:
        raise HTTPException(404, "Caso não encontrado.")
    c.anotar(eu["id"], "abriu_caso", f"caso {caso_id} ({caso['escola_id']}, registro {caso['registro_id']})")
    return caso


# ---------- termo anual, livro de registro e pendências ----------

@app.post("/v1/alunos/{aluno_id}/renovacao", response_model=s.Aluno, status_code=201, tags=["consentimento"])
def renovar_termo(aluno_id: int, dados: s.Renovacao, eu: dict = Depends(administracao), c: Centro = Depends(centro)):
    """O termo de adesão do novo ano letivo, assinado de novo."""
    return c.renovar(aluno_id, dados.finalidades, dados.responsavel_id, por=eu["id"])


@app.get("/v1/livro", response_model=list[s.LinhaDoLivro], tags=["livro de registro"])
def livro(escola_id: str | None = None, formato: str = "json", eu: dict = Depends(gestao),
          c: Centro = Depends(centro)):
    """O livro de registro, para imprimir ou guardar em HD e pen drive. formato=csv baixa a planilha.

    Cópia impressa ou em disco é dado de criança: armário trancado, acesso restrito, descarte seguro
    (ODPC, nota sobre dados de criança, §10.1).
    """
    linhas = c.livro(escola_id)
    c.anotar(eu["id"], f"exportou_livro_{'csv' if formato == 'csv' else 'json'}", escola_id or "todas as escolas")
    if formato != "csv":
        return linhas
    saida = io.StringIO()
    escritor = csv.DictWriter(saida, fieldnames=list(s.LinhaDoLivro.model_fields))
    escritor.writeheader()
    escritor.writerows(linhas)
    nome = f"livro-de-registro-{escola_id or 'todas'}-{agora_data()}.csv"
    return Response("\ufeff" + saida.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{nome}"'})


@app.get("/v1/pendencias", response_model=list[s.Pendencia], tags=["livro de registro"])
def pendencias(_: dict = Depends(gestao), c: Centro = Depends(centro)):
    """Casos de crianças que a entidade precisa regularizar a partir da ficha de cadastro dela."""
    return c.pendencias_de_registro()


# ---------- agente do centro ----------

@app.get("/v1/agentes/resumo", tags=["agentes"])
def resumo_da_entidade(idioma: str = "en", eu: dict = Depends(gestao), c: Centro = Depends(centro)):
    """Agente A-B-C: recebe o pedido, lê só números (nenhum nome, nenhum relato) e devolve o resumo, datado."""
    c.anotar(eu["id"], "pediu_resumo", "agente do centro")
    return agente.resumo(c, idioma)
