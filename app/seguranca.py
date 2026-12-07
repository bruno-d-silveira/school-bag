"""Senha do professor: só o hash vai para o banco, nunca o texto."""
import hashlib
import hmac

ITERACOES = 200_000


def gerar_hash(senha: str, sal: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), bytes.fromhex(sal), ITERACOES).hex()


def senha_confere(senha: str, sal: str, senha_hash: str) -> bool:
    # compare_digest leva o mesmo tempo acerte ou erre: não entrega pistas a quem tenta adivinhar.
    return hmac.compare_digest(gerar_hash(senha, sal), senha_hash)


class TentativasDeLogin:
    """Cinco senhas erradas seguidas para o mesmo usuário bloqueiam o login dele por 15 minutos.

    Fica só na memória (como o passe): reiniciar o servidor zera a conta. A conta é por usuário, não por
    endereço: numa escola, vários computadores podem sair pelo mesmo endereço de internet.
    """
    LIMITE = 5
    BLOQUEIO = 15 * 60  # segundos

    def __init__(self, relogio=None):
        import time
        self._relogio = relogio or time.monotonic
        self._erros: dict[tuple, list[float]] = {}

    def minutos_de_bloqueio(self, chave: tuple) -> int:
        """0 se pode tentar; senão, quantos minutos faltam (arredondado para cima)."""
        agora = self._relogio()
        erros = [t for t in self._erros.get(chave, []) if agora - t < self.BLOQUEIO]
        self._erros[chave] = erros
        if len(erros) < self.LIMITE:
            return 0
        return max(1, -(-int(self.BLOQUEIO - (agora - erros[-1])) // 60))

    def falhou(self, chave: tuple) -> None:
        self._erros.setdefault(chave, []).append(self._relogio())

    def limpar(self, chave: tuple) -> None:
        self._erros.pop(chave, None)
