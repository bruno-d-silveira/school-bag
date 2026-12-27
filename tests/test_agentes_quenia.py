"""Testes do idioma do relato, da tradução, do adaptador do Quênia (KMD) e das regras de escola.
Sem internet e sem modelo de verdade."""
from datetime import date, timedelta

import pytest

import app.agentes.kmd as kmd
from tests.test_agentes import modelo_falso, sem_modelo  # noqa: F401  (fixture automática e ajudante)
from tests.test_escola import cliente, passe, passe_professor  # noqa: F401

NAIROBI = ("-1.29", "36.82")
# Um quadrado em volta de Nairóbi, no formato CAP: pares "lat,lon".
POLIGONO_NAIROBI = "-1.5,36.6 -1.0,36.6 -1.0,37.0 -1.5,37.0 -1.5,36.6"
POLIGONO_COSTA = "-4.3,39.4 -3.8,39.4 -3.8,39.9 -4.3,39.9 -4.3,39.4"
HOJE = date.today().isoformat()
DEPOIS = (date.today() + timedelta(days=2)).isoformat()


@pytest.fixture(autouse=True)
def feed_limpo():
    kmd._guardado.clear()
    yield
    kmd._guardado.clear()


def enviar(cliente, aluno_id, texto, idioma="pt"):
    return cliente.post("/v1/registros", headers=passe_professor(cliente),
                        json={"aluno_id": aluno_id, "nome_completo": "Helena Costa", "acompanhamento": texto,
                              "idioma": idioma})


def alerta_cap(evento="Heavy rainfall", severidade="Moderate", poligono=POLIGONO_NAIROBI, status="Actual",
               onset=f"{HOJE}T00:00:00+03:00", expires=f"{DEPOIS}T09:00:00+03:00", ident="urn:oid:teste.1"):
    return f"""<?xml version='1.0' encoding='utf-8'?>
<cap:alert xmlns:cap="urn:oasis:names:tc:emergency:cap:1.2"><cap:identifier>{ident}</cap:identifier>
<cap:sent>2026-12-05T06:00:00+03:00</cap:sent><cap:status>{status}</cap:status><cap:msgType>Alert</cap:msgType>
<cap:info><cap:language>en</cap:language><cap:event>{evento}</cap:event><cap:severity>{severidade}</cap:severity>
<cap:onset>{onset}</cap:onset><cap:expires>{expires}</cap:expires>
<cap:instruction>Avoid crossing flooded roads and swollen rivers.</cap:instruction>
<cap:area><cap:areaDesc>Teste</cap:areaDesc><cap:polygon>{poligono}</cap:polygon></cap:area></cap:info></cap:alert>""".encode()


def feed(monkeypatch, *alertas):
    """Troca a rede: o RSS lista os alertas, e cada link devolve o XML CAP dele."""
    links = {f"https://meteo.go.ke/api/cap/{i}.xml": a for i, a in enumerate(alertas)}
    rss = "<rss><channel>" + "".join(f"<item><link>{l}</link></item>" for l in links) + "</channel></rss>"

    def buscar(url):
        if url == kmd.RSS:
            return rss.encode()
        return links[url]
    monkeypatch.setattr(kmd, "buscar_texto", buscar)


def no_quenia(monkeypatch, lat_lon=NAIROBI):
    monkeypatch.setenv("CEF_LOCAL_DO_CENARIO", "quenia")
    if lat_lon:
        monkeypatch.setenv("CEF_ESCOLA_LAT", lat_lon[0])
        monkeypatch.setenv("CEF_ESCOLA_LON", lat_lon[1])


# ---------- Idioma do relato ----------

def test_relato_em_ingles_passa_pelo_motor(cliente):
    enviar(cliente, "A0002", "He threatened a classmate after school.", idioma="en")
    p = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).json()
    assert [c["nivel"] for c in p["casos"]] == ["urgente"] and p["casos"][0]["temas"] == ["ameaça"]


