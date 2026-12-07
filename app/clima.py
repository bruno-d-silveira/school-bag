"""Mar e chuva para a escola no Quênia: previsão de 7 dias e os avisos oficiais.

Fontes públicas, sem chave de acesso:
- Open-Meteo Forecast: chuva, temperatura e o tempo de cada dia, nas coordenadas da escola
  (CEF_ESCOLA_LAT, CEF_ESCOLA_LON).
- Open-Meteo Marine: onda no mar aberto e na praia, swell (altura, direção, período) e o nível do mar,
  em Diani, a praia da costa sul aonde se chega de Nairóbi pela estrada até Mombaça.
- KMD: os alertas CAP oficiais do Kenya Meteorological Department que cobrem o ponto da escola
  (app/agentes/kmd.py).

O nível do painel vem só dos alertas do KMD: Moderate acende atenção; Severe e Extreme acendem alerta.
Minor e Unknown não acendem nada. Os dados do mar aparecem no painel, mas não acendem alerta.
"""
import json
import os
import urllib.request
from datetime import date, datetime, timedelta, timezone

DIANI = (-4.30, 39.59)            # a praia
DIANI_MAR_ABERTO = (-4.30, 39.80)
FUSO = "Africa%2FNairobi"
NAIROBI = timezone(timedelta(hours=3))  # UTC+3, sem horário de verão
DIAS = 7
JANELA = 2  # o nível do painel olha hoje e os 2 dias seguintes

NIVEL_DO_KMD = {"Moderate": "atencao", "Severe": "alerta", "Extreme": "alerta"}

SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]

MARINE = ("https://marine-api.open-meteo.com/v1/marine?latitude={}&longitude={}&timezone=" + FUSO +
          f"&forecast_days={DIAS}&hourly=wave_height,sea_level_height_msl"
          "&daily=swell_wave_height_max,swell_wave_direction_dominant,swell_wave_period_max,wave_height_max")
TEMPO = ("https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}&timezone=" + FUSO +
         f"&forecast_days={DIAS}&daily=weather_code,temperature_2m_max,temperature_2m_min,"
         "precipitation_sum,precipitation_probability_max")


def buscar_json(url: str) -> dict:
    pedido = urllib.request.Request(url, headers={"User-Agent": "conexao-escola-familia"})
    with urllib.request.urlopen(pedido, timeout=20) as r:
        return json.loads(r.read())


def _rumo(graus: float | None) -> str:
    if graus is None:
        return "—"
    return ["norte", "nordeste", "leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste"][round(graus / 45) % 8]


def _tempo(codigo: int | None, chance: int | None = None) -> str:
    """Código do tempo (padrão WMO) -> o ícone do dia. O código diário marca chuva se chover em qualquer
    hora; com chance abaixo de 40%, o dia aparece nublado, como no app de clima do celular."""
    if codigo is not None and (51 <= codigo <= 67 or 80 <= codigo <= 82) and (chance or 0) < 40:
        return "nublado"
    if codigo is None:
        return "nublado"
    if codigo == 0:
        return "sol"
    if codigo in (1, 2):
        return "parcial"
    if codigo in (45, 48):
        return "neblina"
    if 51 <= codigo <= 67 or 80 <= codigo <= 82:
        return "chuva"
    if codigo >= 95:
        return "tempestade"
    return "nublado"


def rotulo(dia: str, hoje: date) -> str:
    """Hoje, amanhã ou o dia da semana, como no celular."""
    d = date.fromisoformat(dia)
    return {0: "Hoje", 1: "Amanhã"}.get((d - hoje).days, SEMANA[d.weekday()])


def coordenadas_da_escola() -> tuple[float, float]:
    try:
        return float(os.environ["CEF_ESCOLA_LAT"]), float(os.environ["CEF_ESCOLA_LON"])
    except (KeyError, ValueError):
        raise RuntimeError("Faltam CEF_ESCOLA_LAT e CEF_ESCOLA_LON no .env.")


def _avisos_do_kmd(lat: float, lon: float) -> list[dict]:
    """Os alertas do KMD em vigor que cobrem a escola, no formato dos avisos do painel."""
    from app.agentes import kmd  # aqui dentro: o kmd importa a JANELA deste arquivo
    agora = datetime.now(timezone.utc)
    return [{"descricao": a["evento"], "severidade": a["severidade"], "inicio": a["inicio"], "fim": a["fim"],
             "riscos": [], "instrucoes": [a["instrucao"]] if a["instrucao"] else []}
            for a in kmd.alertas_do_feed()
            if a["severidade"] in NIVEL_DO_KMD and kmd.cobre_a_escola(a, lat, lon)
            and (not a["fim"] or datetime.fromisoformat(a["fim"]) >= agora)]  # alerta vencido não entra


def _contatos() -> str:
    from app.agentes import kmd
    return kmd.CONTATOS.replace("Emergency ", "")  # a tela e o aviso já dizem "Emergency:"


KMD_FORA = "Alertas do KMD indisponíveis agora: confira em meteo.go.ke."


