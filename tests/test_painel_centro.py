"""Fase 3: o painel da administração, o papel de profissional e o agente de resumo do centro."""
from app.agentes import modelo
from tests.test_agentes import sem_modelo  # noqa: F401  (fixture automática: sem modelo)
from tests.test_centro import SENHA, caminho, entrar  # noqa: F401
from tests.test_escola import cliente as cliente_escola  # noqa: F401
from tests.test_remessa import adm, caso_urgente, centro, escola_registrada, pela_internet, passe  # noqa: F401


def test_o_painel_abre_na_raiz_e_o_swagger_continua(centro):
    r = centro.get("/")
    assert r.status_code == 200 and "Organisation centre" in r.text and r.url.path == "/painel"
    assert centro.get("/docs").status_code == 200


def test_profissional_ve_os_casos_e_nada_mais(centro, cliente_escola, escola_registrada, pela_internet):
    caso_urgente(cliente_escola)
    cliente_escola.post("/v1/centro/enviar", headers=passe(cliente_escola))
    centro.post("/v1/funcionarios", headers=adm(centro),
                json={"nome": "Dra. Teste Saúde", "papel": "profissional", "senha": SENHA})
    pro = entrar(centro, "F002")
    casos = centro.get("/v1/casos", headers=pro).json()
    assert len(casos) == 1 and centro.get(f"/v1/casos/{casos[0]['id']}", headers=pro).status_code == 200
    for rota in ("/v1/alunos", "/v1/escolas", "/v1/livro", "/v1/trilha", "/v1/funcionarios", "/v1/pendencias",
                 "/v1/remessas", "/v1/agentes/resumo"):
        assert centro.get(rota, headers=pro).status_code == 403, rota
    acoes = [(l["quem"], l["acao"]) for l in centro.get("/v1/trilha", headers=adm(centro)).json()]
    assert ("F002", "abriu_caso") in acoes


def test_resumo_le_so_numeros_e_avisa_pelas_regras(centro, cliente_escola, escola_registrada, pela_internet):
    caso_urgente(cliente_escola)
    cliente_escola.post("/v1/centro/enviar", headers=passe(cliente_escola))
    centro.post("/v1/escolas", headers=adm(centro), json={"nome": "Escola Calada", "local": "Nairobi"})
    r = centro.get("/v1/agentes/resumo?idioma=en", headers=adm(centro)).json()
    assert r["texto_escrito_por"] == "regras"
    assert r["numeros"]["casos_por_nivel"]["imediata"] == 1
    assert "1 immediate case(s) to follow today." in r["alertas"]
    assert "Escola Calada has never sent its cases." in r["alertas"]
    assert any("regularised" in a for a in r["alertas"])
    nome = centro.get("/v1/casos", headers=adm(centro)).json()[0]["nome"]
    assert nome.split()[0] not in r["texto"] and "relato" not in str(r["numeros"])
    assert "pediu_resumo" in [l["acao"] for l in centro.get("/v1/trilha", headers=adm(centro)).json()]


def test_texto_do_modelo_com_nome_de_aluno_cai_nas_regras(centro, cliente_escola, escola_registrada, pela_internet,
                                                          monkeypatch):
    caso_urgente(cliente_escola)
    cliente_escola.post("/v1/centro/enviar", headers=passe(cliente_escola))
    nome = centro.get("/v1/casos", headers=adm(centro)).json()[0]["nome"]
    monkeypatch.setattr(modelo, "escrever", lambda instrucao, dados: f"Resumo: {nome} precisa de atenção.")
    r = centro.get("/v1/agentes/resumo?idioma=pt", headers=adm(centro)).json()
    assert r["texto_escrito_por"] == "regras" and nome not in r["texto"]
    assert r["texto"].startswith("1 caso(s) no banco da entidade")


def test_texto_do_modelo_sem_nome_passa(centro, monkeypatch):
    monkeypatch.setattr(modelo, "escrever", lambda instrucao, dados: "Uma semana calma: nenhum caso imediato.")
    monkeypatch.setattr(modelo, "assinatura", lambda: "ollama:gemma3:4b")
    r = centro.get("/v1/agentes/resumo?idioma=pt", headers=adm(centro)).json()
    assert r["texto"] == "Uma semana calma: nenhum caso imediato." and r["texto_escrito_por"] == "ollama:gemma3:4b"
