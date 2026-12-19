"""Testes dos dois agentes. Sem internet e sem modelo de verdade: o provedor é trocado por um falso."""
import json
from datetime import datetime, timedelta, timezone

import pytest

import app.agentes.modelo as modelo
import app.agentes.kmd as kmd
from tests.test_escola import cliente, enviar, passe, passe_professor  # noqa: F401  (fixture e ajudantes)


@pytest.fixture(autouse=True)
def sem_modelo(monkeypatch):
    """Todo teste começa sem modelo e com segredo fixo; quem precisa liga o provedor falso."""
    monkeypatch.setenv("CEF_LLM_PROVEDOR", "nenhum")
    monkeypatch.setenv("CEF_SEGREDO_PSEUDONIMO", "segredo-de-teste")
    monkeypatch.setenv("CEF_IDIOMA", "pt")
    monkeypatch.setenv("CEF_LOCAL_DO_CENARIO", "quenia")
    # Sem rede nos testes: o feed do KMD começa vazio e sem coordenadas; quem precisa troca.
    monkeypatch.delenv("CEF_ESCOLA_LAT", raising=False)
    monkeypatch.delenv("CEF_ESCOLA_LON", raising=False)
    monkeypatch.setattr(kmd, "buscar_texto", lambda url: b"<rss><channel></channel></rss>")
    kmd._guardado.clear()


def modelo_falso(monkeypatch, resposta="Resumo da semana.", falhar=False):
    """Liga um provedor que não sai da máquina e guarda tudo o que o agente mandaria ao modelo."""
    enviado = []

    def enviar_falso(mensagens):
        enviado.append(mensagens)
        if falhar:
            raise TimeoutError("sem rede")
        return {"choices": [{"message": {"content": resposta}}]}

    monkeypatch.setenv("CEF_LLM_PROVEDOR", "ollama")
    monkeypatch.setenv("CEF_LLM_MODELO", "modelo-de-teste")
    monkeypatch.setattr(modelo, "enviar", enviar_falso)
    return enviado


def semear(cliente):
    """Três casos: urgente (ameaça), prioritário (dois temas) e acompanhar (um tema)."""
    enviar(cliente, "A0002", "Helena Costa", "Caio ameaçou um colega na saída: disse que ele vai se arrepender.")
    enviar(cliente, "A0004", "Helena Costa", "Felipe faltou a semana toda. Quando veio, ficou isolado no recreio.")
    enviar(cliente, "A0006", "Helena Costa", "Igor chegou com atraso três vezes este mês.")


# ---------- Agente da coordenação ----------

def test_pauta_em_ordem_de_prioridade(cliente):
    semear(cliente)
    r = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente))
    assert r.status_code == 200
    p = r.json()
    assert [c["nivel"] for c in p["casos"]] == ["urgente", "prioritario", "acompanhar"]
    assert len(p["alertas"]) == 1 and p["alertas"][0] == p["casos"][0]["pseudonimo"]
    assert [e["nivel"] for e in p["encaminhamentos"]] == ["urgente", "prioritario"]
    assert p["encaminhamentos"][0]["pedido"] == f"Verifique a situação do aluno {p['casos'][0]['pseudonimo']}."
    assert p["minutos_da_reuniao"] == 20 + 15 + 10
    assert p["texto_escrito_por"] == "regras" and p["pseudonimo_estavel"] is True


def test_pauta_nao_traz_nome_nem_relato(cliente):
    semear(cliente)
    corpo = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).text
    for proibido in ("Caio", "Felipe", "Igor", "A0002", "Turma A", "colega na saída", "Helena"):
        assert proibido not in corpo


def test_o_modelo_so_recebe_pseudonimo_e_tema(cliente, monkeypatch):
    enviado = modelo_falso(monkeypatch)
    semear(cliente)
    p = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).json()
    assert p["texto_escrito_por"] == "ollama:modelo-de-teste" and p["resumo"] == "Resumo da semana."
    dados = enviado[0][1]["content"]
    for proibido in ("Caio", "A0002", "Turma", "colega", "Helena", "@"):
        assert proibido not in dados
    assert set(json.loads(dados)["pauta"][0]) == {"pseudonimo", "nivel", "temas", "abertas", "desde"}


def test_texto_do_modelo_com_nome_cai_nas_regras(cliente, monkeypatch):
    modelo_falso(monkeypatch, resposta="Converse com o Caio Henrique hoje.")
    semear(cliente)
    p = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).json()
    assert p["texto_escrito_por"] == "regras" and "Caio" not in p["resumo"]


def test_modelo_fora_do_ar_nao_derruba_o_agente(cliente, monkeypatch):
    modelo_falso(monkeypatch, falhar=True)
    semear(cliente)
    r = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente))
    assert r.status_code == 200 and r.json()["texto_escrito_por"] == "regras"


def test_sem_ocorrencia_o_agente_nao_inventa_perigo(cliente, monkeypatch):
    enviado = modelo_falso(monkeypatch)
    p = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).json()
    assert p["casos"] == [] and p["alertas"] == [] and enviado == []


def test_chave_descartada_ou_solucionada_sai_da_pauta(cliente):
    semear(cliente)
    cab = passe(cliente)
    for c in cliente.get("/v1/alunos/A0006/chaves", headers=cab).json():
        cliente.post(f"/v1/chaves/{c['id']}/situacao", headers=cab, json={"situacao": "descartada"})
    p = cliente.get("/v1/agentes/coordenacao", headers=cab).json()
    assert [c["nivel"] for c in p["casos"]] == ["urgente", "prioritario"]


