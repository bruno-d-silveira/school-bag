"""Fase 2: a escola monta, assina e manda a remessa; o centro confere e guarda. Internet e pen drive."""
import json

import pytest
from fastapi.testclient import TestClient

import app.remessa as remessa_escola
import centro.main as centro_main
from centro import remessa as rm
from centro.banco import Centro
from centro.primeiro_acesso import criar
from tests.test_agentes import sem_modelo  # noqa: F401  (fixture automática: sem modelo)
from tests.test_escola import cliente, enviar, passe  # noqa: F401

CHAVE_DO_BANCO = "chave-de-teste-do-centro"
SENHA = "senha-de-teste-123"
AMEACA = "Ameaçou o colega na saída e mostrou uma faca."


@pytest.fixture()
def centro(tmp_path, monkeypatch):
    caminho = tmp_path / "centro.db"
    monkeypatch.setenv("CEF_CENTRO_BANCO", str(caminho))
    monkeypatch.setenv("CEF_CENTRO_CHAVE", CHAVE_DO_BANCO)
    criar(Centro(caminho, CHAVE_DO_BANCO), "Admin. Teste Um", SENHA)
    with TestClient(centro_main.app) as c:
        yield c


def adm(centro) -> dict:
    r = centro.post("/v1/login", json={"funcionario_id": "F001", "senha": SENHA})
    return {"Authorization": f"Bearer {r.json()['passe']}"}


@pytest.fixture()
def escola_registrada(centro, monkeypatch) -> dict:
    """Registra a escola no centro e põe a chave dela no .env da escola (CEF_ESCOLA_ID e CEF_ESCOLA_CHAVE)."""
    r = centro.post("/v1/escolas", headers=adm(centro), json={"nome": "Escola Teste", "local": "Kayole, Nairobi"}).json()
    monkeypatch.setenv("CEF_ESCOLA_ID", r["escola"]["id"])
    monkeypatch.setenv("CEF_ESCOLA_CHAVE", r["chave"])
    monkeypatch.setenv("CEF_CENTRO_URL", "http://centro.teste")
    return {"id": r["escola"]["id"], "chave": r["chave"]}


@pytest.fixture()
def pela_internet(centro, monkeypatch):
    """O envio da escola cai no TestClient do centro, no lugar da rede."""
    def enviar_ao_centro(remessa, url, chave):
        r = centro.post("/v1/remessas", json=remessa, headers={"X-Chave-Da-Escola": chave})
        if r.status_code != 200:
            raise remessa_escola.CentroFora(f"O centro recusou a remessa ({r.status_code}): {r.text}")
        return r.json()
    monkeypatch.setattr(remessa_escola, "enviar", enviar_ao_centro)


def caso_urgente(cliente):
    assert enviar(cliente, "A0008", "Prof.ª Helena Costa", AMEACA).status_code == 201


def remessa_da_escola(cliente, escola_registrada) -> dict:
    return remessa_escola.montar(cliente.app.state.escola, escola_registrada["id"], escola_registrada["chave"])


# ---------- assinatura ----------

def test_a_remessa_sai_assinada_e_confere_so_com_o_segredo_da_escola(cliente, escola_registrada):
    caso_urgente(cliente)
    r = remessa_da_escola(cliente, escola_registrada)
    assert r["casos"][0]["nivel"] == "imediata" and r["casos"][0]["urgente"]
    assert rm.confere(r, rm.segredo_de_assinatura(escola_registrada["chave"]))
    assert not rm.confere(r, rm.segredo_de_assinatura("chave-de-outra-escola"))
    alterada = json.loads(json.dumps(r))
    alterada["casos"][0]["relato"] += "."
    assert not rm.confere(alterada, rm.segredo_de_assinatura(escola_registrada["chave"]))


# ---------- pela internet ----------

def test_a_coordenacao_manda_e_o_centro_guarda_o_caso(cliente, centro, escola_registrada, pela_internet):
    caso_urgente(cliente)
    recibo = cliente.post("/v1/centro/enviar", headers=passe(cliente))
    assert recibo.status_code == 200, recibo.text
    assert recibo.json()["casos_novos"] == 1 and recibo.json()["via"] == "internet"
    casos = centro.get("/v1/casos", headers=adm(centro)).json()
    assert len(casos) == 1 and casos[0]["matricula"] == "A0008" and casos[0]["nivel"] == "imediata"
    # o aluno ainda não está no registro declarado do centro: o caso entra, com a marca
    assert casos[0]["aluno_registrado"] is False and casos[0]["consentimento_de_acompanhamento"] is False


