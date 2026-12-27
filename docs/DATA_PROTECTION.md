# Data protection · school-bag

*Draft for the organisation and its legal adviser. It describes what the software does; the legal decisions belong to the organisation. Português: [PROTECAO_DE_DADOS.pt-BR.md](PROTECAO_DE_DADOS.pt-BR.md)*

## 1. Roles

- **The organisation is the data controller** of the centre's database: it decides why and how the data is processed, and it keeps the records.
- **Each school** keeps its own local database of reports. Whether the school is a controller, a processor or both is for the organisation's legal adviser to confirm.
- **The project** that wrote the software does not receive, host or see any data. The software runs on the organisation's and the schools' own computers.

## 2. Legal framework used in this draft

| Source | What it says that matters here |
|---|---|
| Data Protection Act, 2019, section 33 | Data about a child is processed with the consent of the child's parent or guardian, in a manner that protects and advances the rights and best interests of the child. |
| Data Protection Act, 2019, section 33(4) | A controller or processor that exclusively provides counselling or child protection services to a child may not be required to obtain parental consent (as explained in the ODPC children's note, section 9.7). |
| Data Protection Act, 2019, section 43 | A data breach with a real risk of harm is notified to the Data Commissioner within 72 hours of becoming aware of it. |
| Data Protection Act, 2019, sections 48 and 49 | Personal data goes to another country only with proof of appropriate safeguards given to the Data Commissioner, or on one of the listed grounds (s. 48). Sensitive personal data, which includes health status (s. 2), leaves Kenya only with the data subject's consent and confirmation of appropriate safeguards (s. 49(1)). The ODPC children's note applies the same conditions to children's data. |
| Data Protection (Registration of Data Controllers and Data Processors) Regulations, 2021 | Registration of controllers and processors with the ODPC. |
| ODPC Guidance Note for the Education Sector (December 2023) | Educational institutions are subject to mandatory registration regardless of their size; a Data Protection Impact Assessment should be conducted prior to processing. |
| ODPC Guidance Note for Processing Children's Data (2025) | Section 9: best interests of the child, parental or guardian consent, verification of parental authority, age verification, children's rights, exemption to parental consent. Section 12: Data Protection Impact Assessment for high-risk processing of children's data. |

## 3. How the software supports these duties

| Duty | In the software |
|---|---|
| Consent of parent or guardian (s. 33; note 9.2) | The centre registers a student under 18 only with a registered guardian and their consent. Consent is recorded per purpose (school record, case follow-up, family contact by the organisation's channel), with who gave it, when, who recorded it, and its revocation. |
| Verification of parental authority (note 9.3) | Each guardian is recorded with how their authority was checked: signed form, official document, e-signature or guardianship document (court order, Children's Officer or the home that cares for the child). |
| Age verification (note 9.4) | The date of birth is recorded, and the software treats anyone under 18 as a child. A student of 18 or over consents for themself. |
| Purpose limitation | Consent is per purpose and valid until the end of the school year; then it is renewed. Without consent for the school record, the student leaves the active list. |
| Data minimisation | Notifications carry no names; the invitation to the family does (section 7, item 6). AI agents do not receive names, except the optional translation of a report ([DAY_ZERO.md](DAY_ZERO.md), part 2). No photos, voice, biometrics or tracking. |
| Security | Centre database fully encrypted (SQLCipher, AES-256); without the key the centre does not start. Passwords stored only as salted PBKDF2-SHA256 hashes. Five wrong passwords lock a login for 15 minutes. Temporary passes expire in 2 hours. School keys are stored only as hashes. Cases are signed by the school (HMAC-SHA256); an altered file is refused. |
| Accountability | Append-only audit trail of every login, reading, export and change; database triggers block editing or deleting it. |
| Rights of the child and family (note 9.6) | The registry book exports to JSON or CSV, to answer a request for access. Consent can be revoked at any time. |

## 4. Consent

The enrolment term is signed before any real data about a child enters the system. A template is in [CONSENT_TERM_TEMPLATE.md](CONSENT_TERM_TEMPLATE.md). The organisation approves its final wording and languages.

## 5. Data Protection Impact Assessment (outline)

The organisation completes the assessment before phase 2 of the pilot and submits the report sixty days before the processing starts (section 31(5) of the Act). Suggested outline:

1. Description of the processing: who, what data, which purposes, where it is stored, who can see it.
2. Necessity and proportionality: why each field is needed; what was left out.
3. Risks to the children: wrong label, exposure of a report, access by someone without the role, loss of the key, loss of the computer or USB drive.
4. Measures: those in section 3, the procedures in [OPERATING_PROCEDURES.md](OPERATING_PROCEDURES.md), and the decisions on the open items in section 7.
5. Sign-off by the organisation's data protection role, with date.

## 6. Data breach

If a computer, USB drive, printed document, password or the database key is lost or exposed, the procedure in [OPERATING_PROCEDURES.md](OPERATING_PROCEDURES.md), section 5, applies. Under section 43 of the Act, the Data Commissioner is notified within 72 hours of becoming aware of a breach with a real risk of harm.

## 7. Open technical items before real data

The organisation decides each one before phase 2.

1. **The school's local database is not encrypted by the software.** Until it is, the school computer needs disk encryption, its own user account with a password, and restricted physical access.
2. **Connection over the internet.** When the school sends cases to a centre on another computer, the centre must be served over HTTPS. Sending by USB drive avoids the internet altogether.
3. **Retention and deletion.** The software does not yet delete records automatically. The organisation sets how long each record is kept, and the deletion is done by its procedure until the software supports it.
4. **Backup of the database key.** Without the key, the centre's database cannot be opened. The organisation keeps a copy of the key in a safe place, apart from the computer.
5. **Dropout model.** The coordination still sees a dropout risk estimate from a model trained on a public dataset from a higher-education institution in Portugal (UCI 697, 4,424 higher-education students). In the future, the Kenyan project's own anonymised data can replace it (see [PILOT_PLAN.md](PILOT_PLAN.md), section 8). It is not valid for a Kenyan school (see the README) and never reads the report or the keys. The organisation decides whether it stays visible during the pilot or is switched off until the school has its own data.
6. **Channel for notifications and cross-border transfer.** The organisation chooses the channel in the school's `.env` (`CEF_CANAL`: WhatsApp, SMS, e-mail or none; none is the default). Messages carry no names, but an urgent alert carries themes such as high fever or talk of self-harm, which are health data. If the channel's servers are outside Kenya (WhatsApp, most e-mail services), sending the alert may be a transfer under sections 48 and 49. The organisation's legal adviser decides which channel may carry health alerts. The invitation to the family does not follow `CEF_CANAL`: after the coordination approves the report, the screen offers it for printing or as an e-mail to the guardian, even when the channel is none. It carries the child's name and class, never the report. In the trial, the names and addresses are fictitious. Before real data, the organisation decides, with its legal adviser, whether it goes by e-mail or only on paper.
