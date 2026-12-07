"""Testes do banco de ocorrências da escola, das chaves de saúde e do limite de login."""
from tests.test_agentes import sem_modelo  # noqa: F401  (fixture automática: sem modelo)
from tests.test_escola import cliente, passe, passe_professor  # noqa: F401


def enviar(cliente, aluno_id, texto, idioma="pt"):
    return cliente.post("/v1/registros", headers=passe_professor(cliente),
                        json={"aluno_id": aluno_id, "nome_completo": "Helena Costa", "acompanhamento": texto,
                              "idioma": idioma})


# ---------- Banco de ocorrências ----------

def test_caso_urgente_entra_sozinho_no_banco_com_nome_e_matricula(cliente):
    enviar(cliente, "A0002", "Caio desmaiou no recreio e estava com febre alta.")
    casos = cliente.get("/v1/ocorrencias", headers=passe(cliente)).json()
    assert len(casos) == 1 and casos[0]["urgente"] is True and casos[0]["nivel"] == "imediata"
    assert casos[0]["nome"] == "Caio Henrique Lima" and casos[0]["matricula"] == "A0002"
    assert set(casos[0]["temas"]) >= {"desmaio", "febre alta"}


def test_caso_comum_so_entra_quando_a_coordenacao_encaminha(cliente):
    enviar(cliente, "A0004", "Felipe faltou a semana toda.")
    cab = passe(cliente)
    assert cliente.get("/v1/ocorrencias", headers=cab).json() == []
    cliente.post("/v1/registros/1/encaminhar", headers=passe(cliente), json={"destino": "saude"})
    casos = cliente.get("/v1/ocorrencias", headers=cab).json()
    assert len(casos) == 1 and casos[0]["destinos"] == ["saude"] and casos[0]["urgente"] is False


def test_pauta_da_entidade_poe_saude_antes_da_atencao(cliente):
    enviar(cliente, "A0004", "Felipe faltou a semana toda.")
    enviar(cliente, "A0006", "Igor está doente, com diarreia.")
    enviar(cliente, "A0008", "Lucas ameaçou um colega.")
    for registro in (1, 2):
        cliente.post(f"/v1/registros/{registro}/encaminhar", headers=passe(cliente), json={"destino": "banco"})
    niveis = [c["nivel"] for c in cliente.get("/v1/ocorrencias", headers=passe(cliente)).json()]
    assert niveis == ["imediata", "saude", "atencao"]


def test_cada_caso_visto_pela_coordenacao_fica_na_trilha(cliente):
    enviar(cliente, "A0002", "Caio ameaçou um colega na saída.")
    cliente.get("/v1/ocorrencias", headers=passe(cliente))
    trilha = cliente.get("/v1/alunos/A0002/acessos", headers=passe(cliente)).json()
    assert any(a["acao"] == "banco_visto" for a in trilha)


def test_o_banco_da_escola_e_so_da_coordenacao(cliente):
    """Professor não abre o banco. Profissionais e administração moram no centro da entidade."""
    assert cliente.get("/v1/ocorrencias").status_code == 401
    assert cliente.get("/v1/ocorrencias", headers=passe_professor(cliente)).status_code == 403
    for rota in ("/v1/profissionais", "/v1/administracao"):
        assert cliente.get(rota, headers=passe(cliente)).status_code == 404, rota


def test_notificacao_fica_na_trilha(cliente):
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    assert cliente.post("/v1/registros/1/notificacao", headers=passe(cliente)).status_code == 204
    acoes = [a["acao"] for a in cliente.get("/v1/alunos/A0002/acessos", headers=passe(cliente)).json()]
    assert "notificacao_aberta" in acoes


# ---------- Chaves de saúde ----------

def test_saude_e_prioritaria_na_pauta_do_agente(cliente):
    enviar(cliente, "A0006", "Igor está doente.")
    p = cliente.get("/v1/agentes/coordenacao", headers=passe(cliente)).json()
    assert p["casos"][0]["nivel"] == "prioritario"


