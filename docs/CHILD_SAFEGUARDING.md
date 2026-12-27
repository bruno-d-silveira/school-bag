# Child safeguarding and do-no-harm · school-bag

*Draft for the organisation to adopt, change or join to its own child protection policy. Português: [PROTECAO_DA_CRIANCA.pt-BR.md](PROTECAO_DA_CRIANCA.pt-BR.md)*

school-bag exists for one purpose: to help a school notice when a child needs care and to bring that case, in time, to the people at the organisation who can help. This document states how the system serves that purpose and what it must never be used for.

## 1. Principles

1. **The best interests of the child come first.** This is the first principle in the ODPC Guidance Note for Processing Children's Data (2025), section 9.1, and the system follows it.
2. **People decide; the system records.** Hand-written rules flag the theme of a report (immediate, health, attention). A teacher writes, the coordination approves or discards, a professional acts. No decision about a child is taken by the software.
3. **The least data that does the job.** The system keeps what a case needs and no more.
4. **A false negative is better than a false positive.** When in doubt, the system lights nothing and leaves the reading to a person, so that no child is labelled by mistake.

## 2. What the system does

- Lets a teacher record what they observe, in English, Kiswahili or Portuguese, signed with their full name.
- Shows the coordination the theme of the situation and the sentence that triggered it. A key describes the situation, never the person.
- Sends the case, signed by the school, to the organisation's encrypted database, by internet or USB drive.
- Lets the organisation's health or child-protection professionals see the cases, and only the cases.
- Prints the document for the Children's Officer, which the coordination can edit before printing.
- Writes every login, reading, export and change to an audit trail that cannot be edited or deleted.

## 3. What the system never does

- **Children do not use it.** There is no student login and no screen for students.
- **No photos, video, voice, fingerprints or face recognition.** The code has none of these.
- **No tracking of children.** The only location in the system is the school's, used for the weather notice.
- **No automated decisions about a child.** Rules flag a theme; a person decides.
- **No names in notifications.** Messages carry the level and the themes, never the student's name.
- **No names to AI models, with one exception.** The agenda and the centre summary do not send names, and any text that comes back with a student's name is dropped. The exception is the translation of a report, which is optional and receives the full report ([DAY_ZERO.md](DAY_ZERO.md), part 2). No model is configured by default, and the rules work alone.
- **No sale, sharing or advertising.** The data belongs to the organisation and stays with it.
- **No use for surveillance, policing beyond child protection, or military purposes.** The organisation commits not to use the system, or the data it holds, for anything other than the care and protection of the children in its programmes.

## 4. Who may see what

| Role | Sees | Cannot |
|---|---|---|
| Teacher | Their own classes and their own reports | See other classes, the queue or the centre |
| School coordination | The school's queue, approvals, access history | See the organisation's registry or other schools |
| Organisation administration | Schools, registry of students and guardians, cases | Edit or delete the audit trail |
| Organisation data protection | Everything, read-only | Change anything |
| Health or child-protection professional | The cases only; each case opened is recorded | See the student registry, the queue or the agents |

The organisation names who holds each role, and revokes access the same day a person leaves. Revocation takes effect at once.

## 5. When the danger is at home

The ODPC Guidance Note for Processing Children's Data (2025), section 9.7, explains that under section 33(4) of the Data Protection Act, a data controller or processor that exclusively provides counselling or child protection services to a child may not be required to obtain parental consent. The organisation's legal adviser decides when this applies. The system keeps the case in the organisation's database either way, and the document for the Children's Officer can be printed without contacting the family.

## 6. Conduct of everyone who uses the system

- Write what you saw or heard, not what you suppose. Do not write diagnoses or labels about the child.
- Never copy a report outside the system: no photos of the screen, no forwarding, no personal notes.
- A printed document is still a child's data: locked cabinet, restricted access, safe disposal.
- In an immediate case, act first by the organisation's child protection policy; the record comes after.

## 7. Raising a concern

Anyone who sees the system misused, or a child put at risk by it, reports to [the organisation's safeguarding focal person, name and contact]. The audit trail lets the data protection role check who saw or did what, and when.
