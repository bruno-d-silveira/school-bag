"""A caneta dos agentes: o modelo de linguagem que só redige o texto. As regras já decidiram tudo antes.

O modelo é opcional e só pode estar neste computador. Os programas locais falam o mesmo formato de chat,
então um só cliente HTTP serve para todos, sem biblioteca nova. Quem instala escolhe no .env:

    CEF_LLM_PROVEDOR = nenhum | ollama | compativel   (padrão: nenhum -> o texto sai das regras)
    CEF_LLM_MODELO   = o modelo escolhido
    OLLAMA_URL       = onde o Ollama responde (padrão: http://localhost:11434)
    CEF_LLM_URL      = só para compativel: o endereço base neste computador, terminado em /v1 (LM Studio, llama.cpp)

Modelo de fora não entra: com endereço de outro computador, ou modelo de nuvem, vale "nenhum" e nada é enviado
(_fica_na_maquina). O Ollama não ganha confiança pelo nome: OLLAMA_URL pode apontar para fora, e os modelos
":cloud" rodam nos servidores dele.
O modelo não recebe ferramenta nenhuma: entra um texto, sai um texto.

Limites fixos: resposta curta (MAX_TOKENS), temperatura 0 e tempo esgotado em TEMPO_LIMITE segundos.
Qualquer falha devolve None, e quem chamou usa o texto das regras.
"""
import json
import logging
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

log = logging.getLogger("agentes")

MAX_TOKENS = 400
TEMPO_LIMITE = 30
# gemma3:4b cabe num computador de 8 GB de RAM sem placa de vídeo (um modelo de 7B fica lento demais).
MODELO_PADRAO = {"ollama": "gemma3:4b", "compativel": None}
LOCAIS = ("localhost", "127.0.0.1", "::1")  # endereços que não saem da máquina
# Direto ao endereço, sem o proxy do computador, que levaria o pedido para fora.
_SEM_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def carregar_env(caminho: Path) -> None:
    """Lê CHAVE=valor do .env, se existir, sem sobrescrever o que já está no ambiente."""
    if not caminho.exists():
        return
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip())


def provedor() -> str:
    """O provedor do .env, ou "nenhum" quando não há modelo ou quando ele não fica nesta máquina."""
    p = os.getenv("CEF_LLM_PROVEDOR", "nenhum").strip().lower()
    return p if p in MODELO_PADRAO and _fica_na_maquina(p) else "nenhum"


def _fica_na_maquina(p: str) -> bool:
    """True com endereço local e modelo que não é de nuvem.

    O que o programa local faz depois com o texto, o sistema não tem como ver.
    """
    modelo = os.getenv("CEF_LLM_MODELO") or MODELO_PADRAO[p] or ""
    if re.search(r"[:-]cloud$", modelo.strip().lower()):
        return False
    return urllib.parse.urlsplit(_endereco(p)).hostname in LOCAIS


def nome_do_modelo() -> str | None:
    p = provedor()
    return None if p == "nenhum" else os.getenv("CEF_LLM_MODELO") or MODELO_PADRAO[p]


def _endereco(p: str) -> str:
    if p == "compativel":
        return os.getenv("CEF_LLM_URL", "").rstrip("/") + "/chat/completions"
    return os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/") + "/v1/chat/completions"


def enviar(mensagens: list[dict]) -> dict:
    """A chamada HTTP em si. Os testes trocam esta função, para rodar sem rede."""
    p = provedor()
    if p == "nenhum":
        raise RuntimeError("sem modelo nesta máquina: nada é enviado")
    corpo = json.dumps({"model": nome_do_modelo(), "messages": mensagens,
                        "temperature": 0, "max_tokens": MAX_TOKENS}).encode("utf-8")
    pedido = urllib.request.Request(_endereco(p), data=corpo, method="POST", headers={
        "Content-Type": "application/json", "User-Agent": "conexao-escola-familia"})
    with _SEM_PROXY.open(pedido, timeout=TEMPO_LIMITE) as r:
        return json.loads(r.read())


def escrever(instrucao: str, dados: dict) -> str | None:
    """Pede ao modelo um texto curto a partir dos dados. None se não há modelo ou se ele falhou."""
    if provedor() == "nenhum" or not nome_do_modelo():
        return None  # compativel sem CEF_LLM_MODELO: as regras escrevem
    mensagens = [{"role": "system", "content": instrucao},
                 {"role": "user", "content": json.dumps(dados, ensure_ascii=False)}]
    try:
        resposta = enviar(mensagens)
        texto = resposta["choices"][0]["message"]["content"]
    except Exception as erro:  # programa fechado, modelo não baixado, formato novo
        log.warning("modelo indisponível (%s): o texto sai das regras", type(erro).__name__)
        return None
    return texto.strip() if isinstance(texto, str) and texto.strip() else None


def assinatura() -> str:
    """De onde saiu o texto: '<provedor>:<modelo>' ou 'regras'."""
    p = provedor()
    return "regras" if p == "nenhum" or not nome_do_modelo() else f"{p}:{nome_do_modelo()}"
