# school-bag · Conexão Escola-Família, Kenya

*Português: [README.pt-BR.md](README.pt-BR.md)*

**Start here:** read [Day zero](docs/DAY_ZERO.md) before opening the system. Every person in it is fictitious.

A tool for a school to record what teachers observe, put the student's health first, and connect the school, the families and the organisation's health and public-safety professionals. This version is set up for a school in Kayole, Nairobi.

The screens open in English and switch to Portuguese with one click. A teacher can write the report in English, Portuguese or Kiswahili.

![The teacher writes the report; the coordination sees the danger keys and sends the case, signed, to the organisation centre, where it lands in the encrypted database, the agent summarises the numbers and every action goes to the audit trail](docs/demo.gif)

## Premises

The system is built on these premises. The wording of the term and the rules of each school are the organisation's to decide.

- **Registration is the door.** A child joins the project through the organisation's registration, and the family (or the legal guardian, for an orphan) signs the enrolment term up front. The term names each purpose: school record, case follow-up by the organisation and its professionals, family contact by the channel the organisation chose. It can be revoked at any time.
- **One school year at a time.** The term is valid until the end of the school year and is signed again for the next one.
- **The organisation keeps its own records.** The registry book can be printed and kept by hand, or saved on a hard drive or USB drive, with no cloud and no third party. A printed copy is still a child's data: locked cabinet, restricted access, safe disposal.
- **People run the process.** The system keeps the record; registering, checking guardians and following each case need human expertise. Young people who grow up in the project can become its mentors.

## How it works

| Who | Does | Sees |
|---|---|---|
| Teacher (password) | picks the student, marks the language of the report, writes it and signs it with their full name | their own classes only |
| Coordination (password) | opens the queue, approves, sends the case to the organisation's database or to the health professional, prints the document for the Children's Officer | the whole school, the access history, the agent sidebar |
| Organisation administration, data protection and professionals | work in the organisation centre (`centro/`, panel at `/painel`), never in the school app | see "Organisation centre" below |
| Family | receives the invitation to talk | printed document or message, without the list of factors |

## Three levels, health first

The report is free text. A hand-written key engine (`app/chaves.py`, no AI) reads it and returns only the theme of the situation, with the sentence that triggered it.

| Level | Keys | What happens |
|---|---|---|
| immediate | threat, weapon, talk of self-harm, fainting, high fever | the case enters the school's case list on its own, and a bell rings on the coordination's screen while that page is open; the coordination sends it to the centre, and the screen offers the notification by the organisation's channel |
| health | illness, hunger, diarrhoea or vomiting | always priority on the agenda |
| attention | physical conflict, hate speech, dark talk, bullying, isolation, absences and lateness, personal or family problems, substances, company | normal agenda |

- The key describes the situation, never the person.
- The engine reads English and Portuguese, including Kenyan terms (`panga`, `bhang`, `miraa`). A report in Kiswahili triggers no key: it gets a "human reading" label and waits for the coordination. The engine does not guess the language.
- The engine does not understand negation, so the coordination can discard a key that was wrong.
- A false negative is better than a false positive: Minor and Unknown weather warnings light nothing, and the hunger rule only speaks from 3 students up, because a smaller number would point to who it is.

## Notifications

The organisation chooses the channel in the school's `.env` (`CEF_CANAL`): WhatsApp, SMS, e-mail or none. A person always sends the message. With WhatsApp or SMS the screen builds a link with the text ready; with e-mail, a `mailto`; with none (the default), it shows the text to copy. An urgent message says the level and the themes, never the student's name. There is no messaging API in the code. Opening the notification goes to the audit trail. The weekly weather notice goes out the same way. Before choosing a channel hosted outside Kenya for health alerts, see the cross-border transfer note in [docs/DATA_PROTECTION.md](docs/DATA_PROTECTION.md).

## Agents: rules decide, the model only writes

The agents are the project's own and work without any outside AI service. The agent lives in a sidebar in the coordination screen (the "Agents" button, bottom right).

- **Weekly agenda:** open cases by pseudonym, ordered urgent, priority (health always counts as priority) and follow-up, with suggested meeting minutes. The agent never sees the name or the report.
- **Weather alert:** the official KMD alerts that cover the school's location. Without a warning, nothing goes out.
- **Translation of a report:** only with a model on the same machine, so the report never leaves it.

Without a model, the texts come from the rules. With a model, a guard drops any agenda or summary that comes back with a name. The translation is the exception: it receives the full report.

| Provider | Where | Data sent |
|---|---|---|
| none | — | nothing |
| Ollama (`gemma3:4b`) | local, offline, with Ollama's cloud turned off | nothing leaves the machine |
| Compatible | LM Studio or llama.cpp on the same machine | nothing leaves the machine |

A model outside this computer is not accepted: with an external address or a cloud model, the rules write the text and nothing is sent.

## Sea and rain

