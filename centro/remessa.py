"""A remessa: o pacote que a escola manda ao centro, pela internet ou por pen drive. Mesmo arquivo nos dois.

A escola assina a remessa com HMAC-SHA256. O segredo da assinatura é derivado da chave da escola; o centro
guarda só esse segredo derivado (dentro do banco cifrado), nunca a chave. Assim:
- remessa alterada no caminho (um caractere do relato) não confere e é recusada;
- remessa de outra escola não confere com o segredo desta;
- a mesma remessa mandada duas vezes (internet e pen drive) entra uma vez só, pelo id.

Este módulo é usado dos dois lados: a escola assina, o centro confere.
"""
import hashlib
import hmac
import json

VERSAO = 1
_ROTULO = b"conexao-escola-familia/remessa/v1"


def segredo_de_assinatura(chave_da_escola: str) -> str:
    return hmac.new(chave_da_escola.encode("utf-8"), _ROTULO, hashlib.sha256).hexdigest()


def canonico(remessa: dict) -> bytes:
    """A remessa sem a assinatura, em JSON com as chaves em ordem: os dois lados chegam aos mesmos bytes."""
    corpo = {k: v for k, v in remessa.items() if k != "assinatura"}
    return json.dumps(corpo, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _assinatura(remessa: dict, segredo: str) -> str:
    return hmac.new(segredo.encode("utf-8"), canonico(remessa), hashlib.sha256).hexdigest()


def assinar(remessa: dict, chave_da_escola: str) -> dict:
    return remessa | {"assinatura": _assinatura(remessa, segredo_de_assinatura(chave_da_escola))}


def confere(remessa: dict, segredo: str) -> bool:
    return hmac.compare_digest(_assinatura(remessa, segredo), str(remessa.get("assinatura", "")))


def impressao(remessa: dict) -> str:
    """SHA-256 da remessa inteira (com a assinatura): o carimbo que fica na trilha dos dois lados."""
    return hashlib.sha256(canonico(remessa) + str(remessa.get("assinatura", "")).encode()).hexdigest()
