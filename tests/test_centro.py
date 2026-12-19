"""Testes do centro da entidade: banco cifrado, papéis, registro declarado, consentimento e trilha."""
from datetime import date

import pytest
from fastapi.testclient import TestClient

import centro.main as main
from centro.banco import Centro, ChaveErrada
from centro.primeiro_acesso import criar

CHAVE = "chave-de-teste-do-centro"
SENHA = "senha-de-teste-123"


@pytest.fixture()
def caminho(tmp_path):
    return tmp_path / "centro.db"


@pytest.fixture()
def cliente(caminho, monkeypatch):
    monkeypatch.setenv("CEF_CENTRO_BANCO", str(caminho))
    monkeypatch.setenv("CEF_CENTRO_CHAVE", CHAVE)
    criar(Centro(caminho, CHAVE), "Admin. Teste Um", SENHA)
    with TestClient(main.app) as c:
        yield c


def entrar(cliente, funcionario_id="F001", senha=SENHA) -> dict:
    r = cliente.post("/v1/login", json={"funcionario_id": funcionario_id, "senha": senha})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['passe']}"}


def nascido_ha(anos: int) -> str:
    hoje = date.today()
    return date(hoje.year - anos, 1, 1).isoformat()


RESPONSAVEL = {"nome": "Mary Achieng", "parentesco": "mãe", "como_conferido": "formulario_assinado"}
SO_REGISTRO = ["registro_escolar"]
TERMO_COMPLETO = ["registro_escolar", "acompanhamento_de_caso", "contato_com_a_familia"]


def escola(cliente, adm) -> str:
    r = cliente.post("/v1/escolas", headers=adm, json={"nome": "Escola Teste", "local": "Kayole, Nairobi"})
    assert r.status_code == 201, r.text
    return r.json()["escola"]["id"]


# ---------- banco cifrado ----------

def test_o_arquivo_do_banco_e_ilegivel_sem_a_chave(caminho):
    Centro(caminho, CHAVE).preparar()
    cabecalho = caminho.read_bytes()[:16]
    assert cabecalho != b"SQLite format 3\x00"
    with pytest.raises(ChaveErrada):
        Centro(caminho, "outra-chave").preparar()


def test_sem_chave_o_centro_nao_abre(caminho):
    with pytest.raises(ChaveErrada):
        Centro(caminho, "")


def test_saude_diz_que_o_banco_e_cifrado(cliente):
    r = cliente.get("/health").json()
    assert r["banco_cifrado"] is True and r["cifra"].startswith("SQLCipher 4")


# ---------- acesso ----------

def test_sem_passe_nada_abre(cliente):
    for rota in ("/v1/escolas", "/v1/alunos", "/v1/funcionarios", "/v1/trilha"):
        assert cliente.get(rota).status_code == 401


def test_primeiro_acesso_so_com_o_centro_vazio(cliente, caminho):
    with pytest.raises(SystemExit):
        criar(Centro(caminho, CHAVE), "Outra Pessoa", SENHA)


def test_cinco_senhas_erradas_travam_o_login(cliente):
    for _ in range(5):
        assert cliente.post("/v1/login", json={"funcionario_id": "F001", "senha": "errada"}).status_code == 401
    assert cliente.post("/v1/login", json={"funcionario_id": "F001", "senha": SENHA}).status_code == 429


def test_protecao_de_dados_le_mas_nao_registra(cliente):
    adm = entrar(cliente)
    r = cliente.post("/v1/funcionarios", headers=adm,
                     json={"nome": "Encarregada de Dados", "papel": "protecao_de_dados", "senha": SENHA})
    assert r.status_code == 201 and r.json()["id"] == "F002"
    dpo = entrar(cliente, "F002")
    assert cliente.get("/v1/trilha", headers=dpo).status_code == 200
    assert cliente.post("/v1/escolas", headers=dpo, json={"nome": "X escola", "local": "Nairobi"}).status_code == 403


def test_revogar_funcionario_vale_na_hora_e_ninguem_revoga_a_si(cliente):
    adm = entrar(cliente)
    cliente.post("/v1/funcionarios", headers=adm, json={"nome": "Admin. Dois", "papel": "administracao", "senha": SENHA})
    dois = entrar(cliente, "F002")
    assert cliente.patch("/v1/funcionarios/F001", headers=adm, json={"ativo": False}).status_code == 422
    assert cliente.patch("/v1/funcionarios/F002", headers=adm, json={"ativo": False}).status_code == 200
    assert cliente.get("/v1/escolas", headers=dois).status_code == 401


# ---------- escolas ----------

