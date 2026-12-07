"""A caneta dos agentes: o modelo de linguagem que só redige o texto. As regras já decidiram tudo antes.

Todos os provedores falam o mesmo formato de chat (compatível com OpenAI), então um só cliente HTTP
serve para todos, sem biblioteca nova. Quem instala escolhe o provedor no .env ("cole sua API"):

    CEF_LLM_PROVEDOR = nenhum | ollama | compativel | groq   (padrão: nenhum -> o texto sai das regras)
    CEF_LLM_MODELO   = o modelo do provedor escolhido
    OLLAMA_URL       = onde o Ollama responde (padrão: http://localhost:11434)
    CEF_LLM_URL      = só para compativel: o endereço base, terminado em /v1 (LM Studio, llama.cpp, vLLM,
                       OpenRouter, Moonshot/Kimi, Together...)
    CEF_LLM_CHAVE    = só para compativel: a chave do provedor, se ele pedir
    GROQ_API_KEY     = só para groq

Local primeiro: nenhum e ollama não tiram nada da máquina; compativel com endereço localhost também não.
Um provedor na nuvem recebe a pauta por pseudônimo e os avisos públicos do tempo. Quem escolhe é a
entidade, responsável pelos dados.

Limites fixos: resposta curta (MAX_TOKENS), temperatura 0 e tempo esgotado em TEMPO_LIMITE segundos.
Qualquer falha devolve None, e quem chamou usa o texto das regras.
"""
import json
import logging
import os
import urllib.parse
import urllib.request
from pathlib import Path

log = logging.getLogger("agentes")

MAX_TOKENS = 400
TEMPO_LIMITE = 30
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
# gemma3:4b cabe num computador de 8 GB de RAM sem placa de vídeo (um modelo de 7B fica lento demais).
MODELO_PADRAO = {"groq": "openai/gpt-oss-120b", "ollama": "gemma3:4b", "compativel": None}
LOCAIS = ("localhost", "127.0.0.1", "::1")  # endereços que não saem da máquina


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
    escolhido = os.getenv("CEF_LLM_PROVEDOR", "nenhum").strip().lower()
    return escolhido if escolhido in ("groq", "ollama", "compativel") else "nenhum"


def eh_local() -> bool:
    """True quando o texto não sai da máquina: sem modelo, Ollama ou um compatível em localhost."""
    p = provedor()
    if p == "compativel":
        return urllib.parse.urlsplit(os.getenv("CEF_LLM_URL", "")).hostname in LOCAIS
    return p in ("nenhum", "ollama")


def nome_do_modelo() -> str | None:
    p = provedor()
    return None if p == "nenhum" else os.getenv("CEF_LLM_MODELO") or MODELO_PADRAO[p]


def _endereco_e_cabecalhos(p: str) -> tuple[str, dict]:
    cabecalhos = {"Content-Type": "application/json", "User-Agent": "conexao-escola-familia"}
    if p == "groq":
        cabecalhos["Authorization"] = f"Bearer {os.getenv('GROQ_API_KEY', '')}"
        return GROQ_URL, cabecalhos
    if p == "compativel":
        if os.getenv("CEF_LLM_CHAVE"):
            cabecalhos["Authorization"] = f"Bearer {os.getenv('CEF_LLM_CHAVE')}"
        return os.getenv("CEF_LLM_URL", "").rstrip("/") + "/chat/completions", cabecalhos
    base = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
    return f"{base}/v1/chat/completions", cabecalhos


def enviar(mensagens: list[dict]) -> dict:
    """A chamada HTTP em si. Os testes trocam esta função, para rodar sem rede."""
    p = provedor()
    url, cabecalhos = _endereco_e_cabecalhos(p)
    corpo = json.dumps({"model": nome_do_modelo(), "messages": mensagens,
                        "temperature": 0, "max_tokens": MAX_TOKENS}).encode("utf-8")
    pedido = urllib.request.Request(url, data=corpo, headers=cabecalhos, method="POST")
    with urllib.request.urlopen(pedido, timeout=TEMPO_LIMITE) as r:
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
    except Exception as erro:  # rede, chave errada, cota esgotada, modelo não baixado, formato novo
        log.warning("modelo indisponível (%s): o texto sai das regras", type(erro).__name__)
        return None
    return texto.strip() if isinstance(texto, str) and texto.strip() else None


def assinatura() -> str:
    """De onde saiu o texto: '<provedor>:<modelo>' ou 'regras'."""
    p = provedor()
    return "regras" if p == "nenhum" or not nome_do_modelo() else f"{p}:{nome_do_modelo()}"
