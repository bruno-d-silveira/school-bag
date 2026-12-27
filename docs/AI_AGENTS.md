# AI agents: first complete version

*Português: [AGENTES_IA.pt-BR.md](AGENTES_IA.pt-BR.md)*

**These agents are the project's own.** They are written in this code, run on the school's and the organisation's computers, and work without any outside AI service. They send no data about children, reports or staff out of the computer. An outside AI agent only comes in if the organisation decides to install one; the project does not install it, and that decision has its own rules, in "What leaves the computer, and what does not".

The school flow works without any agent: the teacher writes a report, the key engine reads it, the coordination reviews it and sends the case to the organisation. The agents only carry information through that flow. Each one does three things and nothing more:

- **A · receive** a request;
- **B · read or fetch** only what it needs;
- **C · return** an answer, dated.

**Rules decide; the language model only writes.** With no model at all, every agent still works and the text comes from the rules.

| Agent | A · receives | B · reads or fetches | C · returns | Never sees |
|---|---|---|---|---|
| Weekly agenda | a request from the coordination | open keys from the key bank, by **pseudonym** | cases in order (urgent, priority, follow up), meeting minutes, school notices, the referral list | name, class, guardian contact, the report, the sentence that triggered the key |
| Weather alert | a request from a teacher or the coordination | official KMD alerts that cover the school's point | the notice for all teachers, or nothing | anything about students |
| Report translation | a request from the coordination | one report | the translation | — (only with a model on the same machine) |

## What leaves the computer, and what does not

**The system does not need any AI agent.** Reports, keys, the queue, the bell, the cases, the audit trail and the printed documents are plain code and a database on the school's computer. The "agents" above are part of this code. No model is installed or configured by the project.

**Without a model (how it arrives):**

| What leaves the school's computer | When | What it carries |
|---|---|---|
| Weather request (Open-Meteo) | when the coordination or the alert asks for the forecast | the school's coordinates; nothing about people |
| Weather alerts (KMD) | when the alert is requested | nothing; it only reads a public page |
| Case sent to the organisation's centre | only when the coordination presses the button, or carries the USB file | name, class, teacher and the full report |
| Alert to the organisation, invitation to the family | only when a person sends it | see [DAY_ZERO.md](DAY_ZERO.md), part 2 |

Nothing else leaves by the software's own action.

**What changes if the organisation configures a model for the texts.** Only a model on the same computer is accepted, so nothing more leaves:

| Function | What the local model receives |
|---|---|
| Weekly agenda | pseudonym, themes, level and dates; no name, no report |
| Weather notice | the public alert |
| Centre summary | numbers and the names of the schools |
| Report translation | the full report, with the name |

**The limit of this model.** It receives a text and returns a text. The software gives it no tools: it cannot search for context, open files, read the database, use the internet through the system, or send a message. It sees only what is in the table above, and its text goes to the screen for a person to read.

**How a model outside is refused.** A model is used only when all of this is true. Otherwise nothing is sent: the rules write the texts, and the translation answers with an error:

