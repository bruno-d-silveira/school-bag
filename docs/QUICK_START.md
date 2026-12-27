# Quick start · install school-bag

*For Windows, on one computer, to try the system. Português: [INICIO_RAPIDO.pt-BR.md](INICIO_RAPIDO.pt-BR.md)*

To see what the system does before installing, watch the [demonstration](demo.gif): the teacher writes, the coordination sends the case, and the case arrives at the organisation centre.

**Before you start, read [Day zero](DAY_ZERO.md).** Every person in this trial is fictitious. Do not type real names or real stories.

## What you need

- A computer with Windows and internet (internet is needed only for the installation).
- **Python 3.13** from [python.org](https://www.python.org/downloads/). During installation, tick **"Add python.exe to PATH"**.

## 1. Download

1. On the [project page](https://github.com/bruno-d-silveira/school-bag), click **Code → Download ZIP**.
2. Unzip it, for example to `C:\school-bag`.
3. Open the folder, click the address bar, type `powershell` and press Enter. A blue window opens in the folder. All the commands below are typed there.

## 2. Install (once)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
```

The second command takes a few minutes.

## 3. Create the keys (once)

Run this command twice. Each time it shows a different long code:

```powershell
.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Open the settings file:

```powershell
notepad .env
```

- Paste the first code after `CEF_CENTRO_CHAVE=` (the key of the encrypted database).
- Paste the second code after `CEF_SEGREDO_PSEUDONIMO=`.
- Save and close.

**Keep a copy of the first code outside the computer.** Without it, the organisation's database can never be opened again.

## 4. Create the first administrator (once)

```powershell
.venv\Scripts\python -m centro.primeiro_acesso "Your name"
```

Type a password of 10 characters or more, twice. It does not appear on the screen. Your account is **F001**.

## 5. Start the organisation centre

```powershell
.venv\Scripts\python -m uvicorn centro.main:app --port 8030
```

Leave this window open. In the browser, open **http://127.0.0.1:8030/painel** and log in as F001.

## 6. Connect the school (once)

1. In the panel, go to **Schools** and register the school.
2. A window shows three lines and a **Copy** button. The key appears only once.
3. Open `notepad .env` again, replace the three empty lines `CEF_ESCOLA_ID=`, `CEF_ESCOLA_CHAVE=` and `CEF_CENTRO_URL=` with the copied ones, save and close.

## 7. Start the school

Open a second PowerShell window in the same folder (step 1.3) and run:

```powershell
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

In the browser, open **http://127.0.0.1:8000**.

- Teacher password: `escola2026`
- Coordination: `C001`, password `coord2026`

These are fictitious accounts with fictitious students, for the trial only.

## Every day after that

Open the two windows in the folder and run only the commands of steps 5 and 7.

## If something goes wrong

| Message | What to do |
|---|---|
| `py` is not recognized | Install Python 3.13 again and tick "Add python.exe to PATH". |
| The centre does not start and mentions `CEF_CENTRO_CHAVE` | The key in `.env` is empty or was changed. Paste the saved copy back. |
| "Send to the centre" gives an error | The centre window (step 5) must be open, and the three lines of step 6 must be in `.env`. Restart the school window after changing `.env`. |
