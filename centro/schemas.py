"""Contratos da API do centro: o que entra e o que sai, validado pelo Pydantic."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Papel = Literal["administracao", "protecao_de_dados", "profissional"]
ComoConferido = Literal["formulario_assinado", "documento_oficial", "assinatura_eletronica", "documento_de_tutela"]
Finalidade = Literal["registro_escolar", "acompanhamento_de_caso", "contato_com_a_familia"]


class Login(BaseModel):
    funcionario_id: str = Field(pattern=r"^F\d{3}$", examples=["F001"])
    senha: str = Field(min_length=1, max_length=200)


class Passe(BaseModel):
    passe: str
    nome: str
    papel: Papel
    expira_em: datetime


class NovoFuncionario(BaseModel):
    nome: str = Field(min_length=3, max_length=120)
    papel: Papel
    senha: str = Field(min_length=10, max_length=200, description="Entregue à pessoa; só o hash fica guardado.")


class Funcionario(BaseModel):
    id: str
    nome: str
    papel: Papel
    ativo: bool
    criado_em: str
    criado_por: str


class MudarAtivo(BaseModel):
    ativo: bool


class NovaEscola(BaseModel):
    nome: str = Field(min_length=3, max_length=160)
    local: str = Field(min_length=2, max_length=160, examples=["Kayole, Nairobi"])


class Escola(BaseModel):
    id: str
    nome: str
    local: str
    ativa: bool
    alunos_ativos: int
    registrada_em: str
    registrada_por: str


class EscolaRegistrada(BaseModel):
    escola: Escola
    chave: str = Field(description="Chave de acesso da escola. Aparece só agora: guarde no .env da escola.")


class NovoResponsavel(BaseModel):
    nome: str = Field(min_length=3, max_length=120)
    parentesco: str = Field(min_length=2, max_length=60, examples=["mãe", "avó", "tutor legal"])
    contato: str = Field("", max_length=40, description="Opcional: só se for usado.")
    como_conferido: ComoConferido = Field(description="Como a autoridade do responsável foi conferida (ODPC §9.3).")


class NovoAluno(BaseModel):
    escola_id: str = Field(pattern=r"^S\d{3}$", examples=["S001"])
    matricula: str = Field(min_length=1, max_length=40)
    nome: str = Field(min_length=3, max_length=120)
    nascimento: date = Field(description="Verificação de idade (ODPC §9.4).")
    responsavel: NovoResponsavel | None = Field(None, description="Obrigatório para menor de 18 anos.")
    finalidades: list[Finalidade] = Field(min_length=1, description="O que o termo de adesão assinado cobre. "
                                          "Precisa incluir registro_escolar. Vale até o fim do ano letivo.")


class AlunoNaLista(BaseModel):
    id: int
    escola_id: str
    matricula: str
    nome: str
    ativo: bool


class Responsavel(BaseModel):
    id: int
    nome: str
    parentesco: str
    contato: str
    como_conferido: ComoConferido
    conferido_por: str
    conferido_em: str


class Consentimento(BaseModel):
    id: int
    responsavel_id: int | None = Field(description="Vazio: o próprio aluno, maior de 18 anos.")
    finalidade: Finalidade
    dado_em: str
    registrado_por: str
    valido_ate: str | None
    revogado_em: str | None
    revogado_por: str | None
    valido: bool


class Aluno(BaseModel):
    id: int
    escola_id: str
    matricula: str
    nome: str
    nascimento: date
    idade: int
    menor: bool
    ativo: bool
    registro_em_dia: bool = Field(description="Ativo e com o termo do registro escolar válido neste ano letivo.")
    registrado_em: str
    registrado_por: str
    responsaveis: list[Responsavel]
    consentimentos: list[Consentimento]


class NovoConsentimento(BaseModel):
    finalidade: Finalidade
    responsavel_id: int | None = Field(None, description="Responsável registrado do aluno; vazio se maior de 18.")


class LinhaDaTrilha(BaseModel):
    id: int
    em: str
    quem: str
    acao: str
    alvo: str


# ---------- remessa da escola (fase 2) ----------
# Só texto, número e booleano: o JSON que chega é o mesmo que a escola assinou, byte a byte.

class CasoDaEscola(BaseModel):
    model_config = ConfigDict(extra="forbid")
    registro_id: int
    matricula: str = Field(max_length=40)
    nome: str = Field(max_length=120)
    turma: str = Field(max_length=40)
    professor: str = Field(max_length=120)
    relato: str = Field(max_length=5000)
    idioma: str = Field(max_length=10)
    criado_em: str = Field(max_length=40)
    temas: list[str]
    nivel: Literal["imediata", "saude", "atencao"]
    urgente: bool
    destinos: list[str]


class NumeroDoMes(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ano: int
    mes: int = Field(ge=1, le=12)
    chave: str = Field(max_length=40)
    n: int = Field(ge=0)


class Remessa(BaseModel):
    model_config = ConfigDict(extra="forbid")
    versao: Literal[1]
    id: str = Field(pattern=r"^[0-9a-f]{32}$", description="Aleatório, gerado pela escola: a mesma remessa entra uma vez só.")
    escola_id: str = Field(pattern=r"^S\d{3}$")
    gerada_em: str = Field(max_length=40)
    casos: list[CasoDaEscola] = Field(max_length=5000)
    numeros: list[NumeroDoMes] = Field(max_length=5000)
    assinatura: str = Field(pattern=r"^[0-9a-f]{64}$")


class RemessaRecebida(BaseModel):
    id: str
    escola_id: str
    gerada_em: str
    recebida_em: str
    via: Literal["internet", "pen_drive"]
    recebida_por: str
    impressao: str = Field(description="SHA-256 da remessa: o mesmo carimbo fica na trilha da escola.")
    casos_recebidos: int
    casos_novos: int
    ja_recebida: bool


class Caso(BaseModel):
    id: int
    escola_id: str
    registro_id: int
    matricula: str
    nome: str
    turma: str
    professor: str
    relato: str
    idioma: str
    criado_em: str
    temas: list[str]
    nivel: Literal["imediata", "saude", "atencao"]
    urgente: bool
    destinos: list[str]
    primeira_remessa: str
    ultima_remessa: str
    atualizado_em: str
    aluno_id: int | None
    aluno_registrado: bool = Field(description="O aluno está no registro declarado do centro, ativo.")
    consentimento_de_acompanhamento: bool = Field(description="Há consentimento válido para acompanhamento de caso.")


class NumerosDaEscola(BaseModel):
    escola_id: str
    remessa: str | None
    gerada_em: str | None
    numeros: list[NumeroDoMes]


class Renovacao(BaseModel):
    finalidades: list[Finalidade] = Field(min_length=1)
    responsavel_id: int | None = Field(None, description="Responsável registrado; vazio se maior de 18.")


class LinhaDoLivro(BaseModel):
    escola_id: str
    matricula: str
    nome: str
    nascimento: str
    idade: int
    responsaveis: str
    finalidades: str
    termo_valido_ate: str
    registro_em_dia: bool
    registrado_em: str


class Pendencia(BaseModel):
    caso_id: int
    escola_id: str
    matricula: str
    nivel: str
    motivo: str