1. the address of the model is this same computer (`localhost`, `127.0.0.1` or `::1`);
2. the name of the model does not end in `cloud`. Ollama has models that keep the local address but [run on its own servers](https://docs.ollama.com/cloud);
3. the request always goes straight to that address, without the computer's proxy.

**What the software cannot check.** It cannot see what another program does with the text after receiving it. A program installed on this computer could pass it on, or a cloud model could have been renamed. So whoever installs a local model has to: turn off Ollama's cloud (`OLLAMA_NO_CLOUD=1`, [Ollama FAQ](https://docs.ollama.com/faq)), unplug the internet, and confirm that the translation still works.

**A different case: an AI agent installed on the computer by the administration.** This means an assistant with its own tools, such as a coding or desktop assistant, that opens files, searches for context and calls services. It is **not** part of this system, and none of the locks above apply to it. The school's database is not encrypted, so such an agent, if it has access to the folder, can read names and reports and send them to the company that runs its model. The same is true for the USB file, exports and printed PDFs.

Before real data, the rule we suggest to the organisation:

- no AI agent with access to files on the computers that hold `data/escola.db`, `data/centro.db` or the USB files;
- if an agent is needed for other work, use another computer, or another Windows account without access to these folders;
- never paste a report into a chat;
- any new agent is approved first by the data protection role, with the legal adviser, and written down: what it reads, where it sends, and who answers for it.

## 1. Practical applications

- **Weekly coordination agenda.** Urgent: threat, weapon, talk of self-harm, fainting, high fever. Priority: health keys (illness, hunger, diarrhoea or vomiting) always, or 3 or more open keys, or 2 different themes. Follow up: the rest. Each case gets suggested meeting minutes.
- **School notices in the agenda.** Hunger in 3 or more students at once (fewer would point to who they are); a malaria reminder for 60 days after a heavy-rain alert; reports in Swahili waiting for a human reader.
- **Weather alert.** A KMD alert of *Moderate* or higher for today or the next 2 days, covering the school's point, becomes one notice for every teacher, with emergency numbers (999 · Kenya Red Cross 1199). With no alert, nothing goes out. If KMD is down, the screen shows the last alert read, with its time.
- **Translation.** English, Portuguese and Swahili, only with a local model, because a report carries the child's name.
- **Organisation database.** Immediate cases enter the school's case list on their own; the coordination adds the rest. No case reaches the organisation centre by itself: the coordination sends them, signed; there the administration and the professionals it registers see the cases, and every visit goes to the audit trail.

## 2. Deployment requirements

- **Software:** Python 3.13, `pip install -r requirements.txt`, no other service. SQLite file database.
- **Hardware:** any computer for rules-only mode. For a local model, 8 GB of RAM and no graphics card: `ollama pull gemma3:4b`.
- **Internet:** only for the sea-and-rain panel and the weather alert. Everything else works offline.
- **Choosing the model:** in `.env`, `CEF_LLM_PROVEDOR` = `nenhum` (rules), `ollama` (local) or `compativel` (LM Studio or llama.cpp on the same machine). Switching is a configuration change, not a code change.
- **For a real deployment:** HTTPS in front of the app (for example a local reverse proxy), disk encryption on the machine, encrypted backups, and a stable `CEF_SEGREDO_PSEUDONIMO`.
- **Kenya, Data Protection Act 2019** ([official text](https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf), read on 27/12/2026): health status and family details are sensitive personal data (section 2); sensitive data leaves Kenya only with consent and confirmation of appropriate safeguards (section 49(1)); a breach with a real risk of harm is reported to the ODPC within 72 hours of becoming aware of it (section 43). An educational institution must register with the ODPC regardless of size (ODPC guidance, in [DATA_PROTECTION.md](DATA_PROTECTION.md), section 2); the adviser confirms who else must register ([DAY_ZERO.md](DAY_ZERO.md), part 3). This is why the software does not accept a cloud model.

## 3. Sustainability

- **Cost:** zero in rules-only mode and with a local model.
- **No lock-in:** any local program with the same chat format (OpenAI's) plugs in through `.env`; the decision logic is plain Python with no model inside it.
- **Graceful failure:** a model that is down or slow (30 s limit) does not stop the agent: the rules write the text, and the screen says so ("Text written by: rules").
- **Tested:** 163 automated tests run without internet or a model.
- **Open:** Apache-2.0 licence.

## 4. Use in a community setting

- **Local first:** each school runs on its own computer; with no internet, the school keeps working.
- **Human in the loop:** agents do not contact families, do not diagnose and describe situations, never people. A person presses *send* on every message, whatever the channel. The coordination approves reports and can discard a key the engine got wrong.
- **Roles:** teacher (own classes), coordination (the whole school). In the organisation centre: administration (everything), data protection (reads everything, changes nothing), professional (cases only; access can be revoked at once).
- **Everything dated:** who opened what, and when, in an append-only audit trail; five wrong passwords lock that login for 15 minutes.
- **Language:** screens in English and Portuguese; reports in English, Portuguese or Swahili.

## Known limits

- The key engine reads English and Portuguese, not Swahili, and does not understand negation ("did not hit anyone" still triggers *physical conflict*).
- Demo students, subjects, calendar and the family letter still come from the Brazilian version.
- The dropout-risk model was trained on Portuguese higher-education data (UCI 697). It stays as a placeholder until the school has its own data; it never reads the report or the keys.

## Digital Public Goods Standard: where this stands

| Indicator | State |
|---|---|
| 1. SDG relevance | candidates: SDG 4 (4.1, 4.a), 16.2 (violence against children), 11.5/13.1 (disaster resilience) |
| 2. Open licence | Apache-2.0 |
| 3. Clear ownership | stated in the README ("Ownership") and in [NOTICE](../NOTICE) |
| 4. Platform independence | every model is optional; rules-only and local models are open alternatives |
| 5. Documentation | README, this document, OpenAPI at `/docs` |
| 6. Data extraction | all data through the JSON API |
| 7. Privacy and applicable law | fictitious data only; a real deployment needs ODPC registration and a privacy policy under Kenya's Data Protection Act 2019 |
| 8. Standards | OpenAPI, CAP alerts, WMO weather codes |
| 9. Do no harm | pseudonyms, no names to the model except in the optional translation, output guard against names, human approval; a code of conduct is still missing |