def test_mandar_de_novo_nao_duplica_o_caso(cliente, centro, escola_registrada, pela_internet):
    caso_urgente(cliente)
    h = passe(cliente)
    cliente.post("/v1/centro/enviar", headers=h)
    segundo = cliente.post("/v1/centro/enviar", headers=h).json()
    assert segundo["casos_novos"] == 0
    assert len(centro.get("/v1/casos", headers=adm(centro)).json()) == 1
    assert len(centro.get("/v1/remessas", headers=adm(centro)).json()) == 2


def test_cada_caso_que_sai_fica_na_trilha_da_escola(cliente, escola_registrada, pela_internet):
    caso_urgente(cliente)
    h = passe(cliente)
    cliente.post("/v1/centro/enviar", headers=h)
    acoes = [a["acao"] for a in cliente.get("/v1/alunos/A0008/acessos", headers=h).json()]
    assert "remessa_internet" in acoes


def test_so_a_coordenacao_manda(cliente, escola_registrada, pela_internet):
    assert cliente.post("/v1/centro/enviar").status_code == 401
    assert cliente.get("/v1/centro/remessa").status_code == 401


def test_escola_sem_chave_no_env_recebe_503(cliente, monkeypatch):
    monkeypatch.delenv("CEF_ESCOLA_CHAVE", raising=False)
    monkeypatch.delenv("CEF_ESCOLA_ID", raising=False)
    r = cliente.post("/v1/centro/enviar", headers=passe(cliente))
    assert r.status_code == 503 and "chave" in r.json()["detail"]


def test_centro_recusa_remessa_alterada_e_anota_a_recusa(cliente, centro, escola_registrada):
    caso_urgente(cliente)
    r = remessa_da_escola(cliente, escola_registrada)
    r["casos"][0]["relato"] = "Texto trocado no caminho."
    resposta = centro.post("/v1/remessas", json=r, headers={"X-Chave-Da-Escola": escola_registrada["chave"]})
    assert resposta.status_code == 401
    assert centro.get("/v1/casos", headers=adm(centro)).json() == []
    assert "recusou_remessa" in [l["acao"] for l in centro.get("/v1/trilha", headers=adm(centro)).json()]


def test_chave_de_outra_escola_nao_manda_por_esta(cliente, centro, escola_registrada):
    outra = centro.post("/v1/escolas", headers=adm(centro), json={"nome": "Outra Escola", "local": "Nairobi"}).json()
    caso_urgente(cliente)
    r = remessa_da_escola(cliente, escola_registrada)
    assert centro.post("/v1/remessas", json=r, headers={"X-Chave-Da-Escola": outra["chave"]}).status_code == 422
    assert centro.post("/v1/remessas", json=r, headers={"X-Chave-Da-Escola": "inventada"}).status_code == 401


def test_escola_desligada_nao_manda(cliente, centro, escola_registrada):
    caso_urgente(cliente)
    r = remessa_da_escola(cliente, escola_registrada)
    centro.patch(f"/v1/escolas/{escola_registrada['id']}", headers=adm(centro), json={"ativo": False})
    assert centro.post("/v1/remessas", json=r, headers={"X-Chave-Da-Escola": escola_registrada["chave"]}).status_code == 401


# ---------- chave nova para a mesma escola ----------

def test_chave_nova_mesmo_codigo_e_a_antiga_para_de_valer(cliente, centro, escola_registrada):
    caso_urgente(cliente)
    antiga = escola_registrada["chave"]
    r = centro.post(f"/v1/escolas/{escola_registrada['id']}/chave", headers=adm(centro))
    assert r.status_code == 200, r.text
    nova = r.json()["chave"]
    assert r.json()["escola"]["id"] == escola_registrada["id"] and nova != antiga
    assert len(centro.get("/v1/escolas", headers=adm(centro)).json()) == 1  # nada de S002 órfã
    com_a_antiga = remessa_escola.montar(cliente.app.state.escola, escola_registrada["id"], antiga)
    assert centro.post("/v1/remessas", json=com_a_antiga, headers={"X-Chave-Da-Escola": antiga}).status_code == 401
    com_a_nova = remessa_escola.montar(cliente.app.state.escola, escola_registrada["id"], nova)
    assert centro.post("/v1/remessas", json=com_a_nova, headers={"X-Chave-Da-Escola": nova}).status_code == 200
    assert "trocou_chave_da_escola" in [l["acao"] for l in centro.get("/v1/trilha", headers=adm(centro)).json()]


