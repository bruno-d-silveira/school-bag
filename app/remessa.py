"""Lado da escola: monta a remessa para o centro da entidade, assina e manda (ou entrega o arquivo do pen drive).

O que vai: os casos do banco de ocorrências (imediatos e os que a coordenação mandou à entidade) e os
números do ano por chave e mês, sem aluno. A remessa leva todos os casos abertos de novo a cada vez:
o centro guarda cada caso uma vez só e atualiza nível, temas e destinos.

Configuração no .env da escola (o centro dá a chave quando registra a escola):
    CEF_CENTRO_URL=https://centro.da.entidade      (vazio: só pen drive)
    CEF_ESCOLA_ID=S001
    CEF_ESCOLA_CHAVE=...
"""
import json
import os
import secrets
import urllib.error
import urllib.request
from datetime import datetime

from app.escola import Escola
from centro import remessa as rm

ESPERA = 15  # segundos


class SemConfiguracao(RuntimeError):
    pass


class CentroFora(RuntimeError):
    pass


def configuracao() -> dict:
    escola_id, chave = os.getenv("CEF_ESCOLA_ID", ""), os.getenv("CEF_ESCOLA_CHAVE", "")
    if not escola_id or not chave:
        raise SemConfiguracao("Escola sem CEF_ESCOLA_ID e CEF_ESCOLA_CHAVE no .env: peça a chave à entidade.")
    return {"escola_id": escola_id, "chave": chave, "url": os.getenv("CEF_CENTRO_URL", "").rstrip("/")}


def montar(escola: Escola, escola_id: str, chave: str, agora: datetime | None = None) -> dict:
    agora = (agora or datetime.now()).astimezone()
    casos = [{"registro_id": c["registro_id"], "matricula": c["matricula"], "nome": c["nome"], "turma": c["turma"],
              "professor": c["professor"], "relato": c["relato"], "idioma": c["idioma"], "criado_em": c["criado_em"],
              "temas": c["temas"], "nivel": c["nivel"], "urgente": c["urgente"], "destinos": c["destinos"]}
             for c in escola.banco_de_ocorrencias()]
    numeros = [{"ano": agora.year, "mes": n["mes"], "chave": n["chave"], "n": n["n"]}
               for n in escola.contagem_de_chaves(agora.year)]
    remessa = {"versao": rm.VERSAO, "id": secrets.token_hex(16), "escola_id": escola_id,
               "gerada_em": agora.isoformat(timespec="seconds"), "casos": casos, "numeros": numeros}
    return rm.assinar(remessa, chave)


def anotar_saida(escola: Escola, remessa: dict, via: str, quem: str) -> None:
    """Cada caso que sai fica na trilha da escola: remessa_internet ou remessa_pen_drive, com a hora."""
    for c in remessa["casos"]:
        escola.registrar_acesso(c["matricula"], c["registro_id"], f"remessa_{via}", quem)


def enviar(remessa: dict, url: str, chave: str) -> dict:
    pedido = urllib.request.Request(
        f"{url}/v1/remessas", data=json.dumps(remessa, ensure_ascii=False).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json", "X-Chave-Da-Escola": chave})
    try:
        with urllib.request.urlopen(pedido, timeout=ESPERA) as resposta:
            return json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        detalhe = erro.read().decode("utf-8", "replace")[:300]
        raise CentroFora(f"O centro recusou a remessa ({erro.code}): {detalhe}") from erro
    except (urllib.error.URLError, TimeoutError, OSError) as erro:
        raise CentroFora("O centro não respondeu. Gere o arquivo e leve por pen drive.") from erro