def test_relato_em_suaili_vai_para_leitura_humana_sem_chave(cliente):
    enviar(cliente, "A0002", "Alimtishia mwenzake baada ya shule.", idioma="sw")
    reg = cliente.get("/v1/registros", headers=passe(cliente)).json()[0]
    assert reg["idioma"] == "sw" and reg["leitura_humana"] is True and reg["chaves"] == []
    # Nenhuma chave inventada: o caso não entra na pauta pelo motor...
    p = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).json()
    assert p["casos"] == []
    # ...mas a pauta não silencia: conta o relato que espera leitura humana, sem nome.
    humana = [a for a in p["avisos_da_escola"] if a["tipo"] == "leitura_humana"]
    assert len(humana) == 1 and humana[0]["texto"].startswith("1 relato") and "Caio" not in humana[0]["texto"]


def test_relato_sem_idioma_continua_portugues(cliente):
    r = cliente.post("/v1/registros", headers=passe_professor(cliente),
                     json={"aluno_id": "A0002", "nome_completo": "Helena Costa", "acompanhamento": "Caio ameaçou um colega."})
    assert r.status_code == 201
    reg = cliente.get("/v1/registros", headers=passe(cliente)).json()[0]
    assert reg["idioma"] == "pt" and reg["leitura_humana"] is False and reg["chaves"] == ["ameaça"]


# ---------- Tradução: só com modelo local ----------

def test_traducao_desligada_sem_modelo(cliente):
    enviar(cliente, "A0002", "Alimtishia mwenzake baada ya shule.", idioma="sw")
    pedido = {"registro_id": 1, "para": "en"}
    assert cliente.post("/v1/agentes/traducao", headers=passe(cliente), json=pedido).status_code == 409


@pytest.mark.parametrize("env", [
    {"CEF_LLM_PROVEDOR": "ollama", "OLLAMA_URL": "http://servidor-de-fora.example:11434"},
    {"CEF_LLM_PROVEDOR": "ollama", "OLLAMA_URL": "http://localhost.fora.example:11434"},
    {"CEF_LLM_PROVEDOR": "ollama", "OLLAMA_URL": "http://localhost@fora.example:11434"},
    {"CEF_LLM_PROVEDOR": "ollama", "CEF_LLM_MODELO": "gemma4:cloud"},
    {"CEF_LLM_PROVEDOR": "ollama", "CEF_LLM_MODELO": "gpt-oss:120b-Cloud"},
    {"CEF_LLM_PROVEDOR": "compativel", "CEF_LLM_URL": "http://localhost:11434/v1", "CEF_LLM_MODELO": "gemma4:cloud"},
    {"CEF_LLM_PROVEDOR": "compativel", "CEF_LLM_URL": "https://openrouter.ai/api/v1", "CEF_LLM_MODELO": "qualquer"},
    {"CEF_LLM_PROVEDOR": "groq", "GROQ_API_KEY": "chave-de-teste"},
])
def test_nada_sai_por_nenhum_desvio(cliente, monkeypatch, env):
    """Endereço de fora, ou modelo de nuvem atrás do endereço local: a tradução recusa, a pauta sai das regras, e nada é enviado."""
    enviar(cliente, "A0002", "Alimtishia mwenzake baada ya shule.", idioma="sw")
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    enviado = []
    monkeypatch.setattr("app.agentes.modelo.enviar", lambda m: enviado.append(m))
    cab = passe(cliente)
    assert cliente.get("/v1/agentes/configuracao", headers=cab).json()["traducao"] is False
    assert cliente.post("/v1/agentes/traducao", headers=cab, json={"registro_id": 1, "para": "en"}).status_code == 409
    assert cliente.get("/v1/agentes/coordenacao", headers=cab).json()["texto_escrito_por"] == "regras"
    assert enviado == []


def test_modelo_local_vai_sem_proxy_e_sem_ferramentas(monkeypatch):
    """O pedido local não passa pelo proxy do computador, e o modelo não recebe ferramenta nenhuma."""
    import io
    import json
    from app.agentes import modelo as m
    monkeypatch.setenv("CEF_LLM_PROVEDOR", "ollama")
    monkeypatch.delenv("OLLAMA_URL", raising=False)
    pedidos = []

    def direto(pedido, timeout):
        pedidos.append(json.loads(pedido.data))
        return io.BytesIO(b"{}")
    monkeypatch.setattr(m._SEM_PROXY, "open", direto)
    monkeypatch.setattr(m.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(AssertionError("passou pelo proxy")))
    m.enviar([{"role": "user", "content": "x"}])
    assert set(pedidos[0]) == {"model", "messages", "temperature", "max_tokens"}