def test_pauta_fica_na_trilha_de_auditoria(cliente):
    semear(cliente)
    cab = passe(cliente)
    cliente.get("/v1/agentes/coordenacao", headers=cab)
    acoes = [a["acao"] for a in cliente.get("/v1/alunos/A0002/acessos", headers=cab).json()]
    assert "pauta_do_agente" in acoes


def test_professor_nao_abre_a_pauta(cliente):
    assert cliente.get("/v1/agentes/coordenacao", headers=passe_professor(cliente)).status_code == 403
    assert cliente.get("/v1/agentes/coordenacao").status_code == 401


def test_pauta_em_ingles(cliente):
    semear(cliente)
    p = cliente.get("/v1/agentes/coordenacao?idioma=en", headers=passe(cliente)).json()
    assert p["resumo"].startswith("3 case(s)")


# ---------- Agente de cenário ----------

def test_modelo_que_tira_os_telefones_cai_nas_regras(cliente, monkeypatch):
    """O comunicado do tempo sempre leva os telefones de emergência: sem eles, vale o texto das regras."""
    monkeypatch.setenv("CEF_ESCOLA_LAT", "-1.27")
    monkeypatch.setenv("CEF_ESCOLA_LON", "36.91")
    hoje = datetime.now(timezone.utc).date()
    alerta = {"identificador": "urn:teste", "evento": "Heavy rainfall", "severidade": "Severe",
              "inicio": f"{hoje}T00:00:00+03:00", "fim": f"{hoje + timedelta(days=1)}T23:00:00+03:00",
              "instrucao": "Avoid crossing flooded roads.", "poligonos": ["-1.5,36.6 -1.0,36.6 -1.0,37.1 -1.5,37.1"]}
    monkeypatch.setattr(kmd, "alertas_do_feed", lambda agora=None: [alerta])
    modelo_falso(monkeypatch, resposta="Heavy rain, stay at home.")
    a = cliente.get("/v1/agentes/cenario", headers=passe(cliente)).json()
    assert a["emitir"] is True and a["texto_escrito_por"] == "regras" and "Kenya Red Cross 1199" in a["comunicado"]


def test_lugar_sem_adaptador_nao_usa_a_fonte_de_outro(cliente, monkeypatch):
    monkeypatch.setenv("CEF_LOCAL_DO_CENARIO", "kampala")
    r = cliente.get("/v1/agentes/cenario", headers=passe(cliente))
    assert r.status_code == 501 and "kampala" in r.json()["detail"]


# ---------- "Cole sua API": provedor compatível, local primeiro ----------

def test_compativel_monta_o_endereco_e_a_chave_e_diz_se_e_local(monkeypatch):
    from app.agentes import modelo as m
    monkeypatch.setenv("CEF_LLM_PROVEDOR", "compativel")
    monkeypatch.setenv("CEF_LLM_URL", "https://api.moonshot.ai/v1/")
    monkeypatch.setenv("CEF_LLM_CHAVE", "chave-de-teste")
    monkeypatch.setenv("CEF_LLM_MODELO", "kimi-k2")
    url, cab = m._endereco_e_cabecalhos("compativel")
    assert url == "https://api.moonshot.ai/v1/chat/completions" and cab["Authorization"] == "Bearer chave-de-teste"
    assert m.eh_local() is False and m.assinatura() == "compativel:kimi-k2"
    monkeypatch.setenv("CEF_LLM_URL", "http://localhost:1234/v1")  # LM Studio na mesma máquina
    monkeypatch.delenv("CEF_LLM_CHAVE")
    url, cab = m._endereco_e_cabecalhos("compativel")
    assert url == "http://localhost:1234/v1/chat/completions" and "Authorization" not in cab
    assert m.eh_local() is True


def test_compativel_sem_modelo_deixa_as_regras_escreverem(monkeypatch):
    from app.agentes import modelo as m
    monkeypatch.setenv("CEF_LLM_PROVEDOR", "compativel")
    monkeypatch.setenv("CEF_LLM_URL", "http://localhost:1234/v1")
    monkeypatch.delenv("CEF_LLM_MODELO", raising=False)
    monkeypatch.setattr(m, "enviar", lambda mensagens: (_ for _ in ()).throw(AssertionError("não devia chamar")))
    assert m.escrever("instrução", {"x": 1}) is None and m.assinatura() == "regras"


def test_traducao_so_com_modelo_que_nao_sai_da_maquina(cliente, monkeypatch):
    monkeypatch.setenv("CEF_LLM_PROVEDOR", "compativel")
    monkeypatch.setenv("CEF_LLM_MODELO", "qualquer")
    monkeypatch.setenv("CEF_LLM_URL", "https://openrouter.ai/api/v1")
    assert cliente.get("/v1/agentes/configuracao", headers=passe(cliente)).json()["traducao"] is False
    monkeypatch.setenv("CEF_LLM_URL", "http://127.0.0.1:8080/v1")  # llama.cpp local
    assert cliente.get("/v1/agentes/configuracao", headers=passe(cliente)).json()["traducao"] is True


def test_canal_de_contato_vem_do_env_e_comeca_sem_nenhum(cliente, monkeypatch):
    monkeypatch.delenv("CEF_CANAL", raising=False)
    assert cliente.get("/v1/agentes/configuracao", headers=passe(cliente)).json()["canal"] == "nenhum"
    for canal in ("whatsapp", "sms", "email", "nenhum"):
        monkeypatch.setenv("CEF_CANAL", canal.upper())
        assert cliente.get("/v1/agentes/configuracao", headers=passe(cliente)).json()["canal"] == canal
    monkeypatch.setenv("CEF_CANAL", "pombo-correio")  # valor desconhecido não vira canal
    assert cliente.get("/v1/agentes/configuracao", headers=passe(cliente)).json()["canal"] == "nenhum"
