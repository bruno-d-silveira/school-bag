"""O que os dois agentes devolvem. Nenhum campo traz nome, turma, e-mail ou relato."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Caso(BaseModel):
    pseudonimo: str = Field(..., examples=["ALUNO-3F9A1C02BE"])
    nivel: Literal["urgente", "prioritario", "acompanhar"]
    temas: list[str] = Field(..., description="O tema de cada chave aberta, nunca o trecho do relato")
    abertas: int
    desde: str = Field(..., description="Data da chave aberta mais antiga")
    minutos: int = Field(..., description="Tempo sugerido na reunião da semana")


class Encaminhamento(BaseModel):
    """O .json para o profissional de saúde. O ambiente dele abre o cadastro pelo pseudônimo."""
    para: Literal["profissional_de_saude"]
    pseudonimo: str
    nivel: Literal["urgente", "prioritario"]
    temas: list[str]
    pedido: str
    gerado_em: datetime
    gerado_por: Literal["agente_coordenacao"]


class AvisoDaEscola(BaseModel):
    """Padrão da escola, sem aluno: só o número ou a data. Vai só para a coordenação."""
    tipo: Literal["leitura_humana", "fome_coletiva", "lembrete_malaria", "fonte_indisponivel"]
    texto: str
    ate: str | None = Field(None, description="Até quando o lembrete vale")


class PautaDaCoordenacao(BaseModel):
    gerado_em: datetime
    casos: list[Caso]
    alertas: list[str] = Field(..., description="Pseudônimos com caso urgente: voltam à coordenação na hora")
    encaminhamentos: list[Encaminhamento]
    minutos_da_reuniao: int
    avisos_da_escola: list[AvisoDaEscola] = Field([], description="Padrões da escola: fome coletiva, malária")
    resumo: str
    texto_escrito_por: str = Field(..., description="'regras', 'ollama:<modelo>' ou 'compativel:<modelo>'")
    pseudonimo_estavel: bool = Field(..., description="False: sem CEF_SEGREDO_PSEUDONIMO, o pseudônimo muda "
                                                      "quando a API reinicia")


class AvisoNormalizado(BaseModel):
    evento: str
    severidade_fonte: str
    severidade_cap: Literal["Minor", "Moderate", "Severe", "Extreme", "Unknown"]
    inicio: str
    fim: str
    instrucoes: list[str]


class PedidoDeTraducao(BaseModel):
    registro_id: int
    para: Literal["pt", "en"]


class Traducao(BaseModel):
    """Tradução automática do relato, feita só por modelo local. O original continua valendo."""
    registro_id: int
    de: Literal["pt", "en", "sw"]
    para: Literal["pt", "en"]
    texto: str
    traduzido_por: str
    aviso: str


class AlertaDeCenario(BaseModel):
    gerado_em: datetime
    local: str
    nivel: Literal["normal", "atencao", "alerta"]
    emitir: bool = Field(..., description="True: o comunicado vai para todos os professores")
    destinatarios: int
    avisos: list[AvisoNormalizado]
    comunicado: str | None
    texto_escrito_por: str
    fonte: str
    lido_em: datetime | None = Field(None, description="Preenchido quando a fonte falhou agora e o quadro é o último guardado")