def test_chave_nova_so_pela_administracao_e_escola_que_existe(centro, escola_registrada):
    assert centro.post(f"/v1/escolas/{escola_registrada['id']}/chave").status_code == 401
    assert centro.post("/v1/escolas/S999/chave", headers=adm(centro)).status_code == 404


# ---------- pelo pen drive ----------

def test_pen_drive_o_mesmo_arquivo_entra_pela_administracao(cliente, centro, escola_registrada):
    caso_urgente(cliente)
    arquivo = cliente.get("/v1/centro/remessa", headers=passe(cliente))
    assert arquivo.status_code == 200 and "attachment" in arquivo.headers["content-disposition"]
    subir = lambda: centro.post("/v1/remessas/pen-drive", headers=adm(centro),
                                files={"arquivo": ("remessa.json", arquivo.content, "application/json")})
    primeiro = subir()
    assert primeiro.status_code == 200, primeiro.text
    assert primeiro.json()["via"] == "pen_drive" and primeiro.json()["recebida_por"] == "F001"
    assert subir().json()["ja_recebida"] is True
    assert len(centro.get("/v1/casos", headers=adm(centro)).json()) == 1


def test_pen_drive_so_a_administracao_sobe_e_arquivo_estranho_e_recusado(centro, escola_registrada):
    lixo = {"arquivo": ("x.json", b"{nao e json", "application/json")}
    assert centro.post("/v1/remessas/pen-drive", files=lixo).status_code == 401
    assert centro.post("/v1/remessas/pen-drive", headers=adm(centro), files=lixo).status_code == 422


# ---------- o que o centro mostra ----------

def test_caso_aberto_fica_na_trilha_e_numeros_vem_sem_aluno(cliente, centro, escola_registrada, pela_internet):
    caso_urgente(cliente)
    cliente.post("/v1/centro/enviar", headers=passe(cliente))
    h = adm(centro)
    caso_id = centro.get("/v1/casos", headers=h).json()[0]["id"]
    assert centro.get(f"/v1/casos/{caso_id}", headers=h).status_code == 200
    assert centro.get("/v1/trilha", headers=h).json()[0]["acao"] == "abriu_caso"
    numeros = centro.get(f"/v1/escolas/{escola_registrada['id']}/numeros", headers=h).json()
    assert {"ameaca", "arma"} <= {n["chave"] for n in numeros["numeros"]}
    assert all(set(n) == {"ano", "mes", "chave", "n"} for n in numeros["numeros"])


def test_caso_marca_aluno_registrado_e_consentimento(cliente, centro, escola_registrada, pela_internet):
    h = adm(centro)
    a = centro.post("/v1/alunos", headers=h, json={
        "escola_id": escola_registrada["id"], "matricula": "A0008", "nome": "Aluno Teste", "nascimento": "2014-03-01",
        "responsavel": {"nome": "Mary Achieng", "parentesco": "mãe", "como_conferido": "formulario_assinado"},
        "finalidades": ["registro_escolar", "acompanhamento_de_caso"]}).json()
    caso_urgente(cliente)
    cliente.post("/v1/centro/enviar", headers=passe(cliente))
    caso = centro.get("/v1/casos", headers=h).json()[0]
    assert caso["aluno_registrado"] and caso["consentimento_de_acompanhamento"] and caso["aluno_id"] == a["id"]


def test_caso_de_crianca_fora_do_registro_vira_pendencia(cliente, centro, escola_registrada, pela_internet):
    caso_urgente(cliente)
    cliente.post("/v1/centro/enviar", headers=passe(cliente))
    p = centro.get("/v1/pendencias", headers=adm(centro)).json()
    assert p == [{"caso_id": p[0]["caso_id"], "escola_id": escola_registrada["id"], "matricula": "A0008",
                  "nivel": "imediata", "motivo": "fora do registro declarado"}]
