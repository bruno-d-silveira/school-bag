"""Registro da escola em SQLite: alunos e professores (fictícios) e o log de acompanhamentos."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from app.chaves import CHAVES, IDIOMAS_DO_MOTOR, extrair
from app.seguranca import senha_confere

ALUNOS_SEMENTE = Path(__file__).resolve().parents[1] / "data" / "alunos_ficticios.json"
PROFESSORES_SEMENTE = Path(__file__).resolve().parents[1] / "data" / "professores_ficticios.json"
COORDENACAO_SEMENTE = Path(__file__).resolve().parents[1] / "data" / "coordenacao_ficticia.json"
BOLETINS_SEMENTE = Path(__file__).resolve().parents[1] / "data" / "boletins_ficticios.json"


class Escola:
    def __init__(self, caminho_db: Path):
        self.caminho_db = caminho_db

    @contextmanager
    def _con(self):
        """Abre, confirma e FECHA a conexão a cada operação."""
        con = sqlite3.connect(self.caminho_db)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        finally:
            con.close()

    def preparar(self) -> None:
        with self._con() as con:
            con.execute("""create table if not exists alunos (
                id text primary key, nome text, turma text, email_responsavel text,
                matricula text, frequencia text, dados text)""")
            con.execute("""create table if not exists registros (
                id integer primary key autoincrement, aluno_id text, professor text,
                acompanhamento text, predicao text, status text,
                criado_em text, aprovado_em text, aprovado_por text)""")
            # Idioma do relato, marcado pelo professor. Coluna à parte, para entrar também num banco que já existia.
            if "idioma" not in [c["name"] for c in con.execute("pragma table_info(registros)")]:
                con.execute("alter table registros add column idioma text not null default 'pt'")
            if con.execute("select count(*) from alunos").fetchone()[0] == 0:
                for a in json.loads(ALUNOS_SEMENTE.read_text(encoding="utf-8")):
                    con.execute("insert into alunos values (?,?,?,?,?,?,?)",
                                (a["id"], a["nome"], a["turma"], a["email_responsavel"],
                                 json.dumps(a["matricula"], ensure_ascii=False),
                                 json.dumps(a["frequencia"]), json.dumps(a["dados"])))
            # Trilha de auditoria (LGPD, art. 37): quem fez o quê com os dados de qual aluno, e quando.
            con.execute("""create table if not exists acessos (
                id integer primary key autoincrement, aluno_id text, registro_id integer,
                acao text, quem text, em text)""")
            # Só inclusão: nem a API nem quem abrir o banco consegue alterar ou apagar uma linha da trilha.
            for operacao in ("update", "delete"):
                con.execute(f"""create trigger if not exists acessos_sem_{operacao} before {operacao} on acessos
                    begin select raise(abort, 'A trilha de auditoria só aceita inclusão.'); end""")
            con.execute("""create table if not exists professores (
                id text primary key, nome text, sal text, senha_hash text)""")
            if con.execute("select count(*) from professores").fetchone()[0] == 0:
                for p in json.loads(PROFESSORES_SEMENTE.read_text(encoding="utf-8")):
                    con.execute("insert into professores values (?,?,?,?)",
                                (p["id"], p["nome"], p["sal"], p["senha_hash"]))
            # Turmas de cada professor: tabela à parte, para entrar também num banco que já existia.
            con.execute("""create table if not exists professor_turmas (
                professor_id text, turma text, primary key (professor_id, turma))""")
            if con.execute("select count(*) from professor_turmas").fetchone()[0] == 0:
                for p in json.loads(PROFESSORES_SEMENTE.read_text(encoding="utf-8")):
                    for turma in p.get("turmas", []):
                        con.execute("insert into professor_turmas values (?,?)", (p["id"], turma))
            # Banco de chaves: o tema de cada situação relatada, separado do texto do relato.
            con.execute("""create table if not exists chaves (
                id integer primary key autoincrement, registro_id integer, aluno_id text, chave text,
                gravidade text, trecho text, situacao text, em text, atualizado_por text, atualizado_em text)""")
            # Releitura: a cada subida, os relatos passam de novo pelo motor, no idioma marcado pelo professor,
            # e entra só a chave que aquele relato ainda não tem (chave nova no motor vale para relato antigo).
            # Chave já gravada não muda, aberta, solucionada ou descartada: o descarte da coordenação fica.
            ja_tem = {(r[0], r[1]) for r in con.execute("select registro_id, chave from chaves")}
            for r in con.execute("select id, aluno_id, acompanhamento, criado_em, idioma from registros").fetchall():
                for c in extrair(r["acompanhamento"], r["idioma"]):
                    if (r["id"], c["chave"]) not in ja_tem:
                        con.execute("insert into chaves (registro_id, aluno_id, chave, gravidade, trecho, situacao, em) "
                                    "values (?,?,?,?,?,?,?)",
                                    (r["id"], r["aluno_id"], c["chave"], c["gravidade"], c["trecho"], "aberta",
                                     r["criado_em"]))
            # Vale a gravidade atual de cada chave (app/chaves.py), também para relato antigo: se a fome
            # passou de atenção para saúde, o relato de ontem sobe junto na pauta.
            for chave, (_, gravidade, _) in CHAVES.items():
                con.execute("update chaves set gravidade = ? where chave = ? and gravidade != ?",
                            (gravidade, chave, gravidade))
            con.execute("create table if not exists boletins (aluno_id text primary key, boletim text)")
            if con.execute("select count(*) from boletins").fetchone()[0] == 0:
                for b in json.loads(BOLETINS_SEMENTE.read_text(encoding="utf-8")):
                    con.execute("insert into boletins values (?,?)", (b["aluno_id"], json.dumps(b, ensure_ascii=False)))
            # Banco de ocorrências: o que a coordenação encaminhou, e para quem.
            con.execute("""create table if not exists encaminhamentos (
                id integer primary key autoincrement, registro_id integer, aluno_id text, destino text,
                por text, em text)""")
            # Corneteiro: quem disse "está comigo" em cada caso grave. Um dono só: o primeiro.
            con.execute("""create table if not exists assumidos (
                registro_id integer primary key, quem text, em text)""")
            con.execute("""create table if not exists coordenacao (
                id text primary key, nome text, sal text, senha_hash text)""")
            if con.execute("select count(*) from coordenacao").fetchone()[0] == 0:
                for p in json.loads(COORDENACAO_SEMENTE.read_text(encoding="utf-8")):
                    con.execute("insert into coordenacao values (?,?,?,?)",
                                (p["id"], p["nome"], p["sal"], p["senha_hash"]))

    def professores(self) -> list[dict]:
        """Só id e nome: o hash da senha nunca sai do banco."""
        with self._con() as con:
            return [dict(r) for r in con.execute("select id, nome from professores order by nome")]

    def autenticar(self, professor_id: str, senha: str) -> dict | None:
        """Devolve o professor se a senha confere; senão, None."""
        return self._autenticar("professores", professor_id, senha)

    def coordenacao(self) -> list[dict]:
        """Só id e nome, como nos professores."""
        with self._con() as con:
            return [dict(r) for r in con.execute("select id, nome from coordenacao order by nome")]

    def autenticar_coordenacao(self, coordenador_id: str, senha: str) -> dict | None:
        return self._autenticar("coordenacao", coordenador_id, senha)

    def _autenticar(self, tabela: str, pessoa_id: str, senha: str) -> dict | None:
        with self._con() as con:
            r = con.execute(f"select * from {tabela} where id = ?", (pessoa_id,)).fetchone()
        if r is None or not senha_confere(senha, r["sal"], r["senha_hash"]):
            return None
        return {"id": r["id"], "nome": r["nome"]}

    # ---------- Banco de ocorrências ----------

    def encaminhar(self, registro_id: int, aluno_id: str, destino: str, quem: str) -> None:
        agora = datetime.now().isoformat(timespec="seconds")
        with self._con() as con:
            ja = con.execute("select 1 from encaminhamentos where registro_id = ? and destino = ?",
                             (registro_id, destino)).fetchone()
            if not ja:
                con.execute("insert into encaminhamentos (registro_id, aluno_id, destino, por, em) values (?,?,?,?,?)",
                            (registro_id, aluno_id, destino, quem, agora))

    def banco_de_ocorrencias(self) -> list[dict]:
        """O que a entidade vê: todo relato com chave imediata aberta (entra sozinho, sem esperar ninguém)
        e todo relato que a coordenação encaminhou. Com nome e matrícula: o profissional precisa saber quem é."""
        with self._con() as con:
            imediatos = {r[0] for r in con.execute(
                "select distinct registro_id from chaves where gravidade = 'imediata' and situacao = 'aberta'")}
            destinos: dict[int, list[str]] = {}
            for r in con.execute("select registro_id, destino from encaminhamentos order by id"):
                destinos.setdefault(r["registro_id"], []).append(r["destino"])
            ids = imediatos | set(destinos)
            if not ids:
                return []
            marcas = ",".join("?" for _ in ids)
            regs = con.execute(f"select r.*, a.nome, a.turma from registros r join alunos a on a.id = r.aluno_id "
                               f"where r.id in ({marcas})", tuple(ids)).fetchall()
            chaves: dict[int, list] = {}
            for c in con.execute(f"select registro_id, chave, gravidade from chaves where situacao = 'aberta' "
                                 f"and registro_id in ({marcas})", tuple(ids)):
                chaves.setdefault(c["registro_id"], []).append(c)
        saida = []
        for r in regs:
            achadas = chaves.get(r["id"], [])
            gravidades = {c["gravidade"] for c in achadas}
            nivel = next((g for g in ("imediata", "saude", "atencao") if g in gravidades), "atencao")
            saida.append({"registro_id": r["id"], "matricula": r["aluno_id"], "nome": r["nome"], "turma": r["turma"],
                          "professor": r["professor"], "relato": r["acompanhamento"], "idioma": r["idioma"],
                          "criado_em": r["criado_em"], "temas": [CHAVES[c["chave"]][0] for c in achadas],
                          "nivel": nivel, "urgente": r["id"] in imediatos, "destinos": destinos.get(r["id"], [])})
        ordem = {"imediata": 0, "saude": 1, "atencao": 2}
        saida.sort(key=lambda o: (ordem[o["nivel"]], o["criado_em"]), reverse=False)
        return saida

    def imediatos_em_aberto(self) -> list[dict]:
        """Casos graves ainda não encaminhados nem revistos, com quem abriu e quem assumiu (app/corneteiro.py).

        O envio ao centro só conta com recibo (remessa_internet) e se alguém já tinha olhado o caso: a remessa
        leva todos de uma vez, também o que ninguém abriu. O arquivo do pen drive não conta: não há recibo.
        """
        olhado = "('ficha_aberta', 'caso_assumido')"
        with self._con() as con:
            return [dict(r) for r in con.execute(f"""
                select r.id, r.criado_em, s.quem as assumido_por, a.quem as aberto_por, a.em as aberto_em
                from registros r
                left join assumidos s on s.registro_id = r.id
                left join acessos a on a.id = (select max(id) from acessos
                                               where registro_id = r.id and acao = 'ficha_aberta')
                where r.status = 'aguardando_coordenacao'
                and r.id in (select registro_id from chaves where gravidade = 'imediata' and situacao = 'aberta')
                and r.id not in (select registro_id from encaminhamentos)
                and not exists (select 1 from acessos e join acessos o on o.registro_id = e.registro_id and o.id < e.id
                                where e.registro_id = r.id and e.acao = 'remessa_internet' and o.acao in {olhado})""")]

    def tem_chave_imediata(self, registro_id: int) -> bool:
        with self._con() as con:
            return con.execute("select 1 from chaves where registro_id = ? and gravidade = 'imediata' "
                               "and situacao = 'aberta'", (registro_id,)).fetchone() is not None

    def assumir(self, registro_id: int, quem: str) -> tuple[dict, bool]:
        """Grava quem assumiu. Se já tinha dono, devolve o dono e False."""
        agora = datetime.now().isoformat(timespec="seconds")
        with self._con() as con:
            novo = con.execute("insert or ignore into assumidos values (?,?,?)", (registro_id, quem, agora)).rowcount == 1
            return dict(con.execute("select * from assumidos where registro_id = ?", (registro_id,)).fetchone()), novo

    def turmas_do_professor(self, professor_id: str) -> list[str]:
        with self._con() as con:
            return [r["turma"] for r in con.execute(
                "select turma from professor_turmas where professor_id = ? order by turma", (professor_id,))]

    def alunos(self, turmas: list[str] | None = None) -> list[dict]:
        """Todos os alunos, ou só os das turmas indicadas."""
        with self._con() as con:
            linhas = [self._aluno(r) for r in con.execute("select * from alunos order by id")]
        return linhas if turmas is None else [a for a in linhas if a["turma"] in turmas]

    def aluno(self, aluno_id: str) -> dict | None:
        with self._con() as con:
            r = con.execute("select * from alunos where id = ?", (aluno_id,)).fetchone()
        return self._aluno(r) if r else None

    def boletim(self, aluno_id: str) -> dict | None:
        with self._con() as con:
            r = con.execute("select boletim from boletins where aluno_id = ?", (aluno_id,)).fetchone()
        return json.loads(r["boletim"]) if r else None

    def novo_registro(self, aluno_id: str, professor: str, acompanhamento: str, predicao: dict,
                      idioma: str = "pt") -> dict:
        agora = datetime.now().isoformat(timespec="seconds")
        with self._con() as con:
            cur = con.execute(
                "insert into registros (aluno_id, professor, acompanhamento, predicao, status, criado_em, idioma) "
                "values (?,?,?,?,?,?,?)",
                (aluno_id, professor, acompanhamento, json.dumps(predicao, ensure_ascii=False),
                 "aguardando_coordenacao", agora, idioma))
            novo_id = cur.lastrowid
            self._gravar_chaves(con, novo_id, aluno_id, acompanhamento, agora, idioma)
        return self.registro(novo_id)

    @staticmethod
    def _gravar_chaves(con, registro_id: int, aluno_id: str, relato: str, em: str, idioma: str = "pt") -> None:
        for c in extrair(relato, idioma):
            con.execute("insert into chaves (registro_id, aluno_id, chave, gravidade, trecho, situacao, em) "
                        "values (?,?,?,?,?,?,?)",
                        (registro_id, aluno_id, c["chave"], c["gravidade"], c["trecho"], "aberta", em))

    def chaves_do_aluno(self, aluno_id: str) -> list[dict]:
        with self._con() as con:
            return [self._chave(r) for r in con.execute(
                "select c.*, r.professor from chaves c join registros r on r.id = c.registro_id "
                "where c.aluno_id = ? order by c.em, c.id", (aluno_id,))]

    def chave(self, chave_id: int) -> dict | None:
        with self._con() as con:
            r = con.execute("select c.*, r.professor from chaves c join registros r on r.id = c.registro_id "
                            "where c.id = ?", (chave_id,)).fetchone()
        return self._chave(r) if r else None

    def mudar_situacao(self, chave_id: int, situacao: str, quem: str) -> dict:
        agora = datetime.now().isoformat(timespec="seconds")
        with self._con() as con:
            con.execute("update chaves set situacao = ?, atualizado_por = ?, atualizado_em = ? where id = ?",
                        (situacao, quem, agora, chave_id))
        return self.chave(chave_id)

    def chaves_por_registro(self) -> dict[int, list[dict]]:
        """As chaves de cada relato, menos as que a coordenação descartou."""
        saida: dict[int, list[dict]] = {}
        with self._con() as con:
            for r in con.execute("select id, registro_id, chave, gravidade, trecho from chaves "
                                 "where situacao != 'descartada' order by id"):
                saida.setdefault(r["registro_id"], []).append(dict(r))
        return saida

    def contagem_de_chaves(self, ano: int) -> list[dict]:
        """Quantas vezes cada chave apareceu em cada mês do ano. Sem aluno, sem relato: só o número."""
        with self._con() as con:
            return [dict(r) for r in con.execute(
                "select chave, cast(substr(em, 6, 2) as integer) as mes, count(*) as n from chaves "
                "where situacao != 'descartada' and substr(em, 1, 4) = ? group by chave, mes", (str(ano),))]

    def registros(self, status: str | None = None) -> list[dict]:
        sql, args = "select * from registros", ()
        if status:
            sql, args = sql + " where status = ?", (status,)
        with self._con() as con:
            return [self._registro(r) for r in con.execute(sql + " order by id desc", args)]

    def registro(self, registro_id: int) -> dict | None:
        with self._con() as con:
            r = con.execute("select * from registros where id = ?", (registro_id,)).fetchone()
        return self._registro(r) if r else None

    def aprovar(self, registro_id: int, coordenador: str) -> dict:
        agora = datetime.now().isoformat(timespec="seconds")
        with self._con() as con:
            con.execute("update registros set status = 'aprovado', aprovado_em = ?, aprovado_por = ? "
                        "where id = ?", (agora, coordenador, registro_id))
        return self.registro(registro_id)

    def registrar_acesso(self, aluno_id: str, registro_id: int | None, acao: str, quem: str) -> None:
        agora = datetime.now().isoformat(timespec="seconds")
        with self._con() as con:
            con.execute("insert into acessos (aluno_id, registro_id, acao, quem, em) values (?,?,?,?,?)",
                        (aluno_id, registro_id, acao, quem, agora))

    def acessos(self, aluno_id: str) -> list[dict]:
        with self._con() as con:
            return [dict(r) for r in con.execute(
                "select registro_id, acao, quem, em from acessos where aluno_id = ? order by id", (aluno_id,))]

    @staticmethod
    def _aluno(r) -> dict:
        return {**dict(r), "matricula": json.loads(r["matricula"]),
                "frequencia": json.loads(r["frequencia"]), "dados": json.loads(r["dados"])}

    @staticmethod
    def _chave(r) -> dict:
        return {**dict(r), "nome": CHAVES[r["chave"]][0]}

    @staticmethod
    def _registro(r) -> dict:
        # Relato num idioma que o motor não lê: nenhuma chave, e a etiqueta de leitura humana.
        return {**dict(r), "predicao": json.loads(r["predicao"]),
                "leitura_humana": r["idioma"] not in IDIOMAS_DO_MOTOR}