def test_traducao_com_ollama_fica_na_trilha(cliente, monkeypatch):
    enviado = modelo_falso(monkeypatch, resposta="He threatened a classmate after school.")
    enviar(cliente, "A0002", "Alimtishia mwenzake baada ya shule.", idioma="sw")
    cab = passe(cliente)
    t = cliente.post("/v1/agentes/traducao", headers=cab, json={"registro_id": 1, "para": "en"}).json()
    assert t["texto"].startswith("He threatened") and t["de"] == "sw" and t["traduzido_por"] == "ollama:modelo-de-teste"
    assert "Alimtishia" in enviado[0][1]["content"]
    acoes = [a["acao"] for a in cliente.get("/v1/alunos/A0002/acessos", headers=cab).json()]
    assert "relato_traduzido" in acoes


def test_traducao_com_modelo_fora_do_ar(cliente, monkeypatch):
    modelo_falso(monkeypatch, falhar=True)
    enviar(cliente, "A0002", "Alimtishia mwenzake baada ya shule.", idioma="sw")
    r = cliente.post("/v1/agentes/traducao", headers=passe(cliente), json={"registro_id": 1, "para": "en"})
    assert r.status_code == 503


def test_professor_nao_traduz(cliente, monkeypatch):
    modelo_falso(monkeypatch)
    r = cliente.post("/v1/agentes/traducao", headers=passe_professor(cliente), json={"registro_id": 1, "para": "en"})
    assert r.status_code == 403


# ---------- Adaptador do Quênia (KMD) ----------

def test_quenia_alerta_que_cobre_a_escola(cliente, monkeypatch):
    no_quenia(monkeypatch)
    feed(monkeypatch, alerta_cap(severidade="Severe"))
    a = cliente.get("/v1/agentes/cenario", headers=passe_professor(cliente)).json()
    assert a["emitir"] is True and a["nivel"] == "alerta" and a["local"] == "Kenya (KMD)"
    assert a["avisos"][0]["severidade_cap"] == "Severe" and "Kenya Red Cross 1199" in a["comunicado"]


def test_quenia_alerta_de_outra_regiao_nao_vale(cliente, monkeypatch):
    no_quenia(monkeypatch)
    feed(monkeypatch, alerta_cap(poligono=POLIGONO_COSTA))
    assert cliente.get("/v1/agentes/cenario", headers=passe(cliente)).json()["emitir"] is False


def test_quenia_minor_teste_e_vencido_nao_acendem(cliente, monkeypatch):
    no_quenia(monkeypatch)
    feed(monkeypatch, alerta_cap(severidade="Minor"), alerta_cap(status="Exercise", ident="x2"),
         alerta_cap(onset="2026-01-01T06:00:00+03:00", expires="2026-01-02T06:00:00+03:00", ident="x3"))
    assert cliente.get("/v1/agentes/cenario", headers=passe(cliente)).json()["emitir"] is False


def test_quenia_sem_coordenadas_nao_chuta(cliente, monkeypatch):
    no_quenia(monkeypatch, lat_lon=None)
    monkeypatch.delenv("CEF_ESCOLA_LAT", raising=False)
    monkeypatch.delenv("CEF_ESCOLA_LON", raising=False)
    r = cliente.get("/v1/agentes/cenario", headers=passe(cliente))
    assert r.status_code == 501 and "CEF_ESCOLA_LAT" in r.json()["detail"]


def test_quenia_feed_fora_do_ar_responde_503(cliente, monkeypatch):
    no_quenia(monkeypatch)

    def sem_rede(url):
        raise TimeoutError("sem rede")
    monkeypatch.setattr(kmd, "buscar_texto", sem_rede)
    assert cliente.get("/v1/agentes/cenario", headers=passe(cliente)).status_code == 503


