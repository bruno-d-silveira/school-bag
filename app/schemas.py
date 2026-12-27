"""Contratos de dados da API (Pydantic): o que entra e o que sai."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class DadosEstudante(BaseModel):
    """O que o modelo usa. Nenhum nome, nenhum documento: só a trajetória acadêmica."""
    idade: int = Field(..., ge=17, le=70, description="Idade na matrícula (17 a 70 anos)")
    nota_admissao: float = Field(..., ge=95, le=190, description="Nota de admissão (escala 95 a 190)")
    disciplinas_1sem_inscritas: int = Field(..., ge=0, le=26)
    disciplinas_1sem_aprovadas: int = Field(..., ge=0, le=26)
    media_1sem: float = Field(..., ge=0, le=20, description="Média do 1º semestre (0 a 20)")
    disciplinas_2sem_inscritas: int = Field(..., ge=0, le=23)
    disciplinas_2sem_aprovadas: int = Field(..., ge=0, le=20)
    media_2sem: float = Field(..., ge=0, le=20, description="Média do 2º semestre (0 a 20)")
    disciplinas_2sem_sem_avaliacao: int = Field(..., ge=0, le=12,
                                                description="Disciplinas sem nenhuma avaliação feita")
    mensalidade_em_dia: bool
    devedor: bool
    bolsista: bool
    mora_longe_de_casa: bool
    turno_diurno: bool

    model_config = {"json_schema_extra": {"example": {
        "idade": 19, "nota_admissao": 125.0,
        "disciplinas_1sem_inscritas": 6, "disciplinas_1sem_aprovadas": 2, "media_1sem": 10.5,
        "disciplinas_2sem_inscritas": 6, "disciplinas_2sem_aprovadas": 1, "media_2sem": 9.8,
        "disciplinas_2sem_sem_avaliacao": 2,
        "mensalidade_em_dia": False, "devedor": True, "bolsista": False,
        "mora_longe_de_casa": True, "turno_diurno": False}}}


class Fator(BaseModel):
    fator: str = Field(..., description="Coluna do dado que mais empurrou o risco para cima")
    descricao: str
    peso: float


class Predicao(BaseModel):
    risco_evasao: float = Field(..., ge=0, le=1, description="Probabilidade estimada de evadir")
    nivel: Literal["baixo", "medio", "alto"]
    fatores_do_dado: list[Fator]
    limitacoes_do_modelo: list[str]
    perguntas_para_conversa: list[str]


class Saude(BaseModel):
    status: Literal["ok"]
    modelo_carregado: bool
    modelo: str | None


class Matricula(BaseModel):
    situacao: Literal["ativa", "inativa"]
    motivo: str | None = Field(None, description="Por que a matrícula está inativa")


class Frequencia(BaseModel):
    """Presença por semestre. Vem do diário de classe da escola; não entra no modelo."""
    sem1: int = Field(..., ge=0, le=100, description="Frequência no 1º semestre (%)")
    sem2: int = Field(..., ge=0, le=100, description="Frequência no 2º semestre (%)")
    fonte: Literal["demo", "diario_de_classe"]


class PontoMedia(BaseModel):
    m1: float = Field(..., ge=0, le=10, description="Média do 1º semestre (0 a 10)")
    m2: float = Field(..., ge=0, le=10, description="Média do 2º semestre (0 a 10)")
    evadiu: bool


class IndicadorMedias(BaseModel):
    r: float = Field(..., ge=-1, le=1, description="Correlação de Pearson entre as duas médias")
    n: int
    pontos: list[PontoMedia]


class Aluno(BaseModel):
    id: str
    nome: str
    turma: str
    email_responsavel: str
    matricula: Matricula
    frequencia: Frequencia
    dados: DadosEstudante


class Professor(BaseModel):
    id: str
    nome: str


class NovoRegistro(BaseModel):
    aluno_id: str = Field(..., pattern=r"^A\d{4}$", examples=["A0001"])
    nome_completo: str = Field(..., min_length=3, max_length=120,
                               description="Assinatura: o nome completo do professor que fez o login")
    acompanhamento: str = Field(..., min_length=10, max_length=1000,
                                description="O que o professor tem observado (não entra no modelo)")
    idioma: Literal["pt", "en", "sw"] = Field("pt", description="Idioma em que o professor escreveu o relato. "
                                              "O motor de chaves lê pt e en; sw vai para a leitura humana")


class TrechoDaChave(BaseModel):
    id: int = Field(..., description="Id da chave no banco de chaves (para descartar)")
    nome: str
    trecho: str


class Registro(BaseModel):
    id: int
    aluno_id: str
    professor: str
    acompanhamento: str
    predicao: Predicao
    status: Literal["aguardando_coordenacao", "aprovado"]
    criado_em: datetime
    aprovado_em: datetime | None = None
    aprovado_por: str | None = None
    chaves: list[str] = Field([], description="Temas que o motor achou no relato (menos os descartados)")
    trechos: list[TrechoDaChave] = Field([], description="Cada chave com a frase do relato que a disparou")
    alerta: bool = Field(False, description="Alguma chave de perigo iminente: o caso vai para o topo da fila")
    idioma: Literal["pt", "en", "sw"] = "pt"
    leitura_humana: bool = Field(False, description="O motor não lê o idioma do relato: a coordenação lê o original")


class ChaveOcorrida(BaseModel):
    """Uma chave do banco de chaves: o tema, o trecho do relato que a disparou e a situação do caso."""
    id: int
    registro_id: int
    aluno_id: str
    chave: str
    nome: str
    gravidade: Literal["imediata", "saude", "atencao"]
    trecho: str
    situacao: Literal["aberta", "solucionada", "descartada"]
    em: datetime
    professor: str
    atualizado_por: str | None = None
    atualizado_em: datetime | None = None


class MudancaDeSituacao(BaseModel):
    """Descartada = o motor errou (por exemplo, uma negação que ele não entendeu)."""
    situacao: Literal["aberta", "solucionada", "descartada"]


class SerieDeChave(BaseModel):
    chave: str
    nome: str
    gravidade: Literal["imediata", "saude", "atencao"]
    por_mes: list[int] = Field(..., description="Ocorrências em cada mês letivo, sem nome de aluno")
    total: int


class PainelDeChaves(BaseModel):
    ano_letivo: int
    meses: list[str]
    chaves: list[SerieDeChave]


class RegistroEnviado(BaseModel):
    """O que o professor recebe: só a confirmação. A previsão fica com a coordenação."""
    id: int
    status: Literal["aguardando_coordenacao"]
    mensagem: str


class Acesso(BaseModel):
    registro_id: int | None = Field(None, description="Vazio quando a ação é sobre o aluno, não sobre um registro")
    acao: Literal["relatorio_enviado", "fila_vista", "ficha_aberta", "historico_aberto", "boletim_aberto",
                  "chaves_vistas", "chave_solucionada", "chave_descartada", "chave_aberta",
                  "aprovado", "documento_gerado", "documento_impresso", "envio_aberto",
                  "pauta_do_agente", "relato_traduzido", "banco_visto", "encaminhado_banco",
                  "encaminhado_saude", "notificacao_aberta", "caso_assumido", "officer_impresso",
                  "remessa_internet", "remessa_pen_drive"]
    quem: str
    em: datetime


class DisciplinaBoletim(BaseModel):
    disciplina: str
    notas: list[float | None] = Field(..., min_length=10, max_length=10,
                                      description="Fevereiro a dezembro, sem julho; vazio = mês que ainda não veio")
    faltas: list[int | None] = Field(..., min_length=10, max_length=10)
    medias_semestre: list[float | None] = Field(..., min_length=2, max_length=2)
    media_ano: float | None = Field(None, ge=0, le=10, description="Parcial enquanto o ano não fecha")
    total_faltas: int = Field(..., ge=0)
    # Aprovado e recuperação só depois que o ano fecha; antes, só onde a disciplina está em relação à média.
    situacao: Literal["aprovado", "em recuperação", "acima da média", "abaixo da média", "sem nota"]


class Boletim(BaseModel):
    """O boletim que os pais acompanham: disciplina por disciplina, mês a mês, em dois semestres."""
    aluno_id: str
    ano_letivo: int
    meses: list[str] = Field(..., min_length=10, max_length=10)
    mes_atual: int | None = Field(None, description="Índice do mês em andamento; vazio se o ano fechou")
    atualizado_em: date
    fechado: bool
    media_aprovacao: float
    disciplinas: list[DisciplinaBoletim]
    medias_mes: list[float | None] = Field(..., description="Média geral de cada mês")
    medias_semestre: list[float | None] = Field(..., min_length=2, max_length=2)
    frequencia: int = Field(..., ge=0, le=100, description="Frequência no ano até agora (%)")
    frequencia_minima: int = Field(75, description="Frequência mínima esperada; confirmar o número com a escola")
    fonte: Literal["demo", "diario_de_classe"]


class AvisoOficial(BaseModel):
    descricao: str
    severidade: str
    inicio: str
    fim: str
    riscos: list[str]
    instrucoes: list[str]


class DiaDeClima(BaseModel):
    data: date
    rotulo: str = Field(..., description="Hoje, Amanhã ou o dia da semana")
    tempo: Literal["sol", "parcial", "nublado", "neblina", "chuva", "tempestade"]
    temp_max: float | None = None
    temp_min: float | None = None
    swell_altura: float | None = Field(None, description="Altura máxima do swell no mar aberto (m)")
    swell_direcao: float | None = Field(None, description="De onde vem o swell (graus)")
    swell_rumo: str
    swell_periodo: float | None = Field(None, description="Período máximo do swell (s)")
    onda_praia: float | None = Field(None, description="Altura máxima da onda na praia (m)")
    mare_max: float | None = Field(None, description="Nível do mar máximo no dia, na praia (m)")
    chuva_mm: float | None = None
    chuva_prob: int | None = Field(None, ge=0, le=100)
    avisos: list[AvisoOficial]
    nivel: Literal["normal", "atencao", "alerta"] = Field(..., description="Vem só dos alertas do KMD")


class HorasDeOnda(BaseModel):
    tempo: list[str]
    onda_mar_aberto: list[float | None] = Field(..., description="Altura da onda no mar aberto (m)")
    onda_praia: list[float | None]


class Clima(BaseModel):
    """Mar e chuva dos próximos 7 dias para a escola no Quênia, com o nível dos alertas oficiais do KMD."""
    atualizado_em: datetime
    nivel: Literal["normal", "atencao", "alerta"] = Field(..., description="O pior nível de hoje até daqui a 2 dias")
    resumo: str = Field(..., description="Uma frase curta para o topo do painel")
    dias: list[DiaDeClima]
    horas: HorasDeOnda
    avisos: list[AvisoOficial]
    fontes: list[str]
    lugar: str = "Nairobi"
    praia: str = Field("Diani", description="De onde vem a onda na praia")
    orgao: str = Field("KMD", description="De quem são os avisos oficiais")
    contatos: str


class AvisoDaSemana(BaseModel):
    assunto: str
    texto: str


class Saida(BaseModel):
    """O que a coordenação fez com o documento. O sistema não sabe se o e-mail foi mesmo enviado."""
    tipo: Literal["documento_impresso", "envio_aberto", "officer_impresso"]


class LoginProfessor(BaseModel):
    professor_id: str = Field(..., pattern=r"^P\d{3}$", examples=["P001"])
    senha: str = Field(..., min_length=4, max_length=64)


class LoginCoordenacao(BaseModel):
    coordenador_id: str = Field(..., pattern=r"^C\d{3}$", examples=["C001"])
    senha: str = Field(..., min_length=4, max_length=64)


class PasseCoordenacao(BaseModel):
    """Vai no cabeçalho de cada pedido da coordenação: Authorization: Bearer <passe>."""
    passe: str
    nome: str
    expira_em: datetime


class PasseProfessor(PasseCoordenacao):
    """Passe do professor: abre o painel de alunos e o envio do relato, nunca as rotas da coordenação."""


class Documento(BaseModel):
    registro_id: int
    para: str
    assunto: str
    texto: str = Field(..., description="O convite: só a formalidade, sem notas")
    anexo: Literal["boletim"] | None = Field(None, description="O boletim vai à parte, como anexo")


class Encaminhar(BaseModel):
    destino: Literal["banco", "saude"] = Field(..., description="banco = toda a entidade; saude = o profissional de saúde")


class Sino(BaseModel):
    """Um caso grave em aberto: o número, o tempo e o funcionário. Nunca o nome da criança."""
    registro_id: int
    criado_em: str
    espera_segundos: int
    situacao: Literal["chamando", "aberto", "assumido"]
    quem: str | None = Field(None, description="O funcionário que abriu ou assumiu o caso")
    toca: bool
    atrasado: bool


class Assumido(BaseModel):
    registro_id: int
    quem: str
    em: str


class Ocorrencia(BaseModel):
    """Um caso no banco de ocorrências da entidade, com nome e matrícula."""
    registro_id: int
    matricula: str
    nome: str
    turma: str
    professor: str
    relato: str
    idioma: Literal["pt", "en", "sw"]
    criado_em: datetime
    temas: list[str]
    nivel: Literal["imediata", "saude", "atencao"]
    urgente: bool = Field(..., description="Chave imediata aberta: entrou sozinho no banco, sem esperar a coordenação")
    destinos: list[Literal["banco", "saude"]]
