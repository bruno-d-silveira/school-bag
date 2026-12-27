# Operating procedures · school-bag

*Draft. The organisation names the person responsible for each procedure. Português: [PROCEDIMENTOS.pt-BR.md](PROCEDIMENTOS.pt-BR.md)*

## 1. Roles and responsible people

| Procedure | Responsible (name) |
|---|---|
| Registering schools, staff and students | [organisation administration] |
| Checking guardians and recording consent | [organisation administration] |
| Reviewing access and the audit trail | [organisation data protection] |
| Following up cases | [health or child-protection professional] |
| Keeping the database key and backups | [organisation administration, with a second named person] |
| Responding to a data breach | [organisation data protection] |

## 2. Enrolment and consent

1. The family, or the legal guardian, signs the enrolment term before any real data about the child is recorded.
2. The administration checks the guardian's authority and records how it was checked.
3. The administration registers the student in the centre with the purposes consented to.
4. At the end of the school year the term expires; the centre lists the terms that are about to expire, and the family signs again.
5. A revocation is recorded the same day it is received. Without consent for the school record, the student leaves the active list.

## 3. Daily use

1. The teacher writes what they observed and signs with their full name.
2. The coordination reads the queue, approves or discards each key, and sends approved cases to the centre.
3. **Immediate cases** (threat, weapon, talk of self-harm, fainting, high fever): the people present act first, by the organisation's child protection policy. If the coordination's page is open, a bell rings there; whoever takes charge presses **I have it**. The bell calls no one outside that screen ([DAY_ZERO.md](DAY_ZERO.md), part 4). The case enters the school's case list on its own, but it does not reach the centre by itself: the coordination sends it with **Send to the centre** or by USB drive, and sends the notification, by the organisation's channel, without the child's name. In the trial, every case is fictitious. Before real data, the organisation decides here how soon the case is sent: [time limit].
4. The professional opens the case in the centre and records the follow-up by the organisation's procedure.

## 4. Access

1. Each person has their own account; accounts are never shared.
2. When someone leaves or changes role, the administration revokes the account the same day.
3. Once a month, the data protection role reviews the list of active accounts and the audit trail, and records the review.
4. A lost school key is replaced with **New key** in the centre; the old key stops working at once.

## 5. Data breach

A breach is any loss, theft or exposure of: a computer or USB drive with data, a printed document, a password, a school key or the database key.

1. Whoever notices tells the data protection role at once.
2. The data protection role records what happened, when it was noticed, which data, and how many children may be affected. The audit trail shows who saw or did what, and when.
3. Contain it: revoke the exposed accounts or school keys, recover the material if possible.
4. If there is a real risk of harm, the organisation notifies the Data Commissioner within 72 hours of becoming aware of it (Data Protection Act, 2019, section 43), and decides with its legal adviser how to inform the families.
5. Record the measures taken, even when no notification is due.

## 6. Records, printing and disposal

1. The registry book is exported to JSON or CSV only when needed, and the export is recorded in the audit trail.
2. Printed documents are kept in a locked cabinet with restricted access, and are shredded when no longer needed.
3. USB drives used to carry cases are kept by a named person and wiped after the case is received by the centre.
4. The organisation sets how long each record is kept, and deletes it by this procedure when that time ends.

## 7. Backup and the database key

1. The database key is written down and kept in a safe place, apart from the computer, by two named people.
2. The centre's database file is backed up [weekly] to a drive kept in a locked place. The backup is encrypted like the database itself.
3. Restoring from backup is tested once during the pilot.
