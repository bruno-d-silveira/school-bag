"""Agente 2, de cenário: lê os avisos oficiais do tempo e monta o alerta coletivo para os professores.

Separado do agente da coordenação, com regras próprias: não lê nada de aluno nem de ocorrência.

Fonte: os alertas CAP oficiais do Kenya Meteorological Department (KMD), em app/agentes/kmd.py. A
severidade CAP é a oficial, e a escola entra pelas coordenadas (CEF_ESCOLA_LAT, CEF_ESCOLA_LON).

Outro lugar precisa de um adaptador novo em LOCAIS, com a fonte oficial de lá e os telefones de
emergência de lá. Sem adaptador, o agente responde que não tem fonte para o lugar; ele não usa a
fonte de um lugar em outro.

Regras (sem modelo): nível "normal" não gera alerta. "atencao" ou "alerta" de hoje até daqui a 2 dias
geram o comunicado para todos os professores, sem esperar a coordenação. O modelo, se houver, só
reescreve o comunicado; se tirar os telefones de emergência, vale o texto das regras.
"""
import json
import os
from datetime import datetime, timezone

from app.agentes import guarda, kmd, modelo

INSTRUCAO = {
    "pt": ("Você escreve o aviso de tempo de uma escola para os professores. Recebe os avisos oficiais em JSON. "
           "Escreva no máximo 8 linhas, em português simples e calmo. Diga o que, quando e o que fazer, usando "
           "só as instruções recebidas. Não invente risco nem previsão. Termine com a linha de contatos de "
           "emergência exatamente como veio."),
    "en": ("You write a school's weather notice for the teachers. You receive the official warnings as JSON. "
           "Write at most 8 lines in plain, calm English. Say what, when and what to do, using only the "
           "instructions received. Do not invent risks or forecasts. End with the emergency contacts line "
           "exactly as received."),
}


class FaltaConfigurar(Exception):
    """O adaptador existe, mas falta um dado da escola no .env."""


def coordenadas_da_escola() -> tuple[float, float]:
    try:
        return float(os.environ["CEF_ESCOLA_LAT"]), float(os.environ["CEF_ESCOLA_LON"])
    except (KeyError, ValueError):
        raise FaltaConfigurar("Para os alertas do Quênia, ponha CEF_ESCOLA_LAT e CEF_ESCOLA_LON da escola no .env.")


def normalizar_quenia(pegar_previsao) -> dict:
    """Lê o feed CAP do KMD para o ponto da escola."""
    return kmd.quadro(*coordenadas_da_escola())


# local -> adaptador. Cada adaptador recebe uma função que busca o painel de mar e chuva (o do Quênia não
# precisa dela) e devolve o quadro no formato comum.
LOCAIS = {"quenia": normalizar_quenia}


def guardar_ultimo(escola, local: str, quadro: dict) -> None:
    """Guarda o último quadro lido da fonte oficial (dado público, sem aluno). Se a próxima leitura
    falhar, a tela mostra este, com a hora em que foi lido, em vez de ficar sem nada."""
    with escola._con() as con:
        con.execute("create table if not exists ultimo_quadro (local text primary key, quadro text, lido_em text)")
        con.execute("insert or replace into ultimo_quadro values (?,?,?)",
                    (local, json.dumps(quadro), datetime.now().isoformat(timespec="seconds")))


def ultimo(escola, local: str, agora: datetime | None = None) -> tuple[dict, str] | None:
    """O último quadro guardado, sem os avisos que já venceram. None se nunca houve leitura."""
    with escola._con() as con:
        existe = con.execute("select 1 from sqlite_master where name = 'ultimo_quadro'").fetchone()
        linha = con.execute("select quadro, lido_em from ultimo_quadro where local = ?", (local,)).fetchone()             if existe else None
    if not linha:
        return None
    quadro, agora = json.loads(linha[0]), agora or datetime.now(timezone.utc)
    quadro["avisos"] = [a for a in quadro["avisos"] if not a["fim"] or datetime.fromisoformat(a["fim"]) >= agora]
    niveis = [kmd.NIVEL_DA_SEVERIDADE[a["severidade_cap"]] for a in quadro["avisos"]
              if a["severidade_cap"] in kmd.NIVEL_DA_SEVERIDADE]
    quadro["nivel"] = max(niveis, key=kmd.ORDEM.get) if niveis else "normal"
    return quadro, linha[1]


def _texto_das_regras(quadro: dict, idioma: str) -> str:
    if idioma == "en":
        linhas = [f"Weather notice for {quadro['local']} (source: {quadro['fonte']}):"]
        linhas += [f"- {a['evento']} ({a['severidade_fonte']}), {a['inicio']} to {a['fim']}." for a in quadro["avisos"]]
        linhas += [f"  {i}" for a in quadro["avisos"] for i in a["instrucoes"]]
        linhas.append(f"Emergency: {quadro['contatos']}")
    else:
        linhas = [f"Aviso do tempo para {quadro['local']} (fonte: {quadro['fonte']}):"]
        linhas += [f"- {a['evento']} ({a['severidade_fonte']}), de {a['inicio']} a {a['fim']}." for a in quadro["avisos"]]
        linhas += [f"  {i}" for a in quadro["avisos"] for i in a["instrucoes"]]
        linhas.append(f"Emergência: {quadro['contatos']}")
    return "\n".join(linhas)


def alerta(quadro: dict, total_de_professores: int, nomes_proibidos: list[str], idioma: str = "pt") -> dict:
    agora = datetime.now().isoformat(timespec="seconds")
    if quadro["nivel"] == "normal" or not quadro["avisos"]:
        return {"gerado_em": agora, "local": quadro["local"], "nivel": "normal", "emitir": False,
                "destinatarios": 0, "avisos": [], "comunicado": None, "texto_escrito_por": "regras",
                "fonte": quadro["fonte"]}
    texto = guarda.texto_seguro(modelo.escrever(INSTRUCAO[idioma], quadro), nomes_proibidos)
    if texto and quadro["contatos"] not in texto:
        texto = None  # o modelo tirou os telefones de emergência: vale o texto das regras
    return {"gerado_em": agora, "local": quadro["local"], "nivel": quadro["nivel"], "emitir": True,
            "destinatarios": total_de_professores, "avisos": quadro["avisos"],
            "comunicado": texto or _texto_das_regras(quadro, idioma),
            "texto_escrito_por": modelo.assinatura() if texto else "regras", "fonte": quadro["fonte"]}
