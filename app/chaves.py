"""Motor de chaves: lê o relato do professor e devolve só o TEMA da situação.

Regras escritas à mão, sem agente de IA, código manual, como em regras.py: cada chave tem as expressões que a disparam,
e cada chave sai junto com o trecho do relato que a disparou, para qualquer pessoa ver o porquê.

A chave descreve a situação, nunca a pessoa: "ameaça", não gera classificação de pessoa, exemplo: "agressivo". Estudos de comportamento
fica a cargo do profissional de saúde mental, que decide e assina. O modelo de evasão não lê essas chaves geradas. Essas chaves ficam como banco de dados de históricos de situações reais, para estudo de caso.

Limitação conhecida: o motor não entende negação ("não bateu em ninguém" ainda dispara
"conflito físico"). Por isso a coordenação pode descartar uma chave que o motor errou.

Idiomas: o professor marca o idioma do relato. O motor lê português e inglês (IDIOMAS_DO_MOTOR).
Relato em outro idioma (suaíli, por exemplo) não passa pelo motor e não dispara chave: fica com a
etiqueta de leitura humana, para a coordenação ler. O motor não adivinha idioma nem inventa chave.
"""
import re

# chave -> (nome legível, gravidade, expressões). As expressões são comparadas sem maiúscula, a partir
# do começo de uma palavra ("amea[cç]" pega ameaça, ameaçou, ameaçando), com e sem acento.
CHAVES = {
    "ameaca": ("ameaça", "imediata",
               [r"amea[cç]", r"vou te matar", r"vou matar", r"vai se arrepender", r"vou pegar (ele|ela|voc[eê])"]),
    "arma": ("arma", "imediata", [r"armas?\b", r"facas?\b", r"canivetes?\b", r"rev[oó]lver", r"pistola",
                                  r"atirar", r"tiros?\b"]),
    "autolesao": ("fala em se machucar", "imediata",
                  [r"se matar", r"suic[ií]d", r"se cortar", r"cortes no", r"automutil", r"n[aã]o quer mais viver"]),
    "conflito_fisico": ("conflito físico", "atencao",
                        [r"bat(eu|endo|er)\b", r"agred", r"socos?\b", r"chut(ou|ando)\b", r"empurr",
                         r"brig(a|as|ou|ando|ar)\b"]),
    "discurso_de_odio": ("discurso de ódio", "atencao", [r"[óo]dio", r"racis", r"homof[óo]b", r"nazis", r"xenof[óo]b"]),
    "discurso_sombrio": ("discurso sombrio", "atencao", [r"dark", r"sombri", r"morte", r"morrer", r"sumir"]),
    "bullying": ("bullying", "atencao", [r"bullying", r"humilh", r"zoa[cç]", r"apelid", r"exclu[ií]d"]),
    "isolamento": ("isolamento", "atencao", [r"isolad", r"sozinh", r"calad", r"n[aã]o fala com ningu[eé]m"]),
    "faltas": ("faltas e atrasos", "atencao", [r"falt(ou|as|ando)\b", r"ausen", r"n[aã]o veio", r"atras(o|os|ad)"]),
    # Problemas pessoais ou familiares: expressões estreitas de propósito ("em casa", "na família"), para
    # não disparar com "foi para casa" ou "dever de casa". Melhor um falso negativo do que um falso positivo.
    "problemas_familiares": ("problemas pessoais ou familiares", "atencao",
                             [r"problemas? (em casa|na fam[ií]lia|familiar|familiares|pessoa(l|is))",
                              r"(algo|alguma coisa|coisa|situa[cç][aã]o) (em|na) casa",
                              r"brigas? (em casa|dos pais|na fam[ií]lia)", r"pais (est[aã]o )?(se )?separ", r"div[oó]rcio dos pais"]),
    "substancias": ("substâncias", "atencao", [r"drogas?\b", r"maconha", r"[áa]lcool", r"bebida", r"cigarr", r"vape"]),
    "companhias": ("companhias", "atencao", [r"m[áa]s companhias", r"companhias? (estranh|de fora|ruins?)",
                                             r"aliciad", r"gente de fora", r"turma de fora"]),
    # Saúde do aluno: desmaio e febre alta não esperam a reunião da semana (em região de difícil acesso,
    # febre alta pode ser malária grave). Doença, fome, diarreia e vômito vão sempre para o topo da pauta.
    "desmaio": ("desmaio", "imediata", [r"desmai", r"perdeu (a )?consci[eê]ncia", r"convuls"]),
    "febre_alta": ("febre alta", "imediata", [r"febre alta", r"ardendo em febre", r"febre de (39|40|41)",
                                              r"febre muito alta"]),
    "doenca": ("doença", "saude", [r"doen[cç]a", r"doente", r"febre", r"mal[aá]ria", r"passou mal",
                                   r"passando mal"]),
    "fome": ("fome", "saude", [r"fome", r"famint", r"sem comer", r"n[aã]o (comeu|come|tinha o que comer)",
                               r"sem merenda", r"sem comida"]),
    "diarreia": ("diarreia ou vômito", "saude", [r"diarr", r"v[oô]mit"]),
}

