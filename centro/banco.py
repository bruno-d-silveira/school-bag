"""Banco do centro da entidade: SQLCipher, o arquivo inteiro cifrado (AES-256).

Sem a chave (CEF_CENTRO_CHAVE), o arquivo é ilegível: quem copiar o data/centro.db leva só bytes.
A chave nunca fica no código nem no banco; fica no .env do computador da entidade.

O que mora aqui, tudo declarado e datado:
- funcionários da entidade (administração e proteção de dados), com o papel e quem cadastrou;
- escolas conectadas, cada uma com a sua chave de acesso (só o hash fica guardado);
- alunos, com a data de nascimento (verificação de idade, ODPC §9.4);
- responsáveis, com o jeito como a autoridade deles foi conferida (ODPC §9.3);
- consentimentos por finalidade: quem deu, quando, quem registrou, e a revogação (ODPC §9.2);
- trilha: quem fez o quê, e quando. Só aceita inclusão.

Lei: Data Protection Act 2019 do Quênia, seção 33, e a nota do ODPC sobre dados de criança (2025).
"""
import hashlib
import json
import os
import secrets
import threading
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

import sqlcipher3

from app.seguranca import gerar_hash, senha_confere
from centro import remessa as rm

# profissional: saúde ou segurança pública; vê só os casos, e cada caso aberto vai para a trilha
PAPEIS = ("administracao", "protecao_de_dados", "profissional")
# documento_de_tutela: criança órfã ou sob cuidado (ordem do tribunal, Children's Officer ou o lar que a acolhe)
COMO_CONFERIDO = ("formulario_assinado", "documento_oficial", "assinatura_eletronica", "documento_de_tutela")
FINALIDADES = ("registro_escolar", "acompanhamento_de_caso", "contato_com_a_familia")
MAIORIDADE = 18  # Children Act 2022: criança é quem tem menos de 18 anos


class ChaveErrada(RuntimeError):
    """A chave não abre o banco (ou o arquivo não é um banco do centro)."""


class Recusado(ValueError):
    """Pedido que a regra não deixa fazer. A mensagem vai para quem pediu."""


class AssinaturaNaoConfere(Recusado):
    """Remessa alterada no caminho ou assinada com a chave de outra escola."""


