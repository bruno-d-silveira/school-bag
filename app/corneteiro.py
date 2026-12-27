"""Corneteiro: o sino do caso grave.

A mesma regra do Corneteiro do motor da casa: todo caso tem um número e uma hora, e espera um aperto de mão.

- chamando: ninguém abriu. O sino toca; depois da janela, a tela manda chamar o substituto.
- aberto: alguém abriu o caso. O sino cala na hora, e volta depois da janela se ninguém assumir.
- assumido: alguém disse "está comigo". O sino cala, e o aviso fica na tela.

O aviso só sai da tela quando o caso é encaminhado, revisto (aprovado) ou recebido pelo centro (app/escola.py).
O sino leva o número do relato, o tempo e o nome do funcionário: nunca o nome, o tema ou o texto da criança.
"""
from datetime import datetime

JANELA_SEGUNDOS = 120


def avisos(casos: list[dict], agora: datetime | None = None) -> list[dict]:
    """Os casos graves em aberto, do mais antigo para o mais novo, e quais deles tocam agora."""
    agora = agora or datetime.now()

    def desde(quando: str) -> int:
        return max(0, int((agora - datetime.fromisoformat(quando)).total_seconds()))

    saida = []
    for c in sorted(casos, key=lambda c: c["criado_em"]):
        if c["assumido_por"]:
            situacao, quem, toca, atrasado = "assumido", c["assumido_por"], False, False
        elif c["aberto_em"]:
            atrasado = desde(c["aberto_em"]) >= JANELA_SEGUNDOS
            situacao, quem, toca = "aberto", c["aberto_por"], atrasado
        else:
            situacao, quem, toca, atrasado = "chamando", None, True, desde(c["criado_em"]) >= JANELA_SEGUNDOS
        saida.append({"registro_id": c["id"], "criado_em": c["criado_em"], "espera_segundos": desde(c["criado_em"]),
                      "situacao": situacao, "quem": quem, "toca": toca, "atrasado": atrasado})
    return saida
