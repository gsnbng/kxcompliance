# Dpdpa Module — Summary Note

*As of 5 December 2026*

The Dpdpa module is the part of the KlyONIX Compliance app that runs the company's compliance with the Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025, whose duties become enforceable on **13 May 2027**. Phase 1 of 10 is installed and tested: the module, its four roles, DPDP Settings with the legal timelines, and this DPDP workspace. They work alongside the app's existing privacy notice, privacy requests and breach log.

## What is available today

| Feature | Where | Used by | Provision |
| --- | --- | --- | --- |
| Privacy notice, versioned; everyone accepts it before using the app and again after each change | `/compliance` app, shown on first sign-in; edited in Settings → Privacy | Every user; managers edit | s.5, s.6 |
| Withdraw consent | `/compliance` → Account → Your privacy | Every user | s.6(4) |
| Ask about my data: see, correct, erase, or a grievance; answered within 90 days | Account → Ask about my data; answered in Settings → Privacy requests or in Desk | Users ask; grievance officer answers | s.11–13, Rule 14 |
| Breach log with the Board's 72-hour due time and reporting status | Settings → Breaches, or Desk | Data Protection Officer, managers | s.8(6), Rule 7 |
| PAN and mobile numbers hidden from all but managers | Signatory records | Automatic | s.8(5), Rule 6 |
| Reminder-email addresses erased after a set period (at least 365 days) | Settings → Privacy | Automatic, daily | Rules 6, 8 |
| **New:** DPDP Settings — fiduciary details, published contact, grievance officer, legal timelines that can be tightened but not relaxed | Desk → DPDP workspace | Data Protection Officer | s.8(9), Rules 6–9, 14 |
| **New:** roles — Data Protection Officer, Grievance Officer, Data Steward, DPDP Auditor — with access to requests, breaches and consents | Desk → User → Roles | System Manager assigns | s.8(4) |
| **New:** DPDP workspace bringing settings, requests, consents, breaches and this guide together | Desk sidebar | DPDP roles, Compliance Managers | — |

## Decisions taken on 5 December 2026

| Question | Decision |
| --- | --- |
| Code branch | `version-15`, the branch this site runs |
| Existing privacy features | Stay in the KX Compliance module; Dpdpa links to them |
| People covered | Everyone: employees, customers, contacts, leads, supplier contacts and app users |
| Public privacy page | The site is reachable from the internet; identity is checked by an emailed code, as no SMS service is available |
| Children's data | The company holds names and ages of employees' children; the employee, as parent, gives the verifiable consent |
| Employee GPS check-ins | Purpose: where an employee is while on outstation duty; processed for employment under s.7(i) |
| Data Protection Officer and grievance officer | Yet to decide |
| Significant Data Fiduciary | Not notified, as far as known; the impact-assessment and audit pack stays switched off |

## What comes next

Nine phases remain, each ending with a demonstration and sign-off before the next begins. Building finishes in April 2027, leaving May for training and a mock audit.

| Phase | Weeks of build | What it delivers |
| --- | --- | --- |
| 2. Know the data | 3 | Personal-data map of every field in the ERP, processing purposes with lawful ground and retention, vendor (processor) register, data inventory report |
| 3. Notice and consent | 3 | Notices per audience, purpose and language; a consent ledger that cannot be edited; re-notice to people whose data pre-dates the Act |
| 4. Rights requests | 3 | One record per person across the ERP; public `/privacy` request form with emailed code; access answers generated from the data map; reminders at 60 and 80 days |
| 5. Retention and erasure | 2 | Daily retention run, 48-hour notice before erasure, anonymisation per field, erasure log, tasks for vendors |
| 6. Security safeguards | 2 | Daily check of Rule 6 controls, field masking, sensitive-record view log, quarterly access reviews |
| 7. Breach response | 2 | Incident workflow with 6- and 72-hour clocks, notices to affected people, Board report draft, quarterly drills |
| 8. Children and guardians | 1 | Age flag on employees' children, parental consent record, no tracking or marketing to minors |
| 9. Reports and Consent Manager | 2 | DPDP dashboard and registers, monthly summary, DPDP obligations in the compliance calendar |
| 10. Hardening and go-live | 1, then May | Full test run, training, mock audit, go-live before 13 May 2027 |

## Open items for management

- Appoint the Data Protection Officer (or the person answering for the company) and the grievance officer, and give their published email and phone. The app's privacy notice currently names **Administrator** (admin@example.com) as grievance officer.
- Set the retention period for employees' GPS check-in locations, and confirm they are captured only at check-in on outstation duty, not tracked continuously.
- Confirm the company has not been notified as a Significant Data Fiduciary.
- Name a Data Steward in each department before Phase 2 starts; they confirm what personal data their team holds.
- Choose whether to work with a registered Consent Manager; until then that part of Phase 9 waits.
- Sign off Phase 1 so Phase 2 can begin.