def agora() -> str:
    """Hora local com o fuso: 2026-12-07T09:15:00+03:00 no Quênia."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def idade(nascimento: date, hoje: date | None = None) -> int:
    hoje = hoje or date.today()
    return hoje.year - nascimento.year - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))


def fim_do_ano_letivo(hoje: date | None = None) -> date:
    """Até quando vale o termo assinado na matrícula: o fim do ano letivo (CEF_FIM_DO_ANO_LETIVO, MM-DD).

    Padrão 12-31: no Quênia o ano letivo segue o ano do calendário. Depois dessa data, o termo é renovado.
    """
    hoje = hoje or date.today()
    mes, dia = (int(x) for x in os.getenv("CEF_FIM_DO_ANO_LETIVO", "12-31").split("-"))
    fim = date(hoje.year, mes, dia)
    return fim if hoje <= fim else date(hoje.year + 1, mes, dia)


def _vale(c, hoje: date | None = None) -> bool:
    hoje = hoje or date.today()
    return c["revogado_em"] is None and (c["valido_ate"] is None or hoje <= date.fromisoformat(c["valido_ate"]))


def _hash_da_chave_da_escola(chave: str) -> str:
    # A chave da escola é aleatória e longa (256 bits): SHA-256 basta, sem sal.
    return hashlib.sha256(chave.encode("utf-8")).hexdigest()


class Centro:
    def __init__(self, caminho: Path, chave: str):
        if not chave:
            raise ChaveErrada("CEF_CENTRO_CHAVE vazia: o centro não abre banco sem cifra.")
        self.caminho = Path(caminho)
        self._chave = chave.replace("'", "''")
        self._conexao = None
        self._trava = threading.RLock()

    @contextmanager
    def _con(self):
        """Uma conexão só, aberta uma vez: a chave do SQLCipher passa por 256 mil rodadas de PBKDF2 a cada
        abertura, e abrir a cada pedido deixaria a API lenta. A trava faz um pedido por vez no banco."""
        with self._trava:
            if self._conexao is None:
                self.caminho.parent.mkdir(parents=True, exist_ok=True)
                con = sqlcipher3.connect(str(self.caminho), check_same_thread=False)
                con.execute(f"pragma key = '{self._chave}'")
                con.execute("pragma foreign_keys = on")
                con.row_factory = sqlcipher3.Row
                self._conexao = con
            with self._conexao:
                yield self._conexao

    def fechar(self) -> None:
        with self._trava:
            if self._conexao is not None:
                self._conexao.close()
                self._conexao = None

    # ---------- preparo ----------

    def preparar(self) -> None:
        try:
            with self._con() as con:
                con.execute("select count(*) from sqlite_master").fetchone()
        except sqlcipher3.DatabaseError as erro:
            self.fechar()
            raise ChaveErrada("A chave não abre data/centro.db.") from erro
        with self._con() as con:
            con.executescript("""
                create table if not exists funcionarios (
                    id text primary key, nome text not null,
                    papel text not null check (papel in ('administracao', 'protecao_de_dados', 'profissional')),
                    sal text not null, senha_hash text not null, ativo integer not null default 1,
                    criado_em text not null, criado_por text not null);
                create table if not exists escolas (
                    id text primary key, nome text not null, local text not null,
                    chave_hash text not null unique, segredo_de_assinatura text,
                    ativa integer not null default 1,
                    registrada_em text not null, registrada_por text not null);
                create table if not exists alunos (
                    id integer primary key autoincrement,
                    escola_id text not null references escolas(id),
                    matricula text not null, nome text not null, nascimento text not null,
                    ativo integer not null default 1,
                    registrado_em text not null, registrado_por text not null,
                    unique (escola_id, matricula));
                create table if not exists responsaveis (
                    id integer primary key autoincrement,
                    aluno_id integer not null references alunos(id),
                    nome text not null, parentesco text not null, contato text not null default '',
                    como_conferido text not null
                        check (como_conferido in ('formulario_assinado', 'documento_oficial', 'assinatura_eletronica',
                                                  'documento_de_tutela')),
                    conferido_por text not null, conferido_em text not null);
                create table if not exists consentimentos (
                    id integer primary key autoincrement,
                    aluno_id integer not null references alunos(id),
                    responsavel_id integer references responsaveis(id),
                    finalidade text not null
                        check (finalidade in ('registro_escolar', 'acompanhamento_de_caso', 'contato_com_a_familia')),
                    dado_em text not null, registrado_por text not null, valido_ate text,
                    revogado_em text, revogado_por text);
                create table if not exists trilha (
                    id integer primary key autoincrement,
                    em text not null, quem text not null, acao text not null, alvo text not null);
                create table if not exists remessas (
                    id text primary key, escola_id text not null references escolas(id),
                    gerada_em text not null, recebida_em text not null,
                    via text not null check (via in ('internet', 'pen_drive')), recebida_por text not null,
                    impressao text not null, casos_recebidos integer not null, casos_novos integer not null,
                    numeros text not null);
                create table if not exists casos (
                    id integer primary key autoincrement, escola_id text not null references escolas(id),
                    registro_id integer not null, matricula text not null, nome text not null,
                    turma text not null, professor text not null, relato text not null, idioma text not null,
                    criado_em text not null, temas text not null, nivel text not null, urgente integer not null,
                    destinos text not null, primeira_remessa text not null, ultima_remessa text not null,
                    atualizado_em text not null,
                    unique (escola_id, registro_id));
                create trigger if not exists trilha_sem_update before update on trilha
                    begin select raise(abort, 'a trilha só aceita inclusão'); end;
                create trigger if not exists trilha_sem_delete before delete on trilha
                    begin select raise(abort, 'a trilha só aceita inclusão'); end;
            """)
            # banco da fase 1: escola sem o segredo de assinatura precisa de chave nova para mandar remessa
            colunas = {c[1] for c in con.execute("pragma table_info(escolas)")}
            if "segredo_de_assinatura" not in colunas:
                con.execute("alter table escolas add column segredo_de_assinatura text")
            if "valido_ate" not in {c[1] for c in con.execute("pragma table_info(consentimentos)")}:
                con.execute("alter table consentimentos add column valido_ate text")

    def versao_da_cifra(self) -> str:
        with self._con() as con:
            return con.execute("pragma cipher_version").fetchone()[0]

    # ---------- trilha ----------

    def anotar(self, quem: str, acao: str, alvo: str, con=None) -> None:
        if con is None:
            with self._con() as con:
                return self.anotar(quem, acao, alvo, con)
        con.execute("insert into trilha (em, quem, acao, alvo) values (?, ?, ?, ?)", (agora(), quem, acao, alvo))

    def trilha(self, limite: int = 200) -> list[dict]:
        with self._con() as con:
            linhas = con.execute("select * from trilha order by id desc limit ?", (limite,)).fetchall()
        return [dict(l) for l in linhas]

    # ---------- funcionários ----------

    def ha_funcionarios(self) -> bool:
        with self._con() as con:
            return con.execute("select count(*) from funcionarios").fetchone()[0] > 0

    def novo_funcionario(self, nome: str, papel: str, senha: str, por: str) -> dict:
        if papel not in PAPEIS:
            raise Recusado(f"Papel desconhecido: {papel}.")
        sal = secrets.token_hex(16)
        with self._con() as con:
            n = con.execute("select count(*) from funcionarios").fetchone()[0]
            novo_id = f"F{n + 1:03d}"
            con.execute("insert into funcionarios (id, nome, papel, sal, senha_hash, criado_em, criado_por) "
                        "values (?, ?, ?, ?, ?, ?, ?)",
                        (novo_id, nome, papel, sal, gerar_hash(senha, sal), agora(), por))
            self.anotar(por, "cadastrou_funcionario", f"{novo_id} ({papel})", con)
        return self.funcionario(novo_id)

    def funcionario(self, funcionario_id: str) -> dict | None:
        with self._con() as con:
            l = con.execute("select id, nome, papel, ativo, criado_em, criado_por from funcionarios where id = ?",
                            (funcionario_id,)).fetchone()
        return dict(l) | {"ativo": bool(l["ativo"])} if l else None

    def funcionarios(self) -> list[dict]:
        with self._con() as con:
            ids = [l[0] for l in con.execute("select id from funcionarios order by id")]
        return [self.funcionario(i) for i in ids]

    def autenticar(self, funcionario_id: str, senha: str) -> dict | None:
        with self._con() as con:
            l = con.execute("select * from funcionarios where id = ?", (funcionario_id,)).fetchone()
        if l is None or not l["ativo"] or not senha_confere(senha, l["sal"], l["senha_hash"]):
            return None
        return {"id": l["id"], "nome": l["nome"], "papel": l["papel"]}

    def mudar_funcionario(self, funcionario_id: str, ativo: bool, por: str) -> dict:
        if funcionario_id == por and not ativo:
            raise Recusado("Ninguém revoga o próprio acesso: peça a outra pessoa da administração.")
        if self.funcionario(funcionario_id) is None:
            raise LookupError("Funcionário não encontrado.")
        with self._con() as con:
            if not ativo:
                admins = con.execute("select count(*) from funcionarios where papel = 'administracao' and ativo = 1 "
                                     "and id != ?", (funcionario_id,)).fetchone()[0]
                papel = con.execute("select papel from funcionarios where id = ?", (funcionario_id,)).fetchone()[0]
                if papel == "administracao" and admins == 0:
                    raise Recusado("A entidade não pode ficar sem nenhuma administração ativa.")
            con.execute("update funcionarios set ativo = ? where id = ?", (int(ativo), funcionario_id))
            self.anotar(por, "reativou_funcionario" if ativo else "revogou_funcionario", funcionario_id, con)
        return self.funcionario(funcionario_id)

    # ---------- escolas ----------

    def nova_escola(self, nome: str, local: str, por: str) -> tuple[dict, str]:
        """Registra a escola e devolve a chave de acesso dela. A chave aparece UMA vez; só o hash fica."""
        chave = secrets.token_urlsafe(32)
        with self._con() as con:
            n = con.execute("select count(*) from escolas").fetchone()[0]
            novo_id = f"S{n + 1:03d}"
            con.execute("insert into escolas (id, nome, local, chave_hash, segredo_de_assinatura, registrada_em, "
                        "registrada_por) values (?, ?, ?, ?, ?, ?, ?)",
                        (novo_id, nome, local, _hash_da_chave_da_escola(chave), rm.segredo_de_assinatura(chave),
                         agora(), por))
            self.anotar(por, "registrou_escola", novo_id, con)
        return self.escola(novo_id), chave

    def trocar_chave_da_escola(self, escola_id: str, por: str) -> tuple[dict, str]:
        """Chave nova para a mesma escola (a antiga se perdeu ou vazou). A antiga para de valer na hora,
        inclusive para arquivo de pen drive assinado com ela. A nova aparece UMA vez; só o hash fica."""
        if self.escola(escola_id) is None:
            raise LookupError("Escola não encontrada.")
        chave = secrets.token_urlsafe(32)
        with self._con() as con:
            con.execute("update escolas set chave_hash = ?, segredo_de_assinatura = ? where id = ?",
                        (_hash_da_chave_da_escola(chave), rm.segredo_de_assinatura(chave), escola_id))
            self.anotar(por, "trocou_chave_da_escola", escola_id, con)
        return self.escola(escola_id), chave

    def escola(self, escola_id: str) -> dict | None:
        with self._con() as con:
            l = con.execute("select id, nome, local, ativa, registrada_em, registrada_por from escolas where id = ?",
                            (escola_id,)).fetchone()
            if l is None:
                return None
            alunos = con.execute("select count(*) from alunos where escola_id = ? and ativo = 1",
                                 (escola_id,)).fetchone()[0]
        return dict(l) | {"ativa": bool(l["ativa"]), "alunos_ativos": alunos}

    def escolas(self) -> list[dict]:
        with self._con() as con:
            ids = [l[0] for l in con.execute("select id from escolas order by id")]
        return [self.escola(i) for i in ids]

    def escola_da_chave(self, chave: str) -> dict | None:
        """A escola que se apresenta com esta chave, se estiver ativa (para a fase 2: escola → centro)."""
        with self._con() as con:
            l = con.execute("select id from escolas where chave_hash = ? and ativa = 1",
                            (_hash_da_chave_da_escola(chave),)).fetchone()
        return self.escola(l[0]) if l else None

    def mudar_escola(self, escola_id: str, ativa: bool, por: str) -> dict:
        if self.escola(escola_id) is None:
            raise LookupError("Escola não encontrada.")
        with self._con() as con:
            con.execute("update escolas set ativa = ? where id = ?", (int(ativa), escola_id))
            self.anotar(por, "reativou_escola" if ativa else "desligou_escola", escola_id, con)
        return self.escola(escola_id)

    # ---------- alunos, responsáveis e consentimento ----------

    def novo_aluno(self, escola_id: str, matricula: str, nome: str, nascimento: date,
                   responsavel: dict | None, finalidades: list[str], por: str) -> dict:
        """O cadastro é a porta: o aluno só entra com o termo de adesão assinado (DPA 2019, seção 33).

        O termo lista cada finalidade (ODPC §9.2) e vale até o fim do ano letivo; depois, renova.
        Menor de 18: quem assina é o responsável, com a autoridade conferida (pai, mãe ou tutela, no caso
        de criança órfã). Maior: o próprio aluno.
        """
        finalidades = list(dict.fromkeys(finalidades))
        if "registro_escolar" not in finalidades:
            raise Recusado("O termo de adesão precisa cobrir o registro escolar.")
        if any(f not in FINALIDADES for f in finalidades):
            raise Recusado("Finalidade desconhecida no termo.")
        escola = self.escola(escola_id)
        if escola is None or not escola["ativa"]:
            raise Recusado("Escola não encontrada ou desligada.")
        if nascimento >= date.today():
            raise Recusado("Data de nascimento no futuro.")
        menor = idade(nascimento) < MAIORIDADE
        if menor and responsavel is None:
            raise Recusado("Aluno menor de 18 anos: o registro precisa do responsável e do consentimento dele.")
        with self._con() as con:
            if con.execute("select 1 from alunos where escola_id = ? and matricula = ?",
                           (escola_id, matricula)).fetchone():
                raise Recusado("Essa matrícula já está registrada nessa escola.")
            em = agora()
            aluno_id = con.execute(
                "insert into alunos (escola_id, matricula, nome, nascimento, registrado_em, registrado_por) "
                "values (?, ?, ?, ?, ?, ?)", (escola_id, matricula, nome, nascimento.isoformat(), em, por)).lastrowid
            responsavel_id = None
            if responsavel is not None:
                responsavel_id = self._inserir_responsavel(con, aluno_id, responsavel, por)
            ate = fim_do_ano_letivo().isoformat()
            for f in finalidades:
                con.execute("insert into consentimentos (aluno_id, responsavel_id, finalidade, dado_em, registrado_por, "
                            "valido_ate) values (?, ?, ?, ?, ?, ?)", (aluno_id, responsavel_id, f, em, por, ate))
            self.anotar(por, "registrou_aluno", f"aluno {aluno_id} ({escola_id}), termo até {ate}: "
                                                f"{', '.join(finalidades)}", con)
        return self.aluno(aluno_id)

    def _inserir_responsavel(self, con, aluno_id: int, r: dict, por: str) -> int:
        if r["como_conferido"] not in COMO_CONFERIDO:
            raise Recusado("Diga como a autoridade do responsável foi conferida.")
        return con.execute(
            "insert into responsaveis (aluno_id, nome, parentesco, contato, como_conferido, conferido_por, conferido_em) "
            "values (?, ?, ?, ?, ?, ?, ?)",
            (aluno_id, r["nome"], r["parentesco"], r.get("contato") or "", r["como_conferido"], por, agora())).lastrowid

    def novo_responsavel(self, aluno_id: int, responsavel: dict, por: str) -> dict:
        if self.aluno(aluno_id) is None:
            raise LookupError("Aluno não encontrado.")
        with self._con() as con:
            rid = self._inserir_responsavel(con, aluno_id, responsavel, por)
            self.anotar(por, "registrou_responsavel", f"responsável {rid} do aluno {aluno_id}", con)
        return self.aluno(aluno_id)

    def aluno(self, aluno_id: int) -> dict | None:
        with self._con() as con:
            a = con.execute("select * from alunos where id = ?", (aluno_id,)).fetchone()
            if a is None:
                return None
            responsaveis = con.execute("select id, nome, parentesco, contato, como_conferido, conferido_por, "
                                       "conferido_em from responsaveis where aluno_id = ? order by id",
                                       (aluno_id,)).fetchall()
            consentimentos = con.execute("select * from consentimentos where aluno_id = ? order by id",
                                         (aluno_id,)).fetchall()
        nascimento = date.fromisoformat(a["nascimento"])
        termo = [dict(c) | {"valido": _vale(c)} for c in consentimentos]
        em_dia = bool(a["ativo"]) and any(c["finalidade"] == "registro_escolar" and c["valido"] for c in termo)
        return dict(a) | {
            "ativo": bool(a["ativo"]), "idade": idade(nascimento), "menor": idade(nascimento) < MAIORIDADE,
            "registro_em_dia": em_dia, "responsaveis": [dict(r) for r in responsaveis], "consentimentos": termo,
        }

    def alunos(self, escola_id: str | None = None) -> list[dict]:
        with self._con() as con:
            if escola_id:
                linhas = con.execute("select id, escola_id, matricula, nome, ativo from alunos where escola_id = ? "
                                     "order by escola_id, matricula", (escola_id,)).fetchall()
            else:
                linhas = con.execute("select id, escola_id, matricula, nome, ativo from alunos "
                                     "order by escola_id, matricula").fetchall()
        return [dict(l) | {"ativo": bool(l["ativo"])} for l in linhas]

    def renovar(self, aluno_id: int, finalidades: list[str], responsavel_id: int | None, por: str) -> dict:
        """Termo do ano letivo novo: as finalidades assinadas de novo, valendo até o próximo fim de ano."""
        finalidades = list(dict.fromkeys(finalidades))
        if "registro_escolar" not in finalidades:
            raise Recusado("O termo de adesão precisa cobrir o registro escolar.")
        aluno = self.aluno(aluno_id)
        if aluno is None:
            raise LookupError("Aluno não encontrado.")
        pendentes = [f for f in finalidades
                     if not any(c["finalidade"] == f and c["valido"] for c in aluno["consentimentos"])]
        if not pendentes:
            raise Recusado("O termo dessas finalidades ainda está válido.")
        for f in pendentes:
            self.consentir(aluno_id, f, responsavel_id, por)
        return self.aluno(aluno_id)

    def consentir(self, aluno_id: int, finalidade: str, responsavel_id: int | None, por: str) -> dict:
        aluno = self.aluno(aluno_id)
        if aluno is None:
            raise LookupError("Aluno não encontrado.")
        if finalidade not in FINALIDADES:
            raise Recusado(f"Finalidade desconhecida: {finalidade}.")
        if not aluno["ativo"]:
            raise Recusado("Aluno sem registro ativo: o consentimento do registro escolar foi revogado.")
        if aluno["menor"]:
            if responsavel_id not in {r["id"] for r in aluno["responsaveis"]}:
                raise Recusado("Aluno menor de 18 anos: o consentimento é de um responsável registrado dele.")
        elif responsavel_id is not None:
            raise Recusado("Aluno maior de 18 anos: o consentimento é dele mesmo (responsavel_id vazio).")
        if any(c["finalidade"] == finalidade and c["valido"] for c in aluno["consentimentos"]):
            raise Recusado("Já existe consentimento válido para essa finalidade.")
        with self._con() as con:
            cid = con.execute("insert into consentimentos (aluno_id, responsavel_id, finalidade, dado_em, registrado_por, "
                              "valido_ate) values (?, ?, ?, ?, ?, ?)",
                              (aluno_id, responsavel_id, finalidade, agora(), por, fim_do_ano_letivo().isoformat())
                              ).lastrowid
            self.anotar(por, "registrou_consentimento", f"{finalidade} do aluno {aluno_id} (consentimento {cid})", con)
        return self.aluno(aluno_id)

    def revogar(self, consentimento_id: int, por: str) -> dict:
        """Revoga o consentimento. Sem o do registro escolar, o aluno sai da lista ativa."""
        with self._con() as con:
            c = con.execute("select * from consentimentos where id = ?", (consentimento_id,)).fetchone()
            if c is None:
                raise LookupError("Consentimento não encontrado.")
            if c["revogado_em"] is not None:
                raise Recusado("Esse consentimento já foi revogado.")
            con.execute("update consentimentos set revogado_em = ?, revogado_por = ? where id = ?",
                        (agora(), por, consentimento_id))
            if c["finalidade"] == "registro_escolar":
                con.execute("update alunos set ativo = 0 where id = ?", (c["aluno_id"],))
            self.anotar(por, "revogou_consentimento", f"{c['finalidade']} do aluno {c['aluno_id']}", con)
        return self.aluno(c["aluno_id"])

    # ---------- remessas da escola ----------

    def receber_remessa(self, remessa: dict, via: str, por: str, escola_que_mandou: str | None = None) -> dict:
        """Confere a assinatura e guarda os casos. A mesma remessa duas vezes entra uma vez só.

        escola_que_mandou: pela internet, a escola dona da chave do cabeçalho; tem de ser a mesma da remessa.
        """
        escola_id = remessa["escola_id"]
        if escola_que_mandou is not None and escola_que_mandou != escola_id:
            raise Recusado("A remessa é de outra escola.")
        with self._con() as con:
            e = con.execute("select ativa, segredo_de_assinatura from escolas where id = ?", (escola_id,)).fetchone()
        if e is None or not e["ativa"]:
            raise Recusado("Escola não encontrada ou desligada.")
        if not e["segredo_de_assinatura"] or not rm.confere(remessa, e["segredo_de_assinatura"]):
            # a recusa fica na trilha (fora da transação, para não sumir junto com o erro)
            self.anotar(por, "recusou_remessa", f"{remessa['id']} de {escola_id}: assinatura não confere")
            raise AssinaturaNaoConfere("A assinatura não confere: remessa alterada ou de outra escola.")
        with self._con() as con:
            ja = con.execute("select * from remessas where id = ?", (remessa["id"],)).fetchone()
            if ja is not None:
                return dict(ja) | {"ja_recebida": True}
            em, novos = agora(), 0
            for c in remessa["casos"]:
                existe = con.execute("select 1 from casos where escola_id = ? and registro_id = ?",
                                     (escola_id, c["registro_id"])).fetchone()
                novos += existe is None
                con.execute(
                    "insert into casos (escola_id, registro_id, matricula, nome, turma, professor, relato, idioma, "
                    "criado_em, temas, nivel, urgente, destinos, primeira_remessa, ultima_remessa, atualizado_em) "
                    "values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
                    "on conflict (escola_id, registro_id) do update set temas = excluded.temas, "
                    "nivel = excluded.nivel, urgente = excluded.urgente, destinos = excluded.destinos, "
                    "ultima_remessa = excluded.ultima_remessa, atualizado_em = excluded.atualizado_em",
                    (escola_id, c["registro_id"], c["matricula"], c["nome"], c["turma"], c["professor"], c["relato"],
                     c["idioma"], c["criado_em"], json.dumps(c["temas"], ensure_ascii=False), c["nivel"],
                     int(c["urgente"]), json.dumps(c["destinos"]), remessa["id"], remessa["id"], em))
            con.execute("insert into remessas (id, escola_id, gerada_em, recebida_em, via, recebida_por, impressao, "
                        "casos_recebidos, casos_novos, numeros) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (remessa["id"], escola_id, remessa["gerada_em"], em, via, por, rm.impressao(remessa),
                         len(remessa["casos"]), novos, json.dumps(remessa["numeros"])))
            self.anotar(por, "recebeu_remessa", f"{remessa['id']} de {escola_id} via {via}: "
                                                f"{len(remessa['casos'])} casos, {novos} novos", con)
            return dict(con.execute("select * from remessas where id = ?", (remessa["id"],)).fetchone()) \
                | {"ja_recebida": False}

    def remessas(self, escola_id: str | None = None) -> list[dict]:
        sql, args = "select * from remessas", ()
        if escola_id:
            sql, args = sql + " where escola_id = ?", (escola_id,)
        with self._con() as con:
            return [dict(r) | {"ja_recebida": True} for r in con.execute(sql + " order by recebida_em desc", args)]

    def numeros(self, escola_id: str) -> dict:
        """Os números do mês da última remessa da escola: chave, mês e quantidade. Sem aluno."""
        with self._con() as con:
            r = con.execute("select id, gerada_em, numeros from remessas where escola_id = ? "
                            "order by gerada_em desc limit 1", (escola_id,)).fetchone()
        if r is None:
            return {"escola_id": escola_id, "remessa": None, "gerada_em": None, "numeros": []}
        return {"escola_id": escola_id, "remessa": r["id"], "gerada_em": r["gerada_em"],
                "numeros": json.loads(r["numeros"])}

    def _caso(self, con, r) -> dict:
        a = con.execute("select id from alunos where escola_id = ? and matricula = ? and ativo = 1",
                        (r["escola_id"], r["matricula"])).fetchone()
        validas = set()
        if a is not None:
            validas = {c["finalidade"] for c in con.execute("select * from consentimentos where aluno_id = ?",
                                                            (a[0],)) if _vale(c)}
        return dict(r) | {"temas": json.loads(r["temas"]), "destinos": json.loads(r["destinos"]),
                          "urgente": bool(r["urgente"]), "aluno_id": a[0] if a else None,
                          "aluno_registrado": a is not None,
                          "consentimento_de_acompanhamento": "acompanhamento_de_caso" in validas}

    def casos(self, escola_id: str | None = None) -> list[dict]:
        ordem = "order by case nivel when 'imediata' then 0 when 'saude' then 1 else 2 end, criado_em"
        with self._con() as con:
            if escola_id:
                linhas = con.execute(f"select * from casos where escola_id = ? {ordem}", (escola_id,)).fetchall()
            else:
                linhas = con.execute(f"select * from casos {ordem}").fetchall()
            return [self._caso(con, r) for r in linhas]

    def caso(self, caso_id: int) -> dict | None:
        with self._con() as con:
            r = con.execute("select * from casos where id = ?", (caso_id,)).fetchone()
            return self._caso(con, r) if r else None

    # ---------- livro de registro e pendências ----------

    def livro(self, escola_id: str | None = None) -> list[dict]:
        """O livro de registro: cada aluno com o responsável, o termo e se está em dia.

        Para a entidade imprimir e guardar à mão, ou salvar em HD e pen drive, sem nuvem.
        """
        with self._con() as con:
            sql = "select id from alunos" + (" where escola_id = ?" if escola_id else "") + " order by escola_id, matricula"
            ids = [r[0] for r in con.execute(sql, (escola_id,) if escola_id else ())]
        linhas = []
        for i in ids:
            a = self.aluno(i)
            validas = [c for c in a["consentimentos"] if c["valido"]]
            linhas.append({
                "escola_id": a["escola_id"], "matricula": a["matricula"], "nome": a["nome"],
                "nascimento": a["nascimento"], "idade": a["idade"],
                "responsaveis": "; ".join(f"{r['nome']} ({r['parentesco']}, {r['como_conferido']})"
                                          for r in a["responsaveis"]) or "o próprio aluno",
                "finalidades": ", ".join(sorted(c["finalidade"] for c in validas)),
                "termo_valido_ate": max((c["valido_ate"] or "" for c in validas), default=""),
                "registro_em_dia": a["registro_em_dia"], "registrado_em": a["registrado_em"]})
        return linhas

    def pendencias_de_registro(self) -> list[dict]:
        """Casos de crianças que a entidade ainda precisa regularizar: fora do registro, ou com o termo vencido.

        A entidade costuma ter a ficha de cadastro dela: é dali que sai o registro.
        """
        saida = []
        for c in self.casos():
            if not c["aluno_registrado"]:
                motivo = "fora do registro declarado"
            elif not self.aluno(c["aluno_id"])["registro_em_dia"]:
                motivo = "termo de adesão vencido"
            elif not c["consentimento_de_acompanhamento"]:
                motivo = "termo sem acompanhamento de caso"
            else:
                continue
            saida.append({"caso_id": c["id"], "escola_id": c["escola_id"], "matricula": c["matricula"],
                          "nivel": c["nivel"], "motivo": motivo})
        return saida
