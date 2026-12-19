# AI agents: first complete version

*Português: [AGENTES_IA.pt-BR.md](AGENTES_IA.pt-BR.md)*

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

## 1. Practical applications

- **Weekly coordination agenda.** Urgent: threat, weapon, talk of self-harm, fainting, high fever. Priority: health keys (illness, hunger, diarrhoea or vomiting) always, or 3 or more open keys, or 2 different themes. Follow up: the rest. Each case gets suggested meeting minutes.
- **School notices in the agenda.** Hunger in 3 or more students at once (fewer would point to who they are); a malaria reminder for 60 days after a heavy-rain alert; reports in Swahili waiting for a human reader.
- **Weather alert.** A KMD alert of *Moderate* or higher for today or the next 2 days, covering the school's point, becomes one notice for every teacher, with emergency numbers (999 · Kenya Red Cross 1199). With no alert, nothing goes out. If KMD is down, the screen shows the last alert read, with its time.
- **Translation.** English, Portuguese and Swahili, only with a local model, because a report carries the child's name.
- **Organisation database.** Immediate cases enter on their own; the coordination sends the rest. The coordination sends them to the organisation centre, signed; there the administration and the professionals it registers see the cases, and every visit goes to the audit trail.

## 2. Deployment requirements

- **Software:** Python 3.13, `pip install -r requirements.txt`, no other service. SQLite file database.
- **Hardware:** any computer for rules-only mode. For a local model, 8 GB of RAM and no graphics card: `ollama pull gemma3:4b`.
- **Internet:** only for the sea-and-rain panel and the weather alert. Everything else works offline.
- **Choosing the model ("paste your API"):** in `.env`, `CEF_LLM_PROVEDOR` = `nenhum` (rules), `ollama` (local), `compativel` (any OpenAI-format service: LM Studio or llama.cpp on the same machine, or a cloud service such as Moonshot/Kimi or OpenRouter, with its address, key and model) or `groq` (cloud, free tier). Switching is a configuration change, not a code change.
- **For a real deployment:** HTTPS in front of the app (for example a local reverse proxy), disk encryption on the machine, encrypted backups, and a stable `CEF_SEGREDO_PSEUDONIMO`.
- **Kenya, Data Protection Act 2019** (from a law-firm summary; the official site was unreachable when checked, on 06/12/2026): an educational institution and an NGO must register with the ODPC regardless of size; health and family details are sensitive personal data; sensitive data leaves Kenya only with consent; a breach is reported to the ODPC within 72 hours. Choosing a cloud model is therefore the organisation's decision, as the party responsible for the data.

## 3. Sustainability

- **Cost:** zero in rules-only mode and with a local model. Paid or free cloud services are optional.
- **No lock-in:** any OpenAI-format provider plugs in through `.env`; the decision logic is plain Python with no model inside it.
- **Graceful failure:** a model that is down, slow (30 s limit) or out of quota does not stop the agent: the rules write the text, and the screen says so ("Text written by: rules").
- **Tested:** 140 automated tests run without internet or a model.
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
| 3. Clear ownership | an explicit ownership statement is still missing |
| 4. Platform independence | every model is optional; rules-only and local models are open alternatives |
| 5. Documentation | README, this document, OpenAPI at `/docs` |
| 6. Data extraction | all data through the JSON API |
| 7. Privacy and applicable law | fictitious data only; a real deployment needs ODPC registration and a privacy policy under Kenya's Data Protection Act 2019 |
| 8. Standards | OpenAPI, CAP alerts, WMO weather codes |
| 9. Do no harm | pseudonyms, no names to the model, output guard against names, human approval; a code of conduct is still missing |