| Source (public, no key) | What it provides |
|---|---|
| [KMD CAP alerts](https://meteo.go.ke/api/cap/rss.xml) | official warnings; an alert counts only if the school's point falls inside the alert's polygon |
| [Open-Meteo Forecast](https://open-meteo.com/en/docs) | rain, temperature and the weather for each day, at the school's coordinates |
| [Open-Meteo Marine](https://open-meteo.com/en/docs/marine-weather-api) | waves offshore and at the beach in Diani, swell, sea level |

- Moderate → watch; Severe and Extreme → alert. Expired alerts are left out.
- After a heavy-rain alert, the agenda shows a malaria reminder for 60 days.
- Emergency line in the notices: 999 · Kenya Red Cross 1199 (checked on the Kenya Red Cross contact page, 05/12/2026).
- This is the only part that needs the internet. If a source is down, the route answers 503 and the rest keeps working; the weather alert shows the last one read, with its time.

## Dropout model: kept for now, not valid for Kenya

The coordination still sees a dropout risk estimate, from a model trained on the [UCI 697](https://archive.ics.uci.edu/dataset/697) dataset (4,424 students in higher education in Portugal, CC BY 4.0). It is **not** valid for a primary or secondary school in Kenya: it stays in this version as a placeholder, to be replaced once the school has its own data. The model never reads the report or the keys.

## Organisation centre

A separate service for the organisation (`uvicorn centro.main:app --port 8030`), which every school connects to. The administration panel opens at `/painel`; the same API is in Swagger at `/docs`.

- **Roles:** administration (registers and changes), data protection (reads everything, changes nothing), professional (health or public safety: sees only the cases; each case opened goes to the audit trail).
- **Agent · organisation summary:** receives the request, reads numbers only (cases per level and school, pending registrations, terms expired or about to expire, schools that stopped sending) and returns the summary, dated. The rules choose the alerts; a model, if configured, only rewrites the numbers, and any text with a student's name is dropped.

- **Encrypted database** (SQLCipher): without `CEF_CENTRO_CHAVE`, the file cannot be read, and the centre does not start.
- **Declared registry:** staff (administration and data protection), schools (each with its own access key), students with date of birth, guardians with how their authority was checked (signed form, official ID, e-signature or guardianship document), and the enrolment term per purpose, valid until the end of the school year.
- **Cases from the schools,** signed by each school (HMAC-SHA256), over the internet or by USB drive: the same file both ways. An altered file, or one from another school, is refused.
- **Pending registrations:** a case for a child outside the registry, or with an expired term, is listed for the organisation to regularise from its own registration form.
- **Registry book** in JSON or CSV, to print or keep on disk. Every export, login, reading and change goes to the append-only audit trail.
- **First access:** `python -m centro.primeiro_acesso "Name"` creates the first administration account; the password is typed, never shown.

## Data protection

- Passwords are stored only as salted PBKDF2-SHA256 hashes.
- Five wrong passwords in a row lock that user's login for 15 minutes.
- Logging in gives a temporary pass (2 h, in memory). Revoking a professional takes effect at once, even with an open pass.
- A professional never sees the student registry, the queue or the agent.
- Append-only audit trail: SQLite triggers block updating or deleting a row.
- Reports and keys are shown as text, never as page code.
- All names and passwords in the demo are fictitious. `data/escola.db` and `.env` are not committed.

## Run

```bash
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

- Screens: http://127.0.0.1:8000 · API documentation: http://127.0.0.1:8000/docs
- Demo passwords: teacher `escola2026`, coordination `coord2026`. The organisation centre has no demo password: its first administrator is created with `python -m centro.primeiro_acesso`.
- In `.env`, set `CEF_ESCOLA_LAT` and `CEF_ESCOLA_LON` to the school's location.

## Run the school with the centre

The school works on its own: the coordination saves the cases as a file for a USB drive. To connect it to the organisation centre on the same computer, use two terminals in the project folder, both with the virtual environment active.

1. Create the key of the centre's encrypted database and put it in `.env` as `CEF_CENTRO_CHAVE`. Keep a copy outside the computer: without the key, the database cannot be opened.

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

2. Create the first administrator. The password (10 characters or more) is typed and never shown; the account is `F001`.

```bash
python -m centro.primeiro_acesso "Name"
```

3. Terminal 1, the centre. The panel opens at http://127.0.0.1:8030/painel and the API at http://127.0.0.1:8030/docs.

```bash
uvicorn centro.main:app --port 8030
```

4. In the panel, **Schools** → register the school. Its key is shown only once, in a window with the three `.env` lines and a **Copy** button. If the key is lost, **New key** gives the same school a new one, and the old key stops working.
5. In `.env`, fill `CEF_ESCOLA_ID` and `CEF_ESCOLA_CHAVE` with the school's id and key, and `CEF_CENTRO_URL=http://127.0.0.1:8030`.
6. Terminal 2, the school, as in "Run". In Coordination, **Send to the centre** sends the cases; **File for the USB drive** saves the same signed file, which the centre takes in **Schools** → upload.

## Tests

```bash
python -m pytest -q
```

No network and no model: the public sources and the model are replaced by mocked data.

## Project map

The code is written in Portuguese, the language of the original project. This map and the glossary below are the way in.

| Path | What it does |
|---|---|
| `app/main.py` | Entry point of the school: the screens at `/web`, the API at `/v1`, Swagger at `/docs` |
| `web/index.html` | The school's screens: Teacher and Coordination, in English and Portuguese |
| `app/escola.py` | The school's SQLite database: students, teachers, coordination, reports, keys and the audit trail |
| `app/chaves.py` | Key engine, no AI: reads the report and returns only the theme and the sentence that triggered it |
| `app/routers/escola.py` | Teacher and coordination flow: log in, write the report, approve, print |
| `app/routers/ocorrencias.py` | The school's case database: refer a case and notify the organisation |
| `app/corneteiro.py` | The bell for serious cases: which open cases ring now, without the child's name |
| `app/remessa.py`, `app/routers/centro.py` | School side of the link with the centre: builds, signs and sends the cases, or saves the USB-drive file |
| `app/agentes/` | School agents: weekly agenda for the coordination (`coordenacao.py`), weather alert (`cenario.py`, `kmd.py`), the language model that only writes (`modelo.py`) and the guards on what goes in and out (`guarda.py`) |
| `app/clima.py`, `app/routers/clima.py` | Seven-day sea and rain forecast and the official KMD warnings |
| `app/seguranca.py`, `app/sessoes.py` | Password hashes, login lock and temporary passes |
| `app/schemas.py` | API contracts (Pydantic): what goes in and what comes out |
| `app/services.py`, `app/regras.py`, `treinar.py`, `models/` | The dropout model (a placeholder, see above): training, inference, risk levels |
| `app/indicadores.py`, `app/routers/indicadores.py`, `app/routers/predicao.py` | Indicators from the training data, health check and inference routes |
| `centro/main.py` | Entry point of the organisation centre: API and panel |
| `centro/banco.py` | The centre's encrypted database (SQLCipher): registry, cases, registry book, append-only audit trail |
| `centro/remessa.py` | Signature of the packet each school sends (HMAC-SHA256) |
| `centro/agente.py` | The centre's agent: the organisation summary, from numbers only |
| `centro/painel.html` | The administration panel |
| `centro/primeiro_acesso.py` | Creates the first administrator, only on an empty centre |
| `centro/schemas.py` | The centre's API contracts |
| `data/`, `gerar_*.py` | Fictitious demo data and the scripts that generate it; `data/data.csv` is the UCI 697 training set |
| `tests/` | Tests, one file per area |
| `docs/AI_AGENTS.md` | The agents in detail |

**Glossary**

| Portuguese | English |
|---|---|
| `aluno`, `matrícula` | student, enrolment number |
| `professor`, `coordenação` | teacher, coordination |
| `relato`, `registro` | the teacher's report, a saved report |
| `chave`, `gravidade` | key (a theme found in the report), severity |
| `ocorrência`, `caso`, `encaminhar` | case, case, refer |
| `trilha`, `acessos` | audit trail, access history |
| `pauta`, `cenário` | weekly agenda, weather scenario |
| `entidade`, `centro` | the organisation, its centre |
| `remessa` | the signed packet of cases a school sends to the centre |
| `funcionário`, `responsável` | staff member, guardian |
| `consentimento`, `termo de adesão` | consent, enrolment term |
| `livro`, `pendência` | registry book, pending registration |
| `passe`, `senha` | temporary pass, password |

## What still comes from Brazil

The demo students, subjects and school calendar (February to December) come from the Brazilian version of this project. The family letter is in Portuguese. These are the next things to adapt with the school.

## Purpose and the Sustainable Development Goals

school-bag serves two of the United Nations Sustainable Development Goals:

- **SDG 4, Quality Education, target 4.1:** "By 2030, ensure that all girls and boys complete free, equitable and quality primary and secondary education leading to relevant and effective learning outcomes." The system helps a school notice, in time, the child who is about to fall behind or drop out.
- **SDG 16, target 16.2:** "End abuse, exploitation, trafficking and all forms of violence against and torture of children." The system brings a case of danger to the people who protect the child.

## Pilot and policies

- **[Day zero: fictitious data, the path of a name, legal advice](docs/DAY_ZERO.md)**
- [AI agents: what they do, what leaves the computer and what does not](docs/AI_AGENTS.md)
- [Quick start: installation step by step](docs/QUICK_START.md)
- [Pilot plan](docs/PILOT_PLAN.md)
- [Child safeguarding and do-no-harm](docs/CHILD_SAFEGUARDING.md)
- [Data protection](docs/DATA_PROTECTION.md)
- [Operating procedures](docs/OPERATING_PROCEDURES.md)
- [Enrolment term template](docs/CONSENT_TERM_TEMPLATE.md)
- [Content policy](docs/CONTENT_POLICY.md)

## Ownership

school-bag was created by Bruno Duarte da Silveira, who holds the copyright (see [NOTICE](NOTICE)) and maintains the project. Questions and contributions go through this repository's issues.

## License

The code is under the [Apache-2.0](LICENSE) licence: any organisation, school or volunteer may use, copy, change and install it, free of charge, keeping the licence notice. The training set `data/data.csv` ([UCI 697](https://archive.ics.uci.edu/dataset/697)) has its own licence, CC BY 4.0, which asks for credit to the source.
