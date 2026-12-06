# Dpdpa Module — Summary Note

*As of 5 December 2026*

The Dpdpa module is the part of the KlyONIX Compliance app that runs the company's compliance with the Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025, whose duties become enforceable on **13 May 2027**. All ten phases are installed and tested. Phase 1 set up the module, its four roles, DPDP Settings with the legal timelines, and this DPDP workspace. Phase 2 maps the company's personal data: which field of which record holds whose data, why, on what lawful ground, for how long, and which vendors receive it. Phase 3 tells people: privacy notices written from the map, a consent ledger for people with or without a login, one-click withdrawal by email link, and campaigns that send the notice to people whose data the company already holds. Phase 4 answers people: a public privacy page where anyone proves their email with a code and makes a request, one record per person linking all their ERP records, access summaries drafted from the map, corrections applied by stewards, nominations, and reminders at 60 and 80 days. Phase 5 erases data that is no longer needed: retention rules, a daily run that proposes records past their retention, a 48-hour notice to each person, erasure by the DPO following the data map, and a permanent erasure log. Phase 6 checks the security safeguards every day, hides sensitive fields from roles that do not need them, logs who opens protected records, and reviews access every quarter. Phase 7 responds to breaches: CERT-In, Board and 72-hour clocks with alerts, plain-language notices to the people affected, drafts of the Board's reports, and a quarterly drill. Phase 8 protects children: employees' family members recorded with their age, a parent's verifiable consent for each child, no tracking or targeted advertising of children, and a fresh consent when a child turns 18. Phase 9 gives management the view: a dashboard, six registers, a monthly summary to the DPO, and DPDP duties in the compliance calendar. Two parts are switched on only where they apply, so the app serves any company: consent through registered Consent Managers, and the impact-assessment and audit pack of a Significant Data Fiduciary. They work alongside the app's existing privacy notice, privacy requests and breach log.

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
| DPDP workspace bringing settings, requests, consents, breaches, the data map and this guide together | Desk sidebar | DPDP roles, Compliance Managers | — |
| **Phase 2:** personal-data map — a scan of every DocType proposed 452 fields that hold personal data, each with its category, whose data it is and its purpose; Data Stewards confirm or dismiss each | DPDP → Personal Data Map | Data Stewards review; DPO oversees | s.5, s.8(1), Rule 3 |
| **Phase 2:** processing purposes — 11 drafts with lawful ground and retention period, for the DPO to approve | DPDP → Processing Purpose | Data Protection Officer | s.4, s.6, s.7, s.8(7) |
| **Phase 2:** register of data processors (vendors) with contract checks | DPDP → Data Processor | Data Protection Officer | s.8(2), s.16 |
| **Phase 2:** Personal Data Inventory — the company's record of processing | DPDP → Personal Data Inventory | All DPDP roles | s.8(1), s.10 |
| **Phase 3:** privacy notices per kind of person and language, drafted from the approved purposes and the confirmed map; once published their words are fixed and fingerprinted, and each change is a new version | DPDP → Privacy Notice; public at /privacy-notice/… | Data Protection Officer | s.5, Rule 3 |
| **Phase 3:** consent ledger — one record per person per purpose, tied to the exact notice shown; cannot be edited, and is withdrawn by cancelling | DPDP → Consent Record | DPO, grievance officer, Compliance Managers | s.6, s.6(10) |
| **Phase 3:** a confirmation email for each consent, with a one-click withdrawal link; on withdrawal the DPO gets a task naming the vendors to tell | Email; /privacy-withdraw | Every person; DPO acts | s.6(4), s.6(6) |
| **Phase 4:** public privacy page — anyone verifies their email with a six-digit code, then asks to see, correct or erase their data, raises a grievance or nominates someone; nothing personal is shown on the page | `/privacy` | Every person | s.11–14, Rule 14 |
| **Phase 4:** Data Principal — one record per person, listing every Employee, Contact, Lead, Customer, Supplier, applicant and User record found by their email or mobile, and their nominee | DPDP → Data Principal | Grievance officer, DPO | s.11, s.14 |
| **Phase 4:** access summary drafted from the data map, with sensitive values masked, sent with the answer; corrections applied by a Data Steward or the DPO and logged | Privacy Request → Write Access Summary / Apply Corrections | Grievance officer; stewards correct | s.11, s.12 |
| **Phase 4:** deadline from DPDP Settings; reminder at 60 days, escalation to the DPO at 80; the grievance officer is told of each new request | Daily, automatic | Automatic | Rule 14 |
| **Phase 5:** retention rules per record type (four starting rules, switched off) and a daily run that proposes records whose purpose's retention period has ended; nothing is erased without the DPO | DPDP → Retention Rule, Erasure Batch | Data Protection Officer | s.8(7), Rule 8 |
| **Phase 5:** the 48-hour notice by email, then erasure that blanks or anonymises each field as the data map says, keeps fields required by law, deletes change history and attachments, keeps anyone who came back, and asks processors to erase their copies | Erasure Batch → Send Notices, Erase | Data Protection Officer | s.8(7), Rule 8 |
| **Phase 5:** erasure on request, with no notice period, from an Erase my data request; and an erasure log of every record, with its fields but no values | Privacy Request → Prepare Erasure; DPDP → Erasure Log | DPO; auditors read | s.12, Rule 8(3) |
| **Phase 6:** daily Safeguard Check of two-factor sign-in, passwords, lock-out, sessions, logs kept a year, encrypted backups and connections, System Managers, dormant accounts, developer tools and view logging; it changes nothing and says how to fix each finding | DPDP → Safeguard Check | DPO, auditors | s.8(5), Rule 6 |
| **Phase 6:** Field Protection — a record type's confirmed sensitive fields hidden from all but chosen roles, and every opening of its records logged; undone exactly by Undo | DPDP → Field Protection, Record Views | Data Protection Officer | s.8(5), Rule 6 |
| **Phase 6:** quarterly Access Review of everyone who can open records holding sensitive data, with Keep or Remove for each | DPDP → Access Review | Data Protection Officer | Rule 6 |
| **Phase 7:** three clocks from discovery (CERT-In 6 hours for cyber incidents, Board without delay, Board's detailed report 72 hours), with the DPO alerted when a breach is recorded and as each deadline nears | DPDP → Personal Data Breach | Data Protection Officer | s.8(6), Rule 7 |
| **Phase 7:** the people affected chosen by record type and each sent a plain-language notice with Rule 7(1)'s content; each notice logged | Personal Data Breach → People | Data Protection Officer | Rule 7(1) |
| **Phase 7:** the Board's first intimation and detailed report drafted from the breach record; a breach drill planned each quarter | Personal Data Breach → Board; DPDP → Breach Drill | Data Protection Officer | Rule 7(2) |
| **Phase 8:** Family Member — employees' children, spouses and parents with date of birth; age and under-18 worked out daily; consent needed shown for each | DPDP → Family Member | HR, Data Protection Officer | s.9 |
| **Phase 8:** a parent's verifiable consent for each child, with how the parent's identity was checked (identity already held, DigiLocker token, or a document); no consent for a child to tracking or targeted advertising; a task to ask for their own consent when a child turns 18 | Family Member → Record Consent | HR, Data Protection Officer | s.9, Rule 10 |
| **Phase 9:** DPDP dashboard of seven counts, and the six registers: inventory, consent, rights requests, breaches, processors and erasure | DPDP workspace; DPDP → Registers | DPO, auditors, managers | s.8(1), s.10 |
| **Phase 9:** monthly management summary of what needs attention and last month's activity, emailed to the DPO and shown under This Month | Email; DPDP → This Month | Data Protection Officer | s.8 |
| **Phase 9:** quarterly access review, quarterly breach drill and annual notice review available as obligations in the compliance calendar (switched off until added) | The app's obligation library | Compliance Manager | Rules 6, 7 |
| **Consent Managers:** registered Consent Managers give, check and withdraw consent through signed calls; each consent becomes a Consent Record; withdrawals made here are reported to them; every call logged. Off until switched on | DPDP → Consent Manager | DPO, System Manager | s.6(7)–(9), Rule 4 |
| **Significant Data Fiduciary pack:** yearly impact assessment drafted from the data map with risks rated before and after measures, algorithmic due diligence and data kept in India; yearly independent audit with findings tracked; observations to the Board; DPO in India; safeguard checks. Off unless notified | DPDP → Impact Assessment, Data Audit | Data Protection Officer | s.10, Rule 13 |
| **Phase 3:** notice campaigns that email the notice to employees, customers, contacts, leads, suppliers, applicants or users, logging each delivery | DPDP → Notice Campaign | Data Protection Officer | s.5(2) |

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
| Significant Data Fiduciary | Not notified, as far as known; the impact-assessment and audit pack is built and stays switched off until notified |

## What comes next

All ten phases are built. Phase 10 added Go-Live Readiness, a live checklist of every condition worked out from the records; training by role; a mock audit script; and the runbook to rehearse on a copy of the live site, go live and, if needed, go back. What remains is the company's own work: appoint the officers, review the map, approve purposes, publish notices, train people, rehearse, hold the mock audit, and go live before 13 May 2027. Go-Live Readiness shows each gap until it is closed.

## Open items for management

- Appoint the Data Protection Officer (or the person answering for the company) and the grievance officer, and give their published email and phone. The app's privacy notice currently names **Administrator** (admin@example.com) as grievance officer.
- Set the retention period for employees' GPS check-in locations, and confirm they are captured only at check-in on outstation duty, not tracked continuously.
- Confirm the company has not been notified as a Significant Data Fiduciary.
- Name a Data Steward in each department and set them on the purposes they own; they confirm the 452 proposed fields.
- Approve the 11 processing purposes, after checking each lawful ground and retention period. They were proposed from the Act and common Indian record-keeping laws.
- List the vendors who receive personal data (payroll bureau, cloud host, courier, insurer, background-check agency and so on) and check their contracts.
- Have HR move employees' children's names and dates of birth from Employee → Family Background into Family Member records, and record each parent's consent.
- Choose whether to work with a registered Consent Manager (Rule 4, in force since 13 November 2026); if so, set it up under DPDP → Consent Manager and switch it on in DPDP Settings.
- Enter the published contact email in DPDP Settings: no notice can be published without it.
- Once purposes are approved and their fields confirmed, have the DPO publish a notice for each kind of person, and decide which languages besides English are needed.
- Check that the site sends email (Email Account) before sending a notice campaign; send the first one to a small group.
- Set the Grievance Officer's Login in DPDP Settings, so they are told of each new request.
- Link `/privacy` from the company website, and test it once with your own email before it is announced.
- For each kind of record, decide whether to switch on its retention rule, after the purposes' retention periods are approved and each confirmed field's erasure action (Blank, Anonymise or Keep) is checked.
- Act on the first Safeguard Check: on this site it reports two-factor sign-in off, no lock-out after wrong passwords, a weak password policy, the Activity Log and Route History cleared after 90 days, unencrypted backups, and developer mode and 17 server scripts on (expected on a development site, not on the live one).
- For each record type with sensitive data (Employee first), choose the roles that may see it and apply a Field Protection.
- Agree who records a breach out of hours, and how the DPO is reached within the 6-hour CERT-In window; hold the first breach drill this quarter.
- Add the three DPDP obligations to the company in the compliance app, so they appear in the compliance calendar.
- Close every gap on Go-Live Readiness; rehearse the move on a copy of the live site using the Going Live runbook; train the officers, stewards and HR; hold the mock audit; go live before 13 May 2027.