def test_a_chave_da_escola_aparece_uma_vez_e_so_o_hash_fica(cliente, caminho):
    adm = entrar(cliente)
    r = cliente.post("/v1/escolas", headers=adm, json={"nome": "Escola Teste", "local": "Kayole, Nairobi"}).json()
    chave = r["chave"]
    assert "chave" not in cliente.get("/v1/escolas", headers=adm).json()[0]
    c = Centro(caminho, CHAVE)
    assert c.escola_da_chave(chave)["id"] == "S001"
    assert cliente.patch("/v1/escolas/S001", headers=adm, json={"ativo": False}).json()["ativa"] is False
    assert c.escola_da_chave(chave) is None


# ---------- alunos e consentimento ----------

def test_menor_sem_responsavel_nao_entra(cliente):
    adm = entrar(cliente)
    eid = escola(cliente, adm)
    r = cliente.post("/v1/alunos", headers=adm,
                     json={"escola_id": eid, "matricula": "K001", "nome": "Aluno Teste", "nascimento": nascido_ha(11), "finalidades": SO_REGISTRO})
    assert r.status_code == 422 and "responsável" in r.json()["detail"]


def test_menor_entra_com_responsavel_conferido_e_consentimento_datado(cliente):
    adm = entrar(cliente)
    eid = escola(cliente, adm)
    r = cliente.post("/v1/alunos", headers=adm, json={"escola_id": eid, "matricula": "K001", "nome": "Aluno Teste",
                                                      "nascimento": nascido_ha(11), "responsavel": RESPONSAVEL, "finalidades": SO_REGISTRO})
    assert r.status_code == 201, r.text
    a = r.json()
    assert a["menor"] and a["ativo"]
    assert a["responsaveis"][0]["como_conferido"] == "formulario_assinado"
    c = a["consentimentos"][0]
    assert c["finalidade"] == "registro_escolar" and c["valido"] and c["responsavel_id"] == a["responsaveis"][0]["id"]
    assert c["dado_em"][-6] in "+-"  # a hora vai com o fuso


def test_maior_de_18_consente_por_si(cliente):
    adm = entrar(cliente)
    eid = escola(cliente, adm)
    a = cliente.post("/v1/alunos", headers=adm, json={"escola_id": eid, "matricula": "K009", "nome": "Aluna Adulta",
                                                      "nascimento": nascido_ha(19), "finalidades": SO_REGISTRO}).json()
    assert not a["menor"] and a["consentimentos"][0]["responsavel_id"] is None


def test_consentimento_de_menor_so_de_responsavel_dele(cliente):
    adm = entrar(cliente)
    eid = escola(cliente, adm)
    a = cliente.post("/v1/alunos", headers=adm, json={"escola_id": eid, "matricula": "K001", "nome": "Aluno Teste",
                                                      "nascimento": nascido_ha(11), "responsavel": RESPONSAVEL, "finalidades": SO_REGISTRO}).json()
    rota = f"/v1/alunos/{a['id']}/consentimentos"
    assert cliente.post(rota, headers=adm, json={"finalidade": "contato_com_a_familia"}).status_code == 422
    rid = a["responsaveis"][0]["id"]
    r = cliente.post(rota, headers=adm, json={"finalidade": "contato_com_a_familia", "responsavel_id": rid})
    assert r.status_code == 201
    assert cliente.post(rota, headers=adm, json={"finalidade": "contato_com_a_familia", "responsavel_id": rid}).status_code == 422


def test_revogar_o_registro_tira_o_aluno_da_lista_ativa(cliente):
    adm = entrar(cliente)
    eid = escola(cliente, adm)
    a = cliente.post("/v1/alunos", headers=adm, json={"escola_id": eid, "matricula": "K001", "nome": "Aluno Teste",
                                                      "nascimento": nascido_ha(11), "responsavel": RESPONSAVEL, "finalidades": SO_REGISTRO}).json()
    cid = a["consentimentos"][0]["id"]
    depois = cliente.post(f"/v1/consentimentos/{cid}/revogar", headers=adm).json()
    assert not depois["ativo"] and depois["consentimentos"][0]["revogado_por"] == "F001"
    assert cliente.get("/v1/escolas", headers=adm).json()[0]["alunos_ativos"] == 0
    assert cliente.post(f"/v1/consentimentos/{cid}/revogar", headers=adm).status_code == 422


def test_matricula_repetida_na_mesma_escola_e_recusada(cliente):
    adm = entrar(cliente)
    eid = escola(cliente, adm)
    corpo = {"escola_id": eid, "matricula": "K001", "nome": "Aluno Teste", "nascimento": nascido_ha(11),
             "responsavel": RESPONSAVEL, "finalidades": SO_REGISTRO}
    assert cliente.post("/v1/alunos", headers=adm, json=corpo).status_code == 201
    assert cliente.post("/v1/alunos", headers=adm, json=corpo).status_code == 422


