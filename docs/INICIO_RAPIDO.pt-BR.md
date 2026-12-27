# Início rápido · instalar o school-bag

*Para Windows, num computador só, para testar o sistema. English: [QUICK_START.md](QUICK_START.md)*

Para ver o que o sistema faz antes de instalar, veja a [demonstração](demo.gif): o professor escreve, a coordenação manda o caso, e o caso chega ao centro da entidade.

**Antes de começar, leia o [Dia zero](DIA_ZERO.pt-BR.md).** Toda pessoa neste teste é fictícia. Não digite nomes nem histórias reais.

## O que precisa

- Um computador com Windows e internet (a internet só é necessária na instalação).
- **Python 3.13**, de [python.org](https://www.python.org/downloads/). Na instalação, marque **"Add python.exe to PATH"**.

## 1. Baixar

1. Na [página do projeto](https://github.com/bruno-d-silveira/school-bag), clique em **Code → Download ZIP**.
2. Descompacte, por exemplo em `C:\school-bag`.
3. Abra a pasta, clique na barra de endereço, digite `powershell` e aperte Enter. Abre uma janela azul na pasta. Todos os comandos abaixo são digitados ali.

## 2. Instalar (uma vez)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
```

O segundo comando leva alguns minutos.

## 3. Criar as chaves (uma vez)

Rode este comando duas vezes. Cada vez ele mostra um código longo diferente:

```powershell
.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Abra o arquivo de configuração:

```powershell
notepad .env
```

- Cole o primeiro código depois de `CEF_CENTRO_CHAVE=` (a chave do banco cifrado).
- Cole o segundo código depois de `CEF_SEGREDO_PSEUDONIMO=`.
- Salve e feche.

**Guarde uma cópia do primeiro código fora do computador.** Sem ele, o banco da entidade nunca mais abre.

## 4. Criar o primeiro administrador (uma vez)

```powershell
.venv\Scripts\python -m centro.primeiro_acesso "Seu nome"
```

Digite uma senha de 10 caracteres ou mais, duas vezes. Ela não aparece na tela. A sua conta é **F001**.

## 5. Ligar o centro da entidade

```powershell
.venv\Scripts\python -m uvicorn centro.main:app --port 8030
```

Deixe esta janela aberta. No navegador, abra **http://127.0.0.1:8030/painel** e entre como F001.

## 6. Conectar a escola (uma vez)

1. No painel, vá em **Schools** e registre a escola.
2. Uma janela mostra três linhas e um botão **Copy**. A chave aparece uma vez só.
3. Abra de novo `notepad .env`, troque as três linhas vazias `CEF_ESCOLA_ID=`, `CEF_ESCOLA_CHAVE=` e `CEF_CENTRO_URL=` pelas copiadas, salve e feche.

## 7. Ligar a escola

Abra uma segunda janela de PowerShell na mesma pasta (passo 1.3) e rode:

```powershell
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

No navegador, abra **http://127.0.0.1:8000**.

- Senha do professor: `escola2026`
- Coordenação: `C001`, senha `coord2026`

São contas fictícias, com alunos fictícios, só para o teste.

## Nos dias seguintes

Abra as duas janelas na pasta e rode só os comandos dos passos 5 e 7.

## Se algo der errado

| Mensagem | O que fazer |
|---|---|
| `py` não é reconhecido | Instale o Python 3.13 de novo e marque "Add python.exe to PATH". |
| O centro não sobe e fala de `CEF_CENTRO_CHAVE` | A chave no `.env` está vazia ou foi mudada. Cole de volta a cópia guardada. |
| "Send to the centre" dá erro | A janela do centro (passo 5) precisa estar aberta, e as três linhas do passo 6 precisam estar no `.env`. Reinicie a janela da escola depois de mudar o `.env`. |
