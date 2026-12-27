# Day zero · read this before opening the system

*Draft for the organisation. Português: [DIA_ZERO.pt-BR.md](DIA_ZERO.pt-BR.md)*

This page answers four questions before anyone types anything: is the data real, where does a name go, when does legal advice come in, and who is told in a serious case.

## 1. Today, every person in the system is fictitious

- The students, guardians, teachers, reports and passwords that come with the project are invented. The guardians' e-mails end in `example.com`, a domain reserved for examples.
- **Do not type a real name, phone, e-mail or story, not even as a test.** The software cannot tell a real name from an invented one. This rule depends on people.
- Do not send the demo messages to anyone outside the session.
- Real data starts only after the organisation approves it in writing, with legal advice (part 3).

If a real name is typed by mistake, tell the person responsible for data protection, stop both windows, and erase the trial (end of part 2).

## 2. Where a name goes, and what trace it leaves

With real data, the answer is yes: **a child's name does pass through the system**, because the professional has to know who needs help. This is the path, as the code works today:

| Step | Does it carry the child's name? | What trace stays |
|---|---|---|
| Teacher's report | Yes, and whatever the teacher writes, including other people's names | School database, **not encrypted** by the software |
| Alert to the organisation | No. Only the level and the themes, which may be health data | The audit trail records that it was opened. If a channel is used, the message also stays with that service |
| Case sent to the centre by internet | Yes: name, class, teacher and the full report | Encrypted centre database |
| Case on a USB drive | Yes, the same content | A `.json` file, signed but **not encrypted**: anyone who opens it can read it. A copy also stays in the browser's downloads folder |
| Invitation to the family | Yes: name and class, never the report | The paper, or the e-mail in the services of who sends and who receives |
| Registry book (JSON or CSV) | Yes | A file that is not encrypted |
| Audit trail | The student's code, not the name. It names the staff member (school) or their code (centre) | Permanent: the software does not allow lines to be changed or deleted |

**AI agents.** No model is configured by default, and the system works without one. If the organisation chooses to configure one:

| Agent | Does the model receive the child's name? |
|---|---|
| Weekly agenda | No. It receives a pseudonym, the themes, the level and dates. A pseudonym is not anonymous: whoever holds the school's secret can find the child |
| Centre summary | No. It receives numbers and the names of the schools |
| Weather alert | No. Nothing about students |
| Report translation | **Yes. It receives the full report, with any name in it.** The software refuses it unless the model is on the same computer. What the software cannot check is in [AI_AGENTS.md](AI_AGENTS.md) |

**If the administration installs an AI agent on the computer**, with its own tools to open files, the locks of this system do not apply to it. It could read the school's database, which is not encrypted. See [AI_AGENTS.md](AI_AGENTS.md), "What leaves the computer, and what does not".

**Who can open a name.** Teacher: own classes. Coordination: the whole school. In the centre, administration and data protection: everything. Professional: the cases of all schools. A person without a role sees no student. The centre also accepts a case for a child who has no signed term, shows it to these same people, and lists it as pending.

**What the organisation can choose**

- No model, no channel and only paper: the first two are how the system arrives. The e-mail button for the family still appears on the screen; not using it is a rule for people.
- Translation: keep it off, or use a model on the same computer.
- Cases: by internet or by USB drive.

**To erase the trial:** close both windows and delete `data/escola.db`, `data/centro.db`, the downloaded `remessa-*.json` and `livro-de-registro-*.csv` files, and the printed pages. Messages already sent have to be erased where they were received.

## 3. Legal advice comes before real data, not after

The author of the software is not a lawyer, and these documents are not legal advice. The adviser is chosen by the organisation, works for the organisation, and can say no.

**When.** Now, during the trial. Our reading of the law, for the adviser to confirm:

- Processing data relating to children requires a Data Protection Impact Assessment (General Regulations 2021, regulation 49(1)(e)).
- The assessment report is submitted **sixty days before** the processing starts (Data Protection Act 2019, section 31(5)). If the Commissioner does not reply within sixty days of submission, it is taken as approved (regulation 52(3)).

So real data cannot start in the same week as the decision.

**How, step by step**

