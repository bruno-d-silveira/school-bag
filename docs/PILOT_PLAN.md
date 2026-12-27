# Pilot plan · school-bag

*Draft for discussion with the organisation. Português: [PLANO_DO_PILOTO.pt-BR.md](PLANO_DO_PILOTO.pt-BR.md)*

This plan proposes a small pilot that lets the organisation assess whether school-bag suits its programmes and schools before any wider use. Every number in brackets is a proposal for the organisation to confirm or change.

## 1. What the pilot answers

1. Do teachers and coordinators find the workflow useful and clear in their daily routine?
2. Does the case reach the right person at the organisation in time, with the right level (immediate, health, attention)?
3. What has to change before the system can hold real data about children: wording, languages, roles, procedures, equipment?

## 2. Two phases, real data only after approval

| Phase | Data | Who | When it ends |
|---|---|---|---|
| **1. Trial with fictitious data** | Only the fictitious students, teachers and reports that the project generates (`gerar_*_ficticios.py`). No real child, family or staff data. | Staff of [one] school and of the organisation | After [one] working session and a written round of feedback |
| **2. Supervised use with real data** | Real data, under the signed enrolment term | The same school, in a limited period chosen by the organisation | Only starts after the organisation approves in writing the checklist in section 6 |

Phase 1 can start as soon as the organisation chooses the school and the participants. It needs no consent form, because no real person's data enters the system.

## 3. Participants (phase 1)

| Role | Proposed number | Uses |
|---|---|---|
| Teachers | [2 to 4] | school app: write and sign reports |
| School coordination | [1 to 2] | school app: queue, approval, sending the case |
| Organisation administration | [1] | centre: schools, registry, cases |
| Organisation data protection | [1] | centre: reads everything, changes nothing |
| Health or child-protection professional | [1] | centre: sees only the cases |

Up to [10] adults in total. The pilot is small on purpose, as a small pilot should be: few people, one school, so that every problem is seen and fixed before the system grows. Students do not use the system.

## 4. Session agenda (phase 1)

| Step | Time | What happens |
|---|---|---|
| 1 | [30 min] | Presentation: what the system does and what it never does ([CHILD_SAFEGUARDING.md](CHILD_SAFEGUARDING.md)) |
| 2 | [30 min] | The organisation's administration creates the school in the centre and connects it |
| 3 | [60 min] | Teachers write fictitious reports, in English and in Kiswahili; the coordination works the queue |
| 4 | [30 min] | Cases go to the centre, by internet and by USB drive; the professional opens them; the audit trail is checked |
| 5 | [30 min] | Feedback round, using the questions in section 7 |

## 5. Equipment

- One computer for the organisation centre and one for the school (the same computer works for the trial).
- Windows, macOS or Linux with Python 3.13; installation follows the README, "Run the school with the centre".
- Internet is optional: cases can travel by USB drive.
- A person from the project can join the session, in person or by video call, to help with installation.

## 6. Checklist before phase 2 (real data)

The organisation decides each item. Nothing here is decided by the software.

- [ ] Registration of the organisation (and, if required, of each school) with the Office of the Data Protection Commissioner (ODPC). The ODPC Guidance Note for the Education Sector (December 2023) says educational institutions are subject to mandatory registration regardless of their size.
- [ ] Legal advice obtained in writing, following [DAY_ZERO.md](DAY_ZERO.md), part 3.
- [ ] Data Protection Impact Assessment completed, and its report submitted sixty days before processing. See [DATA_PROTECTION.md](DATA_PROTECTION.md), section 5.
- [ ] Enrolment term approved by the organisation, translated where needed, and signed by each parent or guardian ([CONSENT_TERM_TEMPLATE.md](CONSENT_TERM_TEMPLATE.md)).
- [ ] Child safeguarding policy of the organisation linked to the system's procedures ([CHILD_SAFEGUARDING.md](CHILD_SAFEGUARDING.md)).
- [ ] Operating procedures assigned to named people ([OPERATING_PROCEDURES.md](OPERATING_PROCEDURES.md)).
- [ ] The open technical items in [DATA_PROTECTION.md](DATA_PROTECTION.md), section 7, resolved or accepted in writing.
- [ ] The items in the README section "What still comes from Brazil" adapted with the school (calendar, subjects, family letter).

## 7. Feedback questions

1. Which step took the longest, and why?
2. Was any word on the screens unclear or wrong for a Kenyan school?
3. Did any level (immediate, health, attention) feel wrong for a fictitious report? Which one?
4. What would the school need that the system does not do?
5. What does the system do that the school would rather it did not do?
6. Who in the school and in the organisation would own each procedure?

## 8. After the pilot: growing step by step

- **From one school to the programme.** The organisation's website says it supports more than 230 children each year with schooling. The system is built to grow to all of them and to more schools: each school connects to the same organisation centre with its own key. It grows one step at a time, only after the step before has been reviewed.
- **Adjusting the code with each step.** The feedback of each step adjusts the system: the danger keys, the words on the screens, the languages, the roles. What the pilot teaches is written into the code before the next step.
- **The dropout model today.** The risk estimate the coordination sees is trained on a public dataset from a higher-education institution in Portugal: [UCI 697](https://archive.ics.uci.edu/dataset/697), 4,424 higher-education students, CC BY 4.0. It is a placeholder. It is not valid for a primary or secondary school in Kenya, and it never reads the report or the keys.
- **The Kenyan project as the base of the future.** As the programme grows, its own records can replace the Portuguese base: a model trained on the reality of Kenyan schools. With the organisation's approval, and only with anonymised and aggregated data, as Kenyan law allows and the families have agreed to, these results may later serve as a base for studies by other organisations working with children. This use would be a new purpose, added to the enrolment term only if the organisation decides so.

## 9. What the project provides

- The code, under the Apache-2.0 licence, free of charge.
- Help with installation and with adapting screens and keys after the feedback, as agreed with the organisation.
- These documents, which the organisation may change to fit its own policies.
