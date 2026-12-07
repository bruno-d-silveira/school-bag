"""Testes do painel de mar e chuva do Quênia. Sem internet: o Open-Meteo e o feed do KMD são trocados
por dados montados aqui."""
import urllib.error
from datetime import date, datetime, timedelta

import pytest

import app.agentes.kmd as kmd
import app.clima as clima
from tests.test_escola import cliente, passe, passe_professor  # noqa: F401  (fixture e ajudantes)

HOJE = datetime.now(clima.NAIROBI).date()  # o painel conta os dias no fuso de Nairóbi
DIAS = [(HOJE + timedelta(days=i)).isoformat() for i in range(7)]
# Um quadrado em volta de Kayole, no formato CAP: pares "lat,lon".
POLIGONO_ESCOLA = "-1.5,36.6 -1.0,36.6 -1.0,37.1 -1.5,37.1 -1.5,36.6"
POLIGONO_COSTA = "-4.3,39.4 -3.8,39.4 -3.8,39.9 -4.3,39.9 -4.3,39.4"


@pytest.fixture(autouse=True)
def escola_em_kayole(monkeypatch):
    monkeypatch.setenv("CEF_LOCAL_DO_CENARIO", "quenia")
    monkeypatch.setenv("CEF_ESCOLA_LAT", "-1.27")
    monkeypatch.setenv("CEF_ESCOLA_LON", "36.91")
    kmd._guardado.clear()
    yield
    kmd._guardado.clear()


def fontes(swell=None, chuva_prob=None):
    """As respostas do Open-Meteo. swell: {dia: (altura, direção, período)}; chuva_prob: {dia: %}."""
    swell, chuva_prob = swell or {}, chuva_prob or {}
    horas = [f"{d}T{h:02d}:00" for d in DIAS for h in range(24)]

    def marine(praia):
        s = [swell.get(i, (1.0, 90, 7)) for i in range(7)]
        return {"daily": {"time": DIAS, "swell_wave_height_max": [x[0] for x in s],
                          "swell_wave_direction_dominant": [x[1] for x in s],
                          "swell_wave_period_max": [x[2] for x in s],
                          "wave_height_max": [round(x[0] * (0.7 if praia else 1.2), 2) for x in s]},
                "hourly": {"time": horas, "wave_height": [0.8] * len(horas), "sea_level_height_msl": [0.3] * len(horas)}}

    def buscar(url):
        if "marine" in url:
            return marine(praia="longitude=39.59" in url)
        return {"daily": {"time": DIAS, "weather_code": [61, 3, 0, 2, 45, 95, 80],
                          "temperature_2m_max": [26.0] * 7, "temperature_2m_min": [15.0] * 7,
                          "precipitation_sum": [2.0] * 7,
                          "precipitation_probability_max": [chuva_prob.get(i, 20) for i in range(7)]}}
    return buscar


def alerta(dia, severidade="Moderate", poligono=POLIGONO_ESCOLA, evento="Heavy rainfall", dias=0):
    """Um alerta do KMD já lido do feed, do dia `dia` até `dia + dias`."""
    return {"identificador": f"urn:{dia}:{severidade}:{evento}", "evento": evento, "severidade": severidade,
            "inicio": f"{DIAS[dia]}T00:00:00+03:00", "fim": f"{DIAS[dia + dias]}T23:00:00+03:00",
            "instrucao": "Avoid crossing flooded roads and swollen rivers.", "poligonos": [poligono]}


def com(monkeypatch, *alertas, **kw):
    monkeypatch.setattr(clima, "buscar_json", fontes(**kw))
    monkeypatch.setattr(kmd, "alertas_do_feed", lambda agora=None: list(alertas))


def test_nivel_vem_so_do_kmd(monkeypatch):
    com(monkeypatch, alerta(0), alerta(1, severidade="Severe"))
    p = clima.previsao()
    assert [d["nivel"] for d in p["dias"][:3]] == ["atencao", "alerta", "normal"]
    assert p["nivel"] == "alerta" and p["orgao"] == "KMD"


def test_minor_e_alerta_de_outra_regiao_nao_entram(monkeypatch):
    com(monkeypatch, alerta(0, severidade="Minor"), alerta(0, severidade="Severe", poligono=POLIGONO_COSTA))
    p = clima.previsao()
    assert p["avisos"] == [] and p["nivel"] == "normal"


def test_mar_grande_nao_acende_nada(monkeypatch):
    com(monkeypatch, swell={0: (3.0, 90, 14)})
    p = clima.previsao()
    assert p["nivel"] == "normal" and p["dias"][0]["swell_rumo"] == "leste"