def test_desmaio_em_ingles_e_urgente(cliente):
    enviar(cliente, "A0002", "He fainted during class.", idioma="en")
    reg = cliente.get("/v1/registros", headers=passe(cliente)).json()[0]
    assert reg["alerta"] is True and reg["chaves"] == ["desmaio"]


def test_relato_antigo_sobe_com_a_gravidade_atual_da_chave(tmp_path):
    """Relato gravado quando a fome ainda era 'atencao': ao abrir o banco, vale a gravidade de hoje."""
    from app.escola import Escola
    escola = Escola(tmp_path / "escola.db")
    escola.preparar()
    with escola._con() as con:
        con.execute("insert into chaves (registro_id, aluno_id, chave, gravidade, trecho, situacao, em) "
                    "values (1, 'A0003', 'fome', 'atencao', 'está sem comer', 'aberta', '2026-12-05T18:49:05')")
    escola.preparar()  # o servidor chama ao subir
    with escola._con() as con:
        assert con.execute("select gravidade from chaves where chave = 'fome'").fetchone()[0] == "saude"


# ---------- Limite de tentativas no login ----------

def test_cinco_senhas_erradas_bloqueiam_o_login_por_15_minutos(cliente):
    def coord(senha):
        return cliente.post("/v1/coordenacao/login", json={"coordenador_id": "C001", "senha": senha})
    for _ in range(5):
        assert coord("errada-123").status_code == 401
    bloqueado = coord("coord2026")  # nem a senha certa entra durante o bloqueio
    assert bloqueado.status_code == 429 and "15 min" in bloqueado.json()["detail"]
    assert cliente.post("/v1/coordenacao/login", json={"coordenador_id": "C002", "senha": "coord2026"}).status_code == 200


def test_acerto_zera_a_conta_e_o_bloqueio_passa():
    from app.seguranca import TentativasDeLogin
    agora = [0.0]
    t = TentativasDeLogin(relogio=lambda: agora[0])
    for _ in range(4):
        t.falhou(("professor", "P001"))
    t.limpar(("professor", "P001"))  # acertou na quinta
    t.falhou(("professor", "P001"))
    assert t.minutos_de_bloqueio(("professor", "P001")) == 0
    for _ in range(4):
        t.falhou(("professor", "P001"))
    assert t.minutos_de_bloqueio(("professor", "P001")) == 15
    agora[0] = 15 * 60
    assert t.minutos_de_bloqueio(("professor", "P001")) == 0


def test_relato_antigo_ganha_a_chave_nova_e_o_descarte_fica(tmp_path):
    """Relato salvo antes da chave nova: ao subir, ele passa de novo pelo motor. Chave descartada não volta."""
    from app.escola import Escola
    escola = Escola(tmp_path / "escola.db")
    escola.preparar()
    relato = "Julia came late for the class, she was a little weird about something at her house."
    with escola._con() as con:
        con.execute("insert into registros (id, aluno_id, professor, acompanhamento, predicao, status, criado_em, idioma) "
                    "values (1, 'A0004', 'Prof. Marcos Vieira', ?, '{}', 'aguardando_coordenacao', "
                    "'2026-12-05T23:48:10', 'en')", (relato,))
        con.execute("insert into chaves (registro_id, aluno_id, chave, gravidade, trecho, situacao, em) "
                    "values (1, 'A0004', 'faltas', 'atencao', ?, 'descartada', '2026-12-05T23:48:10')", (relato,))
    escola.preparar()  # o servidor chama ao subir
    escola.preparar()  # e de novo: não duplica
    with escola._con() as con:
        linhas = [tuple(r) for r in con.execute("select chave, situacao, em from chaves where registro_id = 1 order by id")]
    assert linhas == [("faltas", "descartada", "2026-12-05T23:48:10"),
                      ("problemas_familiares", "aberta", "2026-12-05T23:48:10")]
