"""Fonte oficial de avisos do Quênia: o feed CAP do Kenya Meteorological Department (KMD).

    RSS:  https://meteo.go.ke/api/cap/rss.xml   (copyright do feed: "public domain")
    Cada item aponta para um alerta CAP 1.2 em XML, com evento, severidade, início, fim, instrução
    e o polígono da área coberta.

Aqui a severidade CAP é a OFICIAL, publicada pelo KMD (num adaptador de outro lugar ela pode ser uma
correspondência nossa). A escola entra pelas coordenadas (CEF_ESCOLA_LAT, CEF_ESCOLA_LON): um alerta
só vale para ela se o ponto da escola cair dentro do polígono do alerta. Sem coordenadas, o adaptador
não chuta: responde que falta configurar.

Regras deste adaptador:
- só alertas com status "Actual" e tipo "Alert" ou "Update" (teste e cancelamento ficam de fora);
- Moderate -> atenção; Severe e Extreme -> alerta. Minor e Unknown não acendem nada: é melhor um
  aviso a menos do que um alarme falso;
- vale o alerta que começa até daqui a JANELA dias e ainda não terminou.

O feed traz só os últimos alertas (5, quando foi lido em 05/12/2026). Cada alerta de chuva lido é
guardado na tabela avisos_oficiais, para o lembrete da malária, que olha 60 dias para trás.
"""
import urllib.request
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

from app.clima import JANELA

RSS = "https://meteo.go.ke/api/cap/rss.xml"
CAP = "{urn:oasis:names:tc:emergency:cap:1.2}"
VALIDADE = timedelta(hours=3)
ESPERA = 8  # segundos por pedido; o feed e os alertas respondem em 1 a 3 s quando o KMD está bem
# 1199 está na página de contato da Cruz Vermelha do Quênia (redcross.or.ke/contact-us), conferida em 05/12/2026.
# 999 é a emergência nacional. O 112 ficou de fora: as fontes divergem sobre ele.
CONTATOS = "Emergency 999 · Kenya Red Cross 1199"
NIVEL_DA_SEVERIDADE = {"Moderate": "atencao", "Severe": "alerta", "Extreme": "alerta"}
ORDEM = {"normal": 0, "atencao": 1, "alerta": 2}
_guardado: dict = {}


def buscar_texto(url: str) -> bytes:
    """A chamada HTTP. Os testes trocam esta função, para rodar sem rede."""
    pedido = urllib.request.Request(url, headers={"User-Agent": "conexao-escola-familia"})
    with urllib.request.urlopen(pedido, timeout=ESPERA) as r:
        return r.read()


def _ponto_no_poligono(lat: float, lon: float, poligono: str) -> bool:
    """Polígono CAP: pares 'lat,lon' separados por espaço. Teste do raio (ray casting)."""
    pontos = [tuple(float(v) for v in par.split(",")) for par in poligono.split()]
    dentro = False
    for (la1, lo1), (la2, lo2) in zip(pontos, pontos[1:] + pontos[:1]):
        if (la1 > lat) != (la2 > lat) and lon < (lo2 - lo1) * (lat - la1) / (la2 - la1) + lo1:
            dentro = not dentro
    return dentro


def ler_alerta(xml: bytes) -> dict | None:
    """Um alerta CAP 1.2 -> dicionário simples. None se não é alerta real em vigor."""
    raiz = ET.fromstring(xml)
    if raiz.findtext(f"{CAP}status") != "Actual" or raiz.findtext(f"{CAP}msgType") not in ("Alert", "Update"):
        return None
    infos = raiz.findall(f"{CAP}info")
    info = next((i for i in infos if (i.findtext(f"{CAP}language") or "en").startswith("en")), infos[0] if infos else None)
    if info is None:
        return None
    return {
        "identificador": raiz.findtext(f"{CAP}identifier"),
        "evento": info.findtext(f"{CAP}event") or "",
        "severidade": info.findtext(f"{CAP}severity") or "Unknown",
        "inicio": info.findtext(f"{CAP}onset") or info.findtext(f"{CAP}effective") or raiz.findtext(f"{CAP}sent"),
        "fim": info.findtext(f"{CAP}expires") or "",
        "instrucao": (info.findtext(f"{CAP}instruction") or "").strip(),
        "poligonos": [p.text for p in info.iter(f"{CAP}polygon") if p.text],
    }


def alertas_do_feed(agora: datetime | None = None) -> list[dict]:
    """Os alertas do feed, guardados por 3 horas (o feed muda devagar e cada alerta pesa ~130 kB)."""
    agora = agora or datetime.now(timezone.utc)
    if _guardado and agora - _guardado["em"] < VALIDADE:
        return _guardado["alertas"]
    canal = ET.fromstring(buscar_texto(RSS))
    links = [item.findtext("link") for item in canal.iter("item")]
    links = [l for l in links if l and l.startswith("https://meteo.go.ke/api/cap/")]
    # Os alertas são lidos ao mesmo tempo: com o KMD lento, a espera é a do mais lento, não a soma.
    # Se um falhar, o erro sobe e o painel diz que o KMD está indisponível, em vez de "sem avisos".
    with ThreadPoolExecutor(max_workers=max(1, len(links))) as grupo:
        lidos = list(grupo.map(lambda l: ler_alerta(buscar_texto(l)), links))
    alertas = [a for a in lidos if a]
    _guardado.update(em=agora, alertas=alertas)
    return alertas


def cobre_a_escola(alerta: dict, lat: float, lon: float) -> bool:
    return any(_ponto_no_poligono(lat, lon, p) for p in alerta["poligonos"])


def quadro(lat: float, lon: float, agora: datetime | None = None) -> dict:
    """Os alertas que valem para a escola, no formato comum dos adaptadores (app/agentes/cenario.py)."""
    agora = agora or datetime.now(timezone.utc)
    avisos, nivel = [], "normal"
    for a in alertas_do_feed(agora):
        n = NIVEL_DA_SEVERIDADE.get(a["severidade"])
        if n is None or not cobre_a_escola(a, lat, lon):
            continue
        inicio = datetime.fromisoformat(a["inicio"])
        fim = datetime.fromisoformat(a["fim"]) if a["fim"] else inicio + timedelta(days=1)
        if inicio > agora + timedelta(days=JANELA) or fim < agora:
            continue
        avisos.append({"evento": a["evento"], "severidade_fonte": a["severidade"], "severidade_cap": a["severidade"],
                       "inicio": a["inicio"], "fim": a["fim"], "instrucoes": [a["instrucao"]] if a["instrucao"] else []})
        nivel = max(nivel, n, key=ORDEM.get)
    return {"local": "Kenya (KMD)", "nivel": nivel, "avisos": avisos,
            "fonte": "Kenya Meteorological Department (official CAP alerts)", "contatos": CONTATOS}


def chuvas_recentes(lat: float, lon: float) -> list[dict]:
    """Os alertas de chuva ou enchente do feed que cobrem a escola, para guardar e lembrar da malária."""
    return [{"identificador": a["identificador"], "evento": a["evento"], "inicio": a["inicio"], "fim": a["fim"]}
            for a in alertas_do_feed()
            if any(p in a["evento"].casefold() for p in ("rain", "flood")) and cobre_a_escola(a, lat, lon)]