# Gravidade: imediata (notifica toda a entidade), saude (sempre prioritário), atencao (pauta normal).
GRAVIDADES = ("imediata", "saude", "atencao")

IDIOMAS_DO_MOTOR = ("pt", "en")

# As mesmas chaves, com as expressões em inglês. Mesma regra: começo de palavra, sem maiúscula.
EXPRESSOES_EN = {
    "ameaca": [r"threat", r"i will kill", r"i'll kill", r"gonna kill", r"(will|you'll) regret", r"i'll get (him|her|you)"],
    "arma": [r"weapons?\b", r"knif", r"knives", r"machetes?\b", r"pangas?\b", r"guns?\b", r"pistol", r"shoot"],
    "autolesao": [r"kill (him|her|my|them)sel", r"suicid", r"cut (him|her|my|them)sel", r"self.harm",
                  r"(doesn't|does not|don't) want to live", r"wants? to die"],
    "conflito_fisico": [r"hit(s|ting)?\b", r"punch", r"kick(ed|ing|s)?\b", r"push(ed|ing)?\b", r"fight",
                        r"fought", r"assault", r"beat (him|her|them|up)"],
    "discurso_de_odio": [r"hate", r"racis", r"homophob", r"nazi", r"xenophob", r"tribalis"],
    "discurso_sombrio": [r"dark", r"death", r"die(s|d)?\b", r"disappear"],
    "bullying": [r"bully", r"bullied", r"humiliat", r"mock", r"teas(e|ed|ing)\b", r"nickname", r"left out",
                 r"excluded"],
    "isolamento": [r"isolat", r"alone", r"withdrawn", r"(doesn't|does not) talk to anyone", r"very quiet"],
    "faltas": [r"absen", r"missed (school|class|classes|lessons)", r"(did not|didn't) come", r"late\b", r"truan"],
    "problemas_familiares": [r"(problems?|issues?|trouble) (at home|in the family|with (her|his|their) family)",
                             r"(family|personal) (problems?|issues?|trouble)",
                             r"(something|issues?|problems?|trouble) at (her|his|their) (home|house)",
                             r"(her|his|their) parents (are )?(fighting|separat|divorc)"],
    "substancias": [r"drugs?\b", r"marijuana", r"weed\b", r"bhang", r"alcohol", r"drunk", r"cigarett", r"vape",
                    r"miraa", r"khat"],
    "companhias": [r"bad company", r"older (boys|men|girls|women)", r"groom", r"gangs?\b", r"outsiders"],
    "desmaio": [r"faint", r"passed out", r"collaps", r"unconscious", r"seizure", r"convuls"],
    "febre_alta": [r"high fever", r"high temperature", r"burning (up|with fever)", r"very high fever"],
    "doenca": [r"sick", r"ill\b", r"illness", r"fever", r"malaria", r"unwell"],
    "diarreia": [r"diarrh", r"vomit", r"throwing up"],
    "fome": [r"hungry", r"hunger", r"no food", r"(did not|didn't|hasn't|had not|hadn't) eat", r"skipp(ed|ing) meals",
             r"no (lunch|breakfast|meal)"],
}


def extrair(relato: str, idioma: str = "pt") -> list[dict]:
    """Cada chave encontrada no relato, uma vez só, com o trecho (a frase) que a disparou.

    Idioma que o motor não lê devolve lista vazia: o relato vai para a leitura humana.
    """
    if idioma not in IDIOMAS_DO_MOTOR:
        return []
    frases = [f.strip() for f in re.split(r"(?<=[.!?;])\s+|\n+", relato) if f.strip()]
    achadas = []
    for chave, (_, gravidade, expressoes) in CHAVES.items():
        if idioma == "en":
            expressoes = EXPRESSOES_EN[chave]
        padrao = re.compile(r"\b(" + "|".join(expressoes) + ")")
        frase = next((f for f in frases if padrao.search(f.casefold())), None)
        if frase:
            achadas.append({"chave": chave, "gravidade": gravidade, "trecho": frase[:200]})
    return achadas