# ---------- Regras de escola: só para a coordenação ----------

def test_fome_coletiva_a_partir_de_tres_alunos(cliente, monkeypatch):
    no_quenia(monkeypatch)  # escola com coordenadas e feed do KMD vazio: só a regra da fome fala
    for aluno in ("A0002", "A0004"):
        enviar(cliente, aluno, "Chegou com fome, sem merenda.")
    p = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).json()
    assert p["avisos_da_escola"] == []  # com 2, o número apontaria quem é
    enviar(cliente, "A0006", "He was hungry, no lunch today.", idioma="en")
    p = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).json()
    fome = [a for a in p["avisos_da_escola"] if a["tipo"] == "fome_coletiva"]
    assert len(fome) == 1 and fome[0]["texto"].startswith("3 alunos")
    for proibido in ("ALUNO-", "Caio", "Felipe", "Igor", "A000"):
        assert proibido not in fome[0]["texto"]


def test_aviso_da_escola_nao_vai_para_o_professor(cliente):
    assert cliente.get("/v1/agentes/coordenacao", headers=passe_professor(cliente)).status_code == 403


def test_lembrete_da_malaria_depois_da_chuva_no_quenia(cliente, monkeypatch):
    no_quenia(monkeypatch)
    feed(monkeypatch, alerta_cap())
    p = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).json()
    malaria = [a for a in p["avisos_da_escola"] if a["tipo"] == "lembrete_malaria"]
    assert len(malaria) == 1 and malaria[0]["ate"]
    # O feed some, o alerta guardado continua valendo.
    kmd._guardado.clear()
    feed(monkeypatch)
    p = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).json()
    assert any(a["tipo"] == "lembrete_malaria" for a in p["avisos_da_escola"])


def test_sem_alerta_de_chuva_nao_ha_lembrete_da_malaria(cliente):
    p = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).json()
    assert not any(a["tipo"] == "lembrete_malaria" for a in p["avisos_da_escola"])


def test_feed_fora_do_ar_nao_derruba_a_pauta(cliente, monkeypatch):
    no_quenia(monkeypatch)

    def sem_rede(url):
        raise TimeoutError("sem rede")
    monkeypatch.setattr(kmd, "buscar_texto", sem_rede)
    r = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente))
    assert r.status_code == 200 and r.json()["avisos_da_escola"][0]["tipo"] == "fonte_indisponivel"


# ---------- Painel de mar e chuva no Quênia ----------

def fontes_do_quenia(monkeypatch):
    """As fontes do Open-Meteo trocadas por dados montados; guarda as URLs pedidas."""
    import app.clima as clima
    from tests.test_clima import fontes
    pedidas, buscar = [], fontes()
    monkeypatch.setattr(clima, "buscar_json", lambda url: pedidas.append(url) or buscar(url))
    return pedidas


def test_painel_do_quenia_ondas_de_diani_chuva_da_escola_avisos_do_kmd(cliente, monkeypatch):
    no_quenia(monkeypatch)
    vencido = alerta_cap(severidade="Extreme", ident="urn:oid:teste.3", onset="2026-10-20T00:00:00+03:00",
                         expires="2026-10-24T09:00:00+03:00")
    feed(monkeypatch, alerta_cap(severidade="Severe"), alerta_cap(severidade="Minor", ident="urn:oid:teste.2"), vencido)
    pedidas = fontes_do_quenia(monkeypatch)
    c = cliente.get("/v1/clima", headers=passe(cliente)).json()
    assert (c["lugar"], c["praia"], c["orgao"]) == ("Nairobi", "Diani", "KMD")
    assert all("Africa%2FNairobi" in u for u in pedidas)
    assert any("latitude=-4.3&longitude=39.59" in u for u in pedidas)          # a praia
    assert any("latitude=-1.29&longitude=36.82" in u for u in pedidas)         # a chuva, na escola
    assert [a["severidade"] for a in c["avisos"]] == ["Severe"]                # Minor e vencido não entram
    assert c["nivel"] == "alerta" and c["fontes"][0] == "KMD (avisos)"
    assert cliente.get("/v1/agentes/configuracao", headers=passe(cliente)).json()["painel_mar_e_chuva"] is True


