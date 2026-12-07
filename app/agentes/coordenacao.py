"""Agente 1, da coordenação: lê só o banco de chaves e monta a pauta da semana.

O que ele lê: o tema (chave), a gravidade, a situação e a data de cada ocorrência aberta, com o aluno
trocado por um pseudônimo. O SELECT abaixo é a primeira guarda: o trecho do relato, o nome e a turma
nunca saem do banco para o agente.

O que as regras decidem (sem modelo):
- urgente: alguma chave de gravidade imediata aberta (ameaça, arma, fala em se machucar). O caso volta
  para a coordenação como alerta, na hora.
- prioritário: alguma chave de saúde aberta (doença, fome, diarreia ou vômito), 3 ou mais chaves
  abertas, ou 2 temas diferentes. A saúde do aluno é sempre prioridade.
- acompanhar: o resto.
Ordem da pauta: urgente, prioritário, acompanhar; dentro de cada nível, mais chaves abertas primeiro
e, empatando, o caso aberto há mais tempo.

Para urgente e prioritário sai um encaminhamento (.json) para o profissional de saúde, só com o
pseudônimo e o pedido "verifique a situação". Quem abre o cadastro é o ambiente dele, não o agente.

O modelo de linguagem, se houver, só escreve o resumo da pauta. Ele não muda a ordem nem o nível.
"""
from datetime import datetime

from app.agentes import guarda, modelo
from app.chaves import CHAVES

ORDEM_DO_NIVEL = {"urgente": 0, "prioritario": 1, "acompanhar": 2}
MINUTOS_DO_NIVEL = {"urgente": 20, "prioritario": 15, "acompanhar": 10}

INSTRUCAO = {
    "pt": ("Você ajuda a coordenação de uma escola. Recebe a pauta da semana em JSON, já com a prioridade "
           "decidida. Escreva um resumo de no máximo 6 linhas, em português simples. Use só os pseudônimos "
           "(ALUNO-...). Não mude a ordem nem o nível, não invente fatos, não dê diagnóstico e não "
           "descreva pessoas: fale das situações."),
    "en": ("You help a school's coordination team. You receive this week's agenda as JSON, with priorities "
           "already decided. Write a summary of at most 6 lines in plain English. Use only the pseudonyms "
           "(ALUNO-...). Do not change the order or the level, do not invent facts, do not diagnose and do "
           "not describe people: talk about situations."),
}


def ocorrencias_sem_pessoa(escola) -> list[dict]:
    """As ocorrências abertas, sem trecho do relato, sem nome e sem turma."""
    with escola._con() as con:
        linhas = con.execute(
            "select aluno_id, chave, gravidade, em from chaves where situacao = 'aberta' order by em, id"
        ).fetchall()
    return [{"pseudonimo": guarda.pseudonimo(r["aluno_id"]), "aluno_id": r["aluno_id"], "chave": r["chave"],
             "gravidade": r["gravidade"], "em": r["em"]} for r in linhas]


def _nivel(imediatas: int, abertas: int, temas: int, saude: int = 0) -> str:
    if imediatas:
        return "urgente"
    if saude or abertas >= 3 or temas >= 2:
        return "prioritario"
    return "acompanhar"


def montar_casos(ocorrencias: list[dict]) -> list[dict]:
    """Junta as ocorrências por aluno e aplica as regras. O aluno_id fica só para a trilha de auditoria."""
    por_aluno: dict[str, list[dict]] = {}
    for o in ocorrencias:
        por_aluno.setdefault(o["aluno_id"], []).append(o)
    casos = []
    for aluno_id, lista in por_aluno.items():
        temas = sorted({o["chave"] for o in lista})
        imediatas = sum(o["gravidade"] == "imediata" for o in lista)
        saude = sum(o["gravidade"] == "saude" for o in lista)
        nivel = _nivel(imediatas, len(lista), len(temas), saude)
        casos.append({"aluno_id": aluno_id, "pseudonimo": lista[0]["pseudonimo"], "nivel": nivel,
                      "temas": [CHAVES[t][0] for t in temas], "abertas": len(lista),
                      "desde": min(o["em"] for o in lista)[:10], "minutos": MINUTOS_DO_NIVEL[nivel]})
    casos.sort(key=lambda c: (ORDEM_DO_NIVEL[c["nivel"]], -c["abertas"], c["desde"]))
    return casos


def encaminhamento(caso: dict, agora: str) -> dict:
    """O .json para o profissional de saúde: o pseudônimo e o pedido, nada mais."""
    return {"para": "profissional_de_saude", "pseudonimo": caso["pseudonimo"], "nivel": caso["nivel"],
            "temas": caso["temas"], "pedido": f"Verifique a situação do aluno {caso['pseudonimo']}.",
            "gerado_em": agora, "gerado_por": "agente_coordenacao"}


def _texto_das_regras(casos: list[dict], idioma: str) -> str:
    if not casos:
        return ("Nenhuma ocorrência aberta. O agente não inventa perigo: sem registro, sem pauta."
                if idioma == "pt" else "No open occurrences. The agent does not invent danger: no record, no agenda.")
    contagem = {n: sum(c["nivel"] == n for c in casos) for n in ORDEM_DO_NIVEL}
    if idioma == "en":
        linhas = [f"{len(casos)} case(s) on this week's agenda: {contagem['urgente']} urgent, "
                  f"{contagem['prioritario']} priority, {contagem['acompanhar']} to follow."]
        linhas += [f"- {c['pseudonimo']}: {c['nivel']}, {c['abertas']} open, since {c['desde']}." for c in casos]
    else:
        linhas = [f"{len(casos)} caso(s) na pauta da semana: {contagem['urgente']} urgente(s), "
                  f"{contagem['prioritario']} prioritário(s), {contagem['acompanhar']} para acompanhar."]
        linhas += [f"- {c['pseudonimo']}: {c['nivel']}, {c['abertas']} aberta(s), desde {c['desde']}, "
                   f"{', '.join(c['temas'])}." for c in casos]
    return "\n".join(linhas)


def pauta(escola, nomes_proibidos: list[str], idioma: str = "pt") -> dict:
    agora = datetime.now().isoformat(timespec="seconds")
    casos = montar_casos(ocorrencias_sem_pessoa(escola))
    para_o_modelo = [{k: c[k] for k in ("pseudonimo", "nivel", "temas", "abertas", "desde")} for c in casos]
    texto = None
    if casos:
        texto = guarda.texto_seguro(modelo.escrever(INSTRUCAO[idioma], {"pauta": para_o_modelo}), nomes_proibidos)
    return {
        "gerado_em": agora,
        "casos": [{k: v for k, v in c.items() if k != "aluno_id"} for c in casos],
        "alertas": [c["pseudonimo"] for c in casos if c["nivel"] == "urgente"],
        "encaminhamentos": [encaminhamento(c, agora) for c in casos if c["nivel"] != "acompanhar"],
        "minutos_da_reuniao": sum(c["minutos"] for c in casos),
        "resumo": texto or _texto_das_regras(casos, idioma),
        "texto_escrito_por": modelo.assinatura() if texto else "regras",
        "pseudonimo_estavel": guarda.segredo_configurado(),
        "_alunos_na_pauta": [c["aluno_id"] for c in casos],  # só para a trilha de auditoria; a rota tira
    }