1. The organisation names one person to follow this matter.
2. It chooses an advocate. If it does not have one, the [Pro Bono Institute of Kenya](https://www.vancecenter.org/?p=5890) connects civil society organisations with advocates who volunteer.
3. It checks that the advocate has a current practising certificate, on the [Law Society of Kenya portal](https://online.lsk.or.ke/), as the [Judiciary](https://judiciary.go.ke/advocates/) advises.
4. It gives the adviser this page, [DATA_PROTECTION.md](DATA_PROTECTION.md), [CHILD_SAFEGUARDING.md](CHILD_SAFEGUARDING.md) and the [enrolment term](CONSENT_TERM_TEMPLATE.md), and shows the system with the fictitious data. The adviser does not need any real child's data for this.
5. It asks for the answers below in writing.
6. It prepares the impact assessment with the adviser and submits it. The organisation may also ask the Data Commissioner's office for advice on the risks and measures (regulation 52(1)).
7. It decides in writing: go ahead, change something first, or do not go ahead.

**Questions for the adviser**

1. Who answers for the data: the organisation, the school, or both? Who has to register with the ODPC?
2. Can a teacher record a report, and can the centre receive it, before the guardian signs the term? In which cases does section 33(4) apply?
3. When the danger may be at home, who is told, and who is not?
4. May a name go by e-mail? Which channel may carry a health alert, if its servers are outside Kenya?
5. May an AI model be used at all? With a pseudonym? For translation, on the same computer?
6. How long is each record kept? How does the family's right to erasure work with an audit trail that cannot be deleted?
7. What about other people named in a report: another child, a relative, a neighbour?
8. Is the enrolment term clear, and in which languages?
9. Does the organisation need a data protection officer (section 24)?

**Until these answers are in writing, the system stays with fictitious data.**

## 4. In a serious case, who is told?

**The software does not call anyone.** It marks the report and rings a bell on the coordination's screen. The bell rings only if that page is open, someone is signed in (each sign-in lasts two hours) and the computer's sound is on. It sends no message by itself, and the centre has no bell. **It is not an emergency service.** People tell people, and the record comes after.

A serious case here means a threat, a weapon, talk of self-harm, fainting or a high fever.

| Moment | What the person does | What the software does |
|---|---|---|
| 1. Now | Whoever is with the child stays with the child, calls for help, and tells the reference person by voice or phone | Nothing yet |
| 2. Next | The teacher writes the report | Marks the report as imminent danger, puts it at the top of the coordination's queue and rings the bell, without the name. The teacher's screen only says that the report was sent |
| 3. The coordination hears the bell | Opens the case, presses **I have it**, sends the alert to the reference person, and the case to the centre | Opening the case stops the bell. If nobody takes charge, forwards or reviews it, the bell comes back in two minutes, longer, and the screen says to call the reference person or the substitute. **I have it** keeps the bell quiet and records who took charge. The notice stays until the case is forwarded, reviewed, or received by the centre. Prepares the alert, without the name. A person chooses who receives it and presses send |
| 4. The professional opens the centre | Reads the case and takes care of the child | Shows immediate cases first. It records who opened the case, but not who took charge of it or how it ended |

The marking can fail. It looks for words in English and Portuguese. A report in Kiswahili, or one that describes the danger in other words, is **not** marked, and the bell does not ring. This is why step 1 never waits for the system.

**Before real data, the organisation fills in this table.** Without a name and a substitute in every line, the system does not receive real data.

| Role | What this person does | Name and phone | Substitute |
|---|---|---|---|
| Reference person for serious cases | Receives the call, decides who acts, and confirms that someone took charge | [ ] | [ ] |
| Mental health or health professional | Gives psychological support or health care, or refers the child | [ ] | [ ] |
| Child protection | Contacts the Children's Officer or the police when needed | [ ] | [ ] |
| Organisation administration | Provides transport, people and resources; does not decide on care | [ ] | [ ] |
| Technical support | Keeps the system working; does not need to read the cases, and does not decide on care | [ ] | [ ] |

- If the reference person does not answer in [minutes], call the substitute.
- At night, at weekends and in the holidays, call: [name and phone].
- Nearest hospital: [ ]. Police: [ ]. Children's Officer: [ ].
- Child helpline in Kenya: 116, free and 24 hours, according to [UNICEF](https://www.unicef.org/kenya/stories/call-help-open-line-protecting-children) (2021). The organisation confirms the number before writing it on the wall.
- If the danger may be at home, or the person suspected works at the school or in the organisation, that person is not told. Call: [name and phone].

In the trial, practise this with an invented case, and measure the time until someone says "I have it".

*Sources read on 26/12/2026: [Data Protection Act, 2019](https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf) and [Data Protection (General) Regulations, 2021](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-GENERAL-REGULATIONS-2021-1.pdf), as published by the ODPC. The adviser confirms whether they have been amended.*
