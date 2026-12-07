"""Agente do centro: o resumo da entidade. Três comandos e nada mais (A-B-C).

A · recebe: o pedido da administração ou da proteção de dados.
B · lê: só números. Casos por nível e por escola, pendências de registro, termos vencidos e a vencer,
    escolas sem remessa. Nenhum nome, nenhum relato.
C · retorna: o resumo, datado. As regras decidem o que é alerta; o modelo, se houver, só reescreve os
    números em texto corrido, e a guarda derruba qualquer texto que traga o nome de um aluno.
"""
from datetime import date, datetime

from app.agentes import modelo
from app.agentes.guarda import texto_seguro
from centro.banco import Centro, agora

DIAS_SEM_REMESSA = 7
DIAS_PARA_VENCER = 30

INSTRUCAO = {
    "en": "You write a short weekly summary for the administration of an organisation that supports schools. "
          "Use only the numbers given. Do not invent facts, names or advice. 4 to 6 sentences, plain English.",
    "pt": "Você escreve um resumo semanal curto para a administração de uma entidade que apoia escolas. "
          "Use só os números dados. Não invente fatos, nomes nem conselhos. 4 a 6 frases, português simples.",
}


def numeros(c: Centro, hoje: date | None = None) -> dict:
    hoje = hoje or date.today()
    casos = c.casos()
    por_nivel = {n: sum(k["nivel"] == n for k in casos) for n in ("imediata", "saude", "atencao")}
    escolas = []
    for e in c.escolas():
        remessas = c.remessas(e["id"])
        ultima = remessas[0]["recebida_em"] if remessas else None
        dias = (hoje - datetime.fromisoformat(ultima).date()).days if ultima else None
        escolas.append({"id": e["id"], "nome": e["nome"], "ativa": e["ativa"], "alunos_ativos": e["alunos_ativos"],
                        "casos": sum(k["escola_id"] == e["id"] for k in casos),
                        "ultima_remessa": ultima, "dias_sem_remessa": dias})
    livro = c.livro()
    ativos = [l for l in livro if l["termo_valido_ate"]]
    a_vencer = sum(1 for l in ativos if l["registro_em_dia"]
                   and 0 <= (date.fromisoformat(l["termo_valido_ate"]) - hoje).days <= DIAS_PARA_VENCER)
    pendencias = c.pendencias_de_registro()
    motivos: dict[str, int] = {}
    for p in pendencias:
        motivos[p["motivo"]] = motivos.get(p["motivo"], 0) + 1
    return {"casos_por_nivel": por_nivel, "casos": len(casos), "escolas": escolas,
            "alunos_no_registro": len(livro), "alunos_em_dia": sum(l["registro_em_dia"] for l in livro),
            "termos_a_vencer_em_30_dias": a_vencer, "pendencias_de_registro": motivos}


def _alertas(n: dict, idioma: str) -> list[str]:
    en = idioma == "en"
    saida = []
    if n["casos_por_nivel"]["imediata"]:
        k = n["casos_por_nivel"]["imediata"]
        saida.append(f"{k} immediate case(s) to follow today." if en else f"{k} caso(s) imediato(s) para acompanhar hoje.")
    for e in n["escolas"]:
        if not e["ativa"]:
            continue
        if e["dias_sem_remessa"] is None:
            saida.append(f"{e['nome']} has never sent its cases." if en else f"{e['nome']} nunca mandou os casos.")
        elif e["dias_sem_remessa"] > DIAS_SEM_REMESSA:
            d = e["dias_sem_remessa"]
            saida.append(f"{e['nome']}: no cases received for {d} days." if en
                         else f"{e['nome']}: {d} dias sem mandar os casos.")
    total = sum(n["pendencias_de_registro"].values())
    if total:
        saida.append(f"{total} case(s) for children whose registration needs to be regularised." if en
                     else f"{total} caso(s) de criança com o registro a regularizar.")
    vencidos = n["alunos_no_registro"] - n["alunos_em_dia"]
    if vencidos:
        saida.append(f"{vencidos} student(s) with the enrolment term expired or revoked." if en
                     else f"{vencidos} aluno(s) com o termo de adesão vencido ou revogado.")
    if n["termos_a_vencer_em_30_dias"]:
        k = n["termos_a_vencer_em_30_dias"]
        saida.append(f"{k} enrolment term(s) expire in the next 30 days." if en
                     else f"{k} termo(s) de adesão vencem nos próximos 30 dias.")
    return saida


def _texto_das_regras(n: dict, alertas: list[str], idioma: str) -> str:
    p = n["casos_por_nivel"]
    if idioma == "en":
        topo = (f"{n['casos']} case(s) in the organisation's database: {p['imediata']} immediate, {p['saude']} health, "
                f"{p['atencao']} attention. {n['alunos_em_dia']} of {n['alunos_no_registro']} student(s) "
                f"have the enrolment term up to date.")
    else:
        topo = (f"{n['casos']} caso(s) no banco da entidade: {p['imediata']} imediato(s), {p['saude']} de saúde, "
                f"{p['atencao']} de atenção. {n['alunos_em_dia']} de {n['alunos_no_registro']} aluno(s) "
                f"com o termo de adesão em dia.")
    return " ".join([topo, *alertas]) if alertas else topo + (" Nothing else needs attention." if idioma == "en"
                                                              else " Nada mais pede atenção.")


def resumo(c: Centro, idioma: str = "en") -> dict:
    idioma = idioma if idioma in INSTRUCAO else "en"
    n = numeros(c)
    alertas = _alertas(n, idioma)
    texto = modelo.escrever(INSTRUCAO[idioma], {"numeros": n, "alertas": alertas})
    nomes = [k["nome"] for k in c.casos()] + [a["nome"] for a in c.alunos()]
    texto = texto_seguro(texto, nomes)
    escrito_por = modelo.assinatura() if texto else "regras"
    return {"gerado_em": agora(), "numeros": n, "alertas": alertas,
            "texto": texto or _texto_das_regras(n, alertas, idioma), "texto_escrito_por": escrito_por}