def test_painel_do_quenia_sem_aviso_e_aviso_da_semana_em_ingles(cliente, monkeypatch):
    no_quenia(monkeypatch)
    feed(monkeypatch)
    fontes_do_quenia(monkeypatch)
    assert cliente.get("/v1/clima", headers=passe(cliente)).json()["resumo"] == "Sem avisos do KMD para os próximos dias."
    a = cliente.get("/v1/clima/aviso", headers=passe(cliente)).json()
    assert a["assunto"].startswith("Weekly forecast")
    assert "No KMD warnings for Nairobi" in a["texto"] and "Kenya Red Cross 1199" in a["texto"]


def test_painel_do_quenia_sem_coordenadas_explica_o_que_falta(cliente, monkeypatch):
    no_quenia(monkeypatch, lat_lon=None)
    monkeypatch.delenv("CEF_ESCOLA_LAT", raising=False)
    monkeypatch.delenv("CEF_ESCOLA_LON", raising=False)
    r = cliente.get("/v1/clima", headers=passe(cliente))
    assert r.status_code == 503 and "CEF_ESCOLA_LAT" in r.json()["detail"]


# ---------- Espera do KMD ----------

def test_alertas_do_kmd_sao_lidos_ao_mesmo_tempo(monkeypatch):
    import time
    feed(monkeypatch, *[alerta_cap(ident=f"urn:oid:teste.{i}") for i in range(5)])
    rapido = kmd.buscar_texto

    def lento(url):
        if url != kmd.RSS:
            time.sleep(0.3)
        return rapido(url)
    monkeypatch.setattr(kmd, "buscar_texto", lento)
    inicio = time.monotonic()
    alertas = kmd.alertas_do_feed()
    assert time.monotonic() - inicio < 1.0  # 5 x 0,3 s em fila seriam 1,5 s
    assert [a["identificador"] for a in alertas] == [f"urn:oid:teste.{i}" for i in range(5)]  # ordem do feed


def test_um_alerta_que_falha_nao_vira_sem_avisos(monkeypatch):
    feed(monkeypatch, alerta_cap(), alerta_cap(ident="urn:oid:teste.2"))
    rapido = kmd.buscar_texto

    def um_falha(url):
        if url.endswith("/1.xml"):
            raise TimeoutError()
        return rapido(url)
    monkeypatch.setattr(kmd, "buscar_texto", um_falha)
    with pytest.raises(TimeoutError):
        kmd.alertas_do_feed()
    assert not kmd._guardado  # nada guardado pela metade


# ---------- Último alerta guardado ----------

def test_feed_fora_do_ar_mostra_o_ultimo_alerta_guardado(cliente, monkeypatch):
    no_quenia(monkeypatch)
    feed(monkeypatch, alerta_cap(severidade="Severe"))
    h = passe(cliente)
    novo = cliente.get("/v1/agentes/cenario", headers=h).json()
    assert novo["lido_em"] is None and novo["nivel"] == "alerta"
    kmd._guardado.clear()

    def sem_rede(url):
        raise TimeoutError("sem rede")
    monkeypatch.setattr(kmd, "buscar_texto", sem_rede)
    r = cliente.get("/v1/agentes/cenario", headers=h)
    assert r.status_code == 200 and r.json()["lido_em"] and r.json()["nivel"] == "alerta"
    assert r.json()["comunicado"] == novo["comunicado"]


def test_alerta_guardado_que_venceu_nao_acende(cliente, monkeypatch):
    from datetime import datetime, timezone
    from app.agentes import cenario
    no_quenia(monkeypatch)
    feed(monkeypatch, alerta_cap(severidade="Severe"))
    cliente.get("/v1/agentes/cenario", headers=passe(cliente))
    quadro, lido_em = cenario.ultimo(cliente.app.state.escola, "quenia", agora=datetime(2030, 1, 1, tzinfo=timezone.utc))
    assert quadro["avisos"] == [] and quadro["nivel"] == "normal" and lido_em
