"""Cria a primeira pessoa da administração. Só funciona com o centro vazio.

Rodar no computador da entidade (a senha é digitada, não aparece na tela nem fica no histórico):
    python -m centro.primeiro_acesso "Nome da pessoa"
"""
import sys
from getpass import getpass

from centro.banco import Centro
from centro.main import abrir_centro


def criar(centro: Centro, nome: str, senha: str) -> dict:
    centro.preparar()
    if centro.ha_funcionarios():
        raise SystemExit("O centro já tem funcionários: a próxima pessoa é cadastrada pela administração, na API.")
    if len(senha) < 10:
        raise SystemExit("Senha com menos de 10 caracteres.")
    return centro.novo_funcionario(nome, "administracao", senha, por="primeiro_acesso")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit('Uso: python -m centro.primeiro_acesso "Nome da pessoa"')
    senha = getpass("Senha (10 ou mais caracteres): ")
    if senha != getpass("De novo: "):
        raise SystemExit("As duas senhas não batem.")
    pessoa = criar(abrir_centro(), sys.argv[1], senha)
    print(f"Pronto: {pessoa['id']} ({pessoa['nome']}), administração.")