def test_aviso_fora_da_janela_nao_muda_o_nivel_do_painel(monkeypatch):
    com(monkeypatch, alerta(5, severidade="Severe"))
    p = clima.previsao()
    assert p["dias"][5]["nivel"] == "alerta" and p["nivel"] == "normal"


def test_dias_como_no_celular_no_fuso_de_nairobi(monkeypatch):
    com(monkeypatch, alerta(0, dias=1))
    p = clima.previsao()
    assert [d["rotulo"] for d in p["dias"][:2]] == ["Hoje", "Amanhã"]
    assert p["dias"][2]["rotulo"] == clima.SEMANA[date.fromisoformat(DIAS[2]).weekday()]
    # chance de 20%: o código marca chuva, mas o dia aparece nublado
    assert [d["tempo"] for d in p["dias"]] == ["nublado", "nublado", "sol", "parcial", "neblina", "tempestade", "nublado"]
    assert p["resumo"] == "Heavy rainfall hoje e amanhã."
    assert (p["lugar"], p["praia"]) == ("Nairobi", "Diani")


def test_resumo_sem_aviso(monkeypatch):
    com(monkeypatch, chuva_prob={0: 85})
    p = clima.previsao()
    assert p["resumo"] == "Chuva provável hoje." and p["dias"][0]["tempo"] == "chuva"
    com(monkeypatch)
    assert clima.previsao()["resumo"] == "Sem avisos do KMD para os próximos dias."


def test_rota_so_da_coordenacao_e_guarda_por_tres_horas(cliente, monkeypatch):
    chamadas = []
    com(monkeypatch, alerta(0))
    buscar = clima.buscar_json
    monkeypatch.setattr(clima, "buscar_json", lambda url: chamadas.append(url) or buscar(url))
    assert cliente.get("/v1/clima").status_code == 401
    assert cliente.get("/v1/clima", headers=passe_professor(cliente)).status_code == 403
    h = passe(cliente)
    r = cliente.get("/v1/clima", headers=h)
    assert r.status_code == 200 and r.json()["nivel"] == "atencao" and len(r.json()["dias"]) == 7
    cliente.get("/v1/clima", headers=h)
    assert len(chamadas) == 3  # 3 pedidos ao Open-Meteo, feitos uma vez só
    cliente.get("/v1/clima?atualizar=true", headers=h)
    assert len(chamadas) == 6


def test_aviso_da_semana_em_ingles_com_o_dia_da_semana(cliente, monkeypatch):
    com(monkeypatch, alerta(1))
    a = cliente.get("/v1/clima/aviso", headers=passe(cliente)).json()
    amanha = date.fromisoformat(DIAS[1])
    assert f"{amanha:%a}".upper() + f" {amanha:%d/%m} · watch · heavy rainfall" in a["texto"]
    assert "Source: KMD" in a["texto"] and "Emergency: 999 · Kenya Red Cross 1199." in a["texto"]
    assert a["texto"].count(" · watch · ") == 1  # só os dias com aviso


def test_semana_sem_aviso(cliente, monkeypatch):
    com(monkeypatch)
    assert "No KMD warnings for Nairobi" in cliente.get("/v1/clima/aviso", headers=passe(cliente)).json()["texto"]


@pytest.mark.parametrize("erro", [urllib.error.URLError("sem rede"), TimeoutError(), KeyError("daily")])
def test_fonte_fora_do_ar_vira_503(cliente, monkeypatch, erro):
    def falha(url):
        raise erro
    monkeypatch.setattr(clima, "buscar_json", falha)
    monkeypatch.setattr(kmd, "alertas_do_feed", lambda agora=None: [])
    r = cliente.get("/v1/clima", headers=passe(cliente))
    assert r.status_code == 503 and "indisponível" in r.json()["detail"]


def test_kmd_fora_do_ar_nao_derruba_a_previsao(monkeypatch):
    monkeypatch.setattr(clima, "buscar_json", fontes(chuva_prob={0: 85}))

    def fora(agora=None):
        raise TimeoutError()
    monkeypatch.setattr(kmd, "alertas_do_feed", fora)
    p = clima.previsao()
    assert len(p["dias"]) == 7 and p["avisos"] == []
    assert p["resumo"] == clima.KMD_FORA  # não diz "sem avisos" quando não conseguiu ler a fonte


def test_sem_coordenadas_explica_o_que_falta(cliente, monkeypatch):
    monkeypatch.delenv("CEF_ESCOLA_LAT")
    r = cliente.get("/v1/clima", headers=passe(cliente))
    assert r.status_code == 503 and "CEF_ESCOLA_LAT" in r.json()["detail"]
