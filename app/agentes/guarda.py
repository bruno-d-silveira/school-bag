"""Guardas dos agentes: o que entra no modelo e o que sai dele.

Entrada: o aluno vira um pseudônimo (HMAC do id com um segredo da escola). O agente nunca vê nome,
turma, e-mail, relato ou o trecho que disparou a chave.
Saída: o texto do modelo é recusado se trouxer o nome de alguém do cadastro ou passar do tamanho.
"""
import hashlib
import hmac
import os
import secrets

MAX_CARACTERES = 1500
_SEGREDO_DA_SESSAO = secrets.token_hex(32)


def segredo_configurado() -> bool:
    return bool(os.getenv("CEF_SEGREDO_PSEUDONIMO"))


def pseudonimo(aluno_id: str) -> str:
    """Sempre o mesmo para o mesmo aluno, enquanto o segredo for o mesmo.

    Com CEF_SEGREDO_PSEUDONIMO no .env, o ambiente do profissional de saúde, que guarda o mesmo segredo,
    recalcula o pseudônimo de cada aluno e acha o cadastro. Sem ele, o segredo é sorteado quando a API
    sobe, e os pseudônimos mudam a cada reinício.
    """
    segredo = os.getenv("CEF_SEGREDO_PSEUDONIMO") or _SEGREDO_DA_SESSAO
    marca = hmac.new(segredo.encode("utf-8"), aluno_id.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"ALUNO-{marca[:10].upper()}"


def _formas_do_nome(nome: str) -> set[str]:
    """O nome completo e cada parte com 4 letras ou mais (sobrenomes curtos como 'da' ficam de fora)."""
    partes = [p for p in nome.casefold().replace(".", " ").split() if not p.startswith("prof")]
    return {" ".join(partes)} | {p for p in partes if len(p) >= 4}


def texto_seguro(texto: str | None, nomes_proibidos: list[str]) -> str | None:
    """Devolve o texto se passou nas guardas; None se precisa cair no texto das regras."""
    if not texto or len(texto) > MAX_CARACTERES:
        return None
    baixo = texto.casefold()
    for nome in nomes_proibidos:
        if any(forma and forma in baixo for forma in _formas_do_nome(nome)):
            return None
    return texto
