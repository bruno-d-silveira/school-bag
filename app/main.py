"""Ponto de entrada: ciclo de vida, rotas e tratamento de erros.

Rodar:  uvicorn app.main:app --reload
Docs:   http://127.0.0.1:8000/docs
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.agentes.modelo import carregar_env
from app.escola import Escola
from app.indicadores import medias_por_semestre
from app.routers import agentes, centro, clima, escola, indicadores, ocorrencias, predicao
from app.services import ServicoModelo
from app.seguranca import TentativasDeLogin
from app.sessoes import Sessoes

RAIZ = Path(__file__).resolve().parents[1]
log = logging.getLogger("evasao")
carregar_env(RAIZ / ".env")  # provedor do modelo e segredo do pseudônimo; o .env nunca sobe


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Carrega o modelo na memória UMA vez, quando a API sobe."""
    app.state.modelo = ServicoModelo(RAIZ / "models" / "modelo_evasao.joblib")
    try:
        app.state.modelo.carregar()
    except FileNotFoundError:
        log.error("models/modelo_evasao.joblib não existe: rode `python treinar.py`.")
    app.state.escola = Escola(RAIZ / "data" / "escola.db")
    app.state.escola.preparar()
    app.state.sessoes = Sessoes()
    app.state.tentativas = TentativasDeLogin()
    app.state.medias = medias_por_semestre(RAIZ / "data" / "data.csv")
    app.state.clima = None  # a previsão é buscada na primeira consulta e guardada por 3 horas
    yield


app = FastAPI(
    title="Conexão Escola-Família: risco de evasão",
    description="Prevê o risco de evasão de um estudante com os fatores que mais pesaram e as limitações do modelo.",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(predicao.router)
app.include_router(escola.router)
app.include_router(indicadores.router)
app.include_router(clima.router)
app.include_router(agentes.router)
app.include_router(ocorrencias.router)
app.include_router(centro.router)
app.mount("/web", StaticFiles(directory=RAIZ / "web", html=True), name="web")


@app.get("/", include_in_schema=False)
def inicio():
    return RedirectResponse("/web/")


@app.exception_handler(Exception)
async def erro_interno(request: Request, exc: Exception):
    """Nada derruba a API: qualquer falha não prevista vira 500 com mensagem limpa."""
    log.exception("erro não tratado em %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Erro interno. A equipe foi avisada pelo log."})