# ---------- trilha ----------

def test_cada_leitura_de_aluno_fica_na_trilha_e_a_trilha_nao_se_apaga(cliente, caminho):
    adm = entrar(cliente)
    eid = escola(cliente, adm)
    a = cliente.post("/v1/alunos", headers=adm, json={"escola_id": eid, "matricula": "K001", "nome": "Aluno Teste",
                                                      "nascimento": nascido_ha(11), "responsavel": RESPONSAVEL, "finalidades": SO_REGISTRO}).json()
    cliente.get(f"/v1/alunos/{a['id']}", headers=adm)
    acoes = [l["acao"] for l in cliente.get("/v1/trilha", headers=adm).json()]
    assert acoes[:4] == ["abriu_aluno", "registrou_aluno", "registrou_escola", "entrou"]
    c = Centro(caminho, CHAVE)
    with pytest.raises(Exception, match="só aceita inclusão"):
        with c._con() as con:
            con.execute("delete from trilha")


# ---------- termo de adesão, validade anual, tutela ----------

def aluno_com_termo(cliente, adm, eid, finalidades=None, responsavel=None, matricula="K001") -> dict:
    r = cliente.post("/v1/alunos", headers=adm, json={
        "escola_id": eid, "matricula": matricula, "nome": "Aluno Teste", "nascimento": nascido_ha(11),
        "responsavel": responsavel or RESPONSAVEL, "finalidades": finalidades or TERMO_COMPLETO})
    assert r.status_code == 201, r.text
    return r.json()


def test_o_termo_da_matricula_grava_cada_finalidade_ate_o_fim_do_ano_letivo(cliente):
    adm = entrar(cliente)
    a = aluno_com_termo(cliente, adm, escola(cliente, adm))
    assert {c["finalidade"] for c in a["consentimentos"]} == set(TERMO_COMPLETO)
    assert all(c["valido_ate"] == f"{date.today().year}-12-31" for c in a["consentimentos"])
    assert a["registro_em_dia"]


def test_termo_sem_registro_escolar_e_recusado(cliente):
    adm = entrar(cliente)
    eid = escola(cliente, adm)
    r = cliente.post("/v1/alunos", headers=adm, json={"escola_id": eid, "matricula": "K001", "nome": "Aluno Teste",
                     "nascimento": nascido_ha(11), "responsavel": RESPONSAVEL, "finalidades": ["contato_com_a_familia"]})
    assert r.status_code == 422


def test_crianca_orfa_entra_pelo_documento_de_tutela(cliente):
    adm = entrar(cliente)
    tutela = {"nome": "Lar Infantil Teste", "parentesco": "tutor legal", "como_conferido": "documento_de_tutela"}
    a = aluno_com_termo(cliente, adm, escola(cliente, adm), responsavel=tutela)
    assert a["responsaveis"][0]["como_conferido"] == "documento_de_tutela"


def test_termo_vencido_tira_o_registro_de_dia_e_a_renovacao_devolve(cliente, caminho):
    adm = entrar(cliente)
    a = aluno_com_termo(cliente, adm, escola(cliente, adm))
    c = Centro(caminho, CHAVE)
    with c._con() as con:
        con.execute("update consentimentos set valido_ate = '2020-12-31'")
    c.fechar()
    vencido = cliente.get(f"/v1/alunos/{a['id']}", headers=adm).json()
    assert not vencido["registro_em_dia"] and not any(x["valido"] for x in vencido["consentimentos"])
    rid = a["responsaveis"][0]["id"]
    r = cliente.post(f"/v1/alunos/{a['id']}/renovacao", headers=adm,
                     json={"finalidades": TERMO_COMPLETO, "responsavel_id": rid})
    assert r.status_code == 201 and r.json()["registro_em_dia"]
    assert cliente.post(f"/v1/alunos/{a['id']}/renovacao", headers=adm,
                        json={"finalidades": TERMO_COMPLETO, "responsavel_id": rid}).status_code == 422


# ---------- livro de registro ----------

def test_livro_de_registro_sai_em_csv_e_fica_na_trilha(cliente):
    adm = entrar(cliente)
    aluno_com_termo(cliente, adm, escola(cliente, adm))
    r = cliente.get("/v1/livro?formato=csv", headers=adm)
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    texto = r.content.decode("utf-8-sig")
    assert texto.startswith("escola_id,matricula,nome") and "Mary Achieng (mãe, formulario_assinado)" in texto
    assert cliente.get("/v1/trilha", headers=adm).json()[0]["acao"] == "exportou_livro_csv"
    assert cliente.get("/v1/livro").status_code == 401
