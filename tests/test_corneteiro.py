"""Testes do Corneteiro: o sino chama, cala quando alguém abre, volta se ninguém resolve, e fecha ao encaminhar ou rever."""
from datetime import datetime, timedelta

from app import corneteiro
from tests.test_agentes import sem_modelo  # noqa: F401  (fixture automática: sem modelo)
from tests.test_escola import cliente, passe, passe_professor  # noqa: F401
from tests.test_ocorrencias import enviar
from tests.test_remessa import centro, escola_registrada, pela_internet  # noqa: F401


def sino(cliente, cab):
    return cliente.get("/v1/corneteiro", headers=cab).json()


def test_caso_grave_toca_e_caso_comum_nao(cliente):
    cab = passe(cliente)
    enviar(cliente, "A0004", "Felipe faltou a semana toda.")
    assert sino(cliente, cab) == []
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    assert [c["registro_id"] for c in sino(cliente, cab)] == [2]


def test_o_sino_nao_leva_nome_tema_nem_texto(cliente):
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    assert set(sino(cliente, passe(cliente))[0]) == {
        "registro_id", "criado_em", "espera_segundos", "situacao", "quem", "toca", "atrasado"}


def test_perguntar_ao_sino_nao_enche_a_trilha(cliente):
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    cab = passe(cliente)
    trilha = cliente.app.state.escola.acessos  # direto do banco: ler a trilha pela API também grava uma linha
    antes = trilha("A0002")
    for _ in range(5):
        sino(cliente, cab)
    assert trilha("A0002") == antes


def test_a_janela_e_de_120_segundos():
    caso = [{"id": 7, "criado_em": "2026-12-26T10:00:00", "aberto_em": None, "aberto_por": None, "assumido_por": None}]
    assert corneteiro.avisos(caso, datetime(2026, 12, 26, 10, 1, 59))[0]["atrasado"] is False
    assert corneteiro.avisos(caso, datetime(2026, 12, 26, 10, 2, 0))[0]["atrasado"] is True


def test_abrir_cala_e_o_sino_volta_se_ninguem_resolver(cliente):
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    cab = passe(cliente)
    assert sino(cliente, cab)[0]["situacao"] == "chamando" and sino(cliente, cab)[0]["toca"] is True
    cliente.get("/v1/registros/1", headers=cab)
    aberto = sino(cliente, cab)[0]
    assert aberto["situacao"] == "aberto" and aberto["toca"] is False and aberto["quem"]
    casos = cliente.app.state.escola.imediatos_em_aberto()
    depois = datetime.fromisoformat(casos[0]["aberto_em"]) + timedelta(seconds=corneteiro.JANELA_SEGUNDOS)
    assert corneteiro.avisos(casos, depois - timedelta(seconds=1))[0]["toca"] is False
    assert corneteiro.avisos(casos, depois)[0]["toca"] is True
    cliente.post("/v1/registros/1/assumir", headers=cab)
    assert corneteiro.avisos(cliente.app.state.escola.imediatos_em_aberto(), depois)[0]["toca"] is False


def test_ver_a_fila_nao_cala_o_sino(cliente):
    """Só abrir o caso conta. A fila aparece sozinha na tela, sem ninguém ter lido."""
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    cab = passe(cliente)
    cliente.get("/v1/registros", headers=cab)
    assert sino(cliente, cab)[0]["toca"] is True


def test_encaminhar_fecha_o_aviso(cliente):
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    cab = passe(cliente)
    cliente.post("/v1/registros/1/encaminhar", headers=cab, json={"destino": "saude"})
    assert sino(cliente, cab) == []


def test_o_recibo_do_centro_so_fecha_o_caso_que_alguem_olhou(cliente, escola_registrada, pela_internet):
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    enviar(cliente, "A0008", "Lucas ameaçou um colega.")
    cab = passe(cliente)
    cliente.get("/v1/registros/1", headers=cab)
    assert cliente.get("/v1/centro/remessa", headers=cab).status_code == 200  # pen drive: sem recibo, nada fecha
    assert len(sino(cliente, cab)) == 2
    assert cliente.post("/v1/centro/enviar", headers=cab).status_code == 200
    assert [(c["registro_id"], c["toca"]) for c in sino(cliente, cab)] == [(2, True)]


def test_assumir_cala_o_sino_e_fica_na_trilha_uma_vez_so(cliente):
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    primeira, segunda = passe(cliente, "C001"), passe(cliente, "C002")
    dono = cliente.post("/v1/registros/1/assumir", headers=primeira).json()
    aviso = sino(cliente, primeira)[0]  # cala, mas o aviso continua na tela, com o nome de quem assumiu
    assert aviso["toca"] is False and aviso["situacao"] == "assumido" and aviso["quem"] == dono["quem"]
    # Quem chega depois fica sabendo com quem está: o primeiro não é trocado.
    assert cliente.post("/v1/registros/1/assumir", headers=segunda).json() == dono
    trilha = cliente.get("/v1/alunos/A0002/acessos", headers=primeira).json()
    assert [a["quem"] for a in trilha if a["acao"] == "caso_assumido"] == [dono["quem"]]


def test_rever_e_aprovar_fecha_o_aviso(cliente):
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    cab = passe(cliente)
    assert cliente.post("/v1/registros/1/aprovar", headers=cab).status_code == 200
    assert sino(cliente, cab) == []


def test_chave_descartada_para_o_sino(cliente):
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    with cliente.app.state.escola._con() as con:
        con.execute("update chaves set situacao = 'descartada' where registro_id = 1")
    assert sino(cliente, passe(cliente)) == []


def test_o_sino_e_so_da_coordenacao(cliente):
    enviar(cliente, "A0002", "Caio desmaiou no recreio.")
    professor = passe_professor(cliente)
    assert cliente.get("/v1/corneteiro").status_code == 401
    assert cliente.get("/v1/corneteiro", headers=professor).status_code == 403
    assert cliente.post("/v1/registros/1/assumir", headers=professor).status_code == 403


def test_so_se_assume_caso_grave_que_existe(cliente):
    enviar(cliente, "A0004", "Felipe faltou a semana toda.")
    cab = passe(cliente)
    assert cliente.post("/v1/registros/1/assumir", headers=cab).status_code == 409
    assert cliente.post("/v1/registros/99/assumir", headers=cab).status_code == 404