def _resumo(proximos: list[dict], kmd_no_ar: bool = True) -> str:
    """Uma frase curta no topo: o aviso dos próximos dias, a falta da fonte oficial ou a chance de chuva."""
    if not kmd_no_ar:
        return KMD_FORA  # sem a fonte oficial, o painel não diz "sem avisos"
    por_aviso: dict[str, list[str]] = {}
    for d in proximos:
        for a in d["avisos"]:
            por_aviso.setdefault(a["descricao"], []).append(d["rotulo"].lower())
    if por_aviso:
        partes = [f"{desc} {' e '.join(dias) if len(dias) < 3 else ', '.join(dias[:-1]) + ' e ' + dias[-1]}"
                  for desc, dias in por_aviso.items()]
        return "; ".join(partes).capitalize() + "."
    if proximos and (proximos[0]["chuva_prob"] or 0) >= 60:
        return "Chuva provável hoje."
    return "Sem avisos do KMD para os próximos dias."


def previsao(hoje: date | None = None) -> dict:
    """Junta as fontes num quadro de 7 dias; o nível vem dos alertas do KMD."""
    escola = coordenadas_da_escola()
    hoje = hoje or datetime.now(NAIROBI).date()
    buscar = buscar_json  # lido na hora: os testes trocam por dados montados, sem internet
    mar = buscar(MARINE.format(*DIANI_MAR_ABERTO))
    praia = buscar(MARINE.format(*DIANI))
    tempo = buscar(TEMPO.format(*escola))["daily"]
    try:
        avisos, kmd_no_ar = _avisos_do_kmd(*escola), True
    except Exception:  # o feed do KMD fora do ar não derruba a previsão do Open-Meteo
        avisos, kmd_no_ar = [], False
    dias = []
    for i, dia in enumerate(mar["daily"]["time"]):
        mares = [v for t, v in zip(praia["hourly"]["time"], praia["hourly"]["sea_level_height_msl"])
                 if t.startswith(dia) and v is not None]
        do_dia = [a for a in avisos if a["inicio"][:10] <= dia <= (a["fim"] or a["inicio"])[:10]]
        niveis = [NIVEL_DO_KMD[a["severidade"]] for a in do_dia]
        dias.append({
            "data": dia, "rotulo": rotulo(dia, hoje),
            "tempo": _tempo(tempo["weather_code"][i], tempo["precipitation_probability_max"][i]),
            "temp_max": tempo["temperature_2m_max"][i], "temp_min": tempo["temperature_2m_min"][i],
            "chuva_mm": tempo["precipitation_sum"][i], "chuva_prob": tempo["precipitation_probability_max"][i],
            "swell_altura": mar["daily"]["swell_wave_height_max"][i],
            "swell_direcao": mar["daily"]["swell_wave_direction_dominant"][i],
            "swell_rumo": _rumo(mar["daily"]["swell_wave_direction_dominant"][i]),
            "swell_periodo": mar["daily"]["swell_wave_period_max"][i],
            "onda_praia": praia["daily"]["wave_height_max"][i],
            "mare_max": max(mares) if mares else None,
            "avisos": do_dia,
            "nivel": "alerta" if "alerta" in niveis else "atencao" if niveis else "normal"})
    proximos = [d for d in dias if 0 <= (date.fromisoformat(d["data"]) - hoje).days <= JANELA]
    nivel = "alerta" if any(d["nivel"] == "alerta" for d in proximos) else \
        "atencao" if any(d["nivel"] == "atencao" for d in proximos) else "normal"
    return {"atualizado_em": datetime.now(NAIROBI).replace(tzinfo=None).isoformat(timespec="minutes"),
            "nivel": nivel, "resumo": _resumo(proximos, kmd_no_ar), "dias": dias,
            "horas": {"tempo": mar["hourly"]["time"], "onda_mar_aberto": mar["hourly"]["wave_height"],
                      "onda_praia": praia["hourly"]["wave_height"]},
            "avisos": avisos, "fontes": ["KMD (avisos)", "Open-Meteo (mar, chuva e temperatura)"],
            "lugar": "Nairobi", "praia": "Diani", "orgao": "KMD", "contatos": _contatos()}


def aviso_da_semana(p: dict) -> dict:
    """A versão para mandar a professores e famílias: só os dias com aviso, em inglês, com os contatos."""
    dia = lambda d: f"{date.fromisoformat(d['data']).strftime('%a').upper()} {d['data'][8:10]}/{d['data'][5:7]}"
    marca = {"alerta": "alert", "atencao": "watch"}
    linhas = [f"  {dia(d)} · {marca[d['nivel']]} · {', '.join(a['descricao'].lower() for a in d['avisos'])}"
              for d in p["dias"] if d["avisos"]]
    corpo = ("Forecast for the coming days in Nairobi:\n" + "\n".join(linhas)) if linhas \
        else "KMD alerts are unavailable right now: check meteo.go.ke before sending." if p["resumo"] == KMD_FORA         else "No KMD warnings for Nairobi this week."
    texto = f"Dear teachers and families,\n\n{corpo}\n\nEmergency: {p['contatos']}.\nSource: KMD\n\nCoordination"
    return {"assunto": f"Weekly forecast: {dia(p['dias'][0])} to {dia(p['dias'][-1])}", "texto": texto}
