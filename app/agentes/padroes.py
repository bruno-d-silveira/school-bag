"""Regras de escola: padrões que nenhuma tela de aluno mostra sozinha. Vão SÓ para a coordenação.

1. Fome coletiva: MINIMO_DE_ALUNOS ou mais alunos com a chave "fome" aberta nos últimos 7 dias viram
   um aviso da escola ("a merenda pode ter parado"). O aviso traz só o número, nunca quem são. Abaixo
   do mínimo não sai nada: com 1 ou 2 alunos, o número já apontaria quem é, e o caso individual já está
   na pauta pelo pseudônimo.

2. Lembrete da malária (só onde o local tem malária, LOCAIS_COM_MALARIA): depois de um alerta oficial
   de chuva forte ou enchente que cobriu a escola, a coordenação recebe um lembrete por 60 dias. Base:
   no oeste do Quênia o pico de transmissão vem 1 a 2 meses depois das chuvas (estudo nas terras altas
   de Kakamega). É um lembrete com data e fonte, não previsão nem diagnóstico.

3. Leitura humana: relato em idioma que o motor não lê (suaíli) não vira chave e não entra nos casos.
   Para a pauta não dizer só "nenhuma ocorrência", ela conta quantos desses relatos ainda esperam a
   coordenação. Só o número: nenhuma chave inventada, nenhum aluno marcado.

Os alertas de chuva ficam guardados na tabela avisos_oficiais (dado público, sem aluno), porque o feed
oficial só traz os últimos alertas.
"""
from datetime import date, datetime, timedelta

MINIMO_DE_ALUNOS = 3
DIAS_DA_FOME = 7
DIAS_DA_MALARIA = 60
LOCAIS_COM_MALARIA = {"quenia"}

TEXTO = {
    "fome": {
        "pt": "{n} alunos com relato de fome nos últimos {d} dias. Pode ser falta de comida em casa ou a merenda "
              "que parou: vale conferir a merenda da escola.",
        "en": "{n} students reported hungry in the last {d} days. It may be lack of food at home or a school meal "
              "programme that stopped: worth checking the school meals.",
    },
    "leitura_humana": {
        "pt": "{n} relato(s) em idioma que o motor de chaves não lê esperam a leitura da coordenação. "
              "O agente não sabe o que dizem: leia o original na fila.",
        "en": "{n} report(s) in a language the key engine does not read are waiting for the coordination to read. "
              "The agent does not know what they say: read the original in the queue.",
    },
    "malaria": {
        "pt": "Houve alerta oficial de chuva forte em {inicio}. No oeste do Quênia, o pico de malária costuma vir 1 a 2 "
              "meses depois da chuva. Lembrete até {ate}: água parada perto da escola, mosquiteiros, e febre ou "
              "falta por doença em sala vão para o serviço de saúde.",
        "en": "There was an official heavy rain alert on {inicio}. In western Kenya, malaria usually peaks 1 to 2 "
              "months after the rains. Reminder until {ate}: standing water near the school, bed nets, and fever or "
              "sick-day absences go to the health service.",
    },
}


def fome_coletiva(escola, idioma: str = "pt", hoje: date | None = None) -> dict | None:
    hoje = hoje or date.today()
    desde = (hoje - timedelta(days=DIAS_DA_FOME)).isoformat()
    with escola._con() as con:
        n = con.execute("select count(distinct aluno_id) from chaves where chave = 'fome' and situacao = 'aberta' "
                        "and substr(em, 1, 10) >= ?", (desde,)).fetchone()[0]
    if n < MINIMO_DE_ALUNOS:
        return None
    return {"tipo": "fome_coletiva", "texto": TEXTO["fome"][idioma].format(n=n, d=DIAS_DA_FOME), "ate": None}


def leitura_humana(escola, idioma: str = "pt") -> dict | None:
    from app.chaves import IDIOMAS_DO_MOTOR
    marcas = ",".join("?" for _ in IDIOMAS_DO_MOTOR)
    with escola._con() as con:
        n = con.execute(f"select count(*) from registros where status = 'aguardando_coordenacao' "
                        f"and idioma not in ({marcas})", IDIOMAS_DO_MOTOR).fetchone()[0]
    if not n:
        return None
    return {"tipo": "leitura_humana", "texto": TEXTO["leitura_humana"][idioma].format(n=n), "ate": None}


def guardar_chuvas(escola, local: str, chuvas: list[dict]) -> None:
    with escola._con() as con:
        con.execute("""create table if not exists avisos_oficiais (
            identificador text primary key, local text, evento text, inicio text, fim text)""")
        for c in chuvas:
            con.execute("insert or ignore into avisos_oficiais values (?,?,?,?,?)",
                        (c["identificador"], local, c["evento"], c["inicio"], c["fim"]))


def lembrete_malaria(escola, local: str, idioma: str = "pt", hoje: date | None = None) -> dict | None:
    if local not in LOCAIS_COM_MALARIA:
        return None
    hoje = hoje or date.today()
    with escola._con() as con:
        existe = con.execute("select 1 from sqlite_master where name = 'avisos_oficiais'").fetchone()
        inicios = [r[0] for r in con.execute("select inicio from avisos_oficiais where local = ?", (local,))] if existe else []
    dentro = [d for d in (datetime.fromisoformat(i).date() for i in inicios)
              if d <= hoje <= d + timedelta(days=DIAS_DA_MALARIA)]
    if not dentro:
        return None
    ultima = max(dentro)
    ate = ultima + timedelta(days=DIAS_DA_MALARIA)
    br = lambda d: d.strftime("%d/%m/%Y")
    return {"tipo": "lembrete_malaria", "ate": ate.isoformat(),
            "texto": TEXTO["malaria"][idioma].format(inicio=br(ultima), ate=br(ate))}
