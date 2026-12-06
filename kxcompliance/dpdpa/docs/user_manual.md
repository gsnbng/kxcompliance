# Dpdpa Module — User Manual

How to set up and use the DPDP features of the KlyONIX Compliance app, as built (6 December 2026).

## Who this manual is for

Each person sees only what their role allows. A System Manager gives the roles.

| Role | Who holds it | What they do |
| --- | --- | --- |
| Data Protection Officer | The person accountable for the DPDP programme | Keeps DPDP Settings; records and reports breaches; sees all requests and consents |
| Grievance Officer | The person who answers people's requests | Answers privacy requests within the deadline |
| Data Steward | One person per department | Confirms which fields hold personal data for the purposes they own |
| DPDP Auditor | Internal audit, Company Secretary | Reads settings, requests, breaches, consents and the data map; changes nothing |
| Compliance Manager | The app's existing managers | Edits the privacy notice; answers requests and records breaches in the app; reads DPDP Settings |
| Every user | Staff and client logins of the app | Reads and accepts the notice, asks about their data, withdraws consent |

## Getting access

A System Manager gives each person their DPDP role in Desk; the person then finds everything in the **DPDP** workspace.

1. In Desk, open **User** and select the person.
2. In **Roles**, tick Data Protection Officer, Grievance Officer, Data Steward or DPDP Auditor, and save.
3. The person signs out and in again, then clicks **DPDP** in the Desk sidebar.

The workspace has shortcuts to DPDP Settings, Privacy Request (showing open ones), Personal Data Breach (showing unreported ones), Privacy Consent, this guide, and under **Know the data**: Personal Data Map (showing fields awaiting review), Processing Purpose (showing drafts), Data Processor and Personal Data Inventory; and under **Notice and consent**: Privacy Notice (showing drafts), Consent Record (showing consents in force) and Notice Campaign; and under **People's rights**: Data Principal, Family Member and the public privacy page; and under **Retention and erasure**: Retention Rule (showing those switched on), Erasure Batch (showing those waiting) and Erasure Log; and under **Security safeguards**: Safeguard Check, Field Protection, Access Review and Record Views.

## Setting up DPDP Settings

The Data Protection Officer fills DPDP Settings once, before the privacy page goes live; the timelines arrive already set to the legal limits. Open it from the DPDP workspace.

| Section | Field | What to enter |
| --- | --- | --- |
| Data Fiduciary | Company | The company that decides how personal data is used |
| Data Fiduciary | Name Shown to People | The name in notices and replies; left empty, the company name is used |
| Data Fiduciary | Website, Registered Address | As published |
| Published Contact | Contact Is | "Person answering for the company", or "Data Protection Officer" if one is appointed |
| Published Contact | Contact Name, Email, Phone | Shown on the privacy page and in every reply (section 8(9), Rule 9) |
| Published Contact | Grievance Officer, Grievance Officer Email | Named in the app's privacy notice; changing them here changes them in the app's Settings → Privacy too, and the other way round |
| Published Contact | Grievance Officer's Login | The user told of each new request, and reminded of open ones |
| Timelines | Answer Requests Within (Days) | 90 or fewer (Rule 14) |
| Timelines | Remind After, Escalate After (Days) | Defaults 60 and 80; each must be before the answer is due, the reminder first; 0 turns one off |
| Timelines | Board Report Within (Hours) | 72 or fewer (Rule 7) |
| Timelines | CERT-In Report Within (Hours) | 6 or fewer (CERT-In directions, 28 April 2022) |
| Timelines | Notice Before Erasure (Hours) | 48 or more (Rule 8) |
| Timelines | Keep Logs For (Days) | 365 or more (Rules 6 and 8) |
| Privacy Page | Publish the Privacy Page | Opens `/privacy` to the public; untick to close it |
| Privacy Page | Emailed Code Valid For (Minutes) | 1 to 60; default 10 |
| Significant Data Fiduciary | Notified as a Significant Data Fiduciary | Tick only if the government has notified the company; then give the date and reference |

A timeline can be made stricter but never looser than the law: saving 91 days, for example, is refused with the rule that sets the limit. Every change to DPDP Settings is kept in its history.

## Knowing the data

The company must be able to say what personal data it holds, about whom, why, and for how long (sections 5 and 8). Four records hold the answer; every change to them is kept in their history.

| Record | What it is | Who keeps it |
| --- | --- | --- |
| Processing Purpose | Why data is held, the lawful ground, whose data, and how long it is kept | Data Protection Officer |
| Personal Data Field | One field of one record type, such as Employee → PAN, with its category, whose data and purpose | Data Stewards |
| Data Processor | A vendor that handles personal data for the company, with its contract checks | Data Protection Officer |
| Personal Data Category, Data Principal Type | The lists of kinds of data and kinds of people | Data Protection Officer |

**Approving the purposes (Data Protection Officer)**

Eleven purposes arrive as drafts, from employment and payroll to sales, marketing and app sign-in. For each:

1. Open **DPDP → Processing Purpose** and select it.
2. Check the **Lawful Ground**: consent (s.6), a parent's consent for children (s.9), or one of the legitimate uses in section 7, such as employment (s.7(i)).
3. Check **What It Is For**: people will read it in the privacy notice from Phase 3.
4. Set **Keep For**, **Counted From** and **Why This Long**. Left empty, the period counts as undecided. The outstation-location purpose is empty until management decides.
5. Set the **Data Steward** who confirms its fields.
6. Set **Status** to **Approved** and save. Only the Data Protection Officer (or a System Manager) can approve.

If a purpose covers people who may be children, such as employees' family members, saving shows a reminder that a parent's verifiable consent is needed.

**Confirming the map (Data Stewards)**

A scan of every record type proposed the fields that look personal from their names and types. Each starts as **Proposed**.

1. Open **DPDP → Personal Data Map**. Filter by Purpose, Data Steward or DocType to see your share.
2. For each field, check **Category**, **Whose Data** and **Purpose**; change any that are wrong.
3. Set **Status** to **Confirmed**, or **Not Personal Data** if it holds none (for example an office's own address or a company's GSTIN).
4. To do many at once, tick them in the list, choose **Actions → Edit**, and set Status.

A field cannot be confirmed until it has a category, whose data and a purpose. The reviewer and time are recorded. If you know of a field the scan missed, click **New**, choose the DocType and field name, and fill in the rest.

The scan runs again every week to catch fields added by customisations and updates. The Data Protection Officer can also run it at once from **Scan for Personal Data** on the list. It never changes a field already reviewed; it marks fields that have been removed as **Field Removed**.

**Recording vendors (Data Protection Officer)**

A vendor that handles personal data for the company is a Data Processor, and may do so only under a valid contract (section 8(2)).

1. Open **DPDP → Data Processor → New**.
2. Enter the processor's name, the Supplier record if there is one, what they do, the purposes they serve and the kinds of data they receive.
3. Set **Data Stored In** to the country where they keep it. Anywhere other than India is marked **Outside India** (section 16).
4. Under **Contract**, tick **Contract Signed**, give the dates, attach it, and tick each clause it contains.

**Gaps** lists what the contract still lacks: no signed contract, a missing clause, no attachment, or an expired contract.

**The Personal Data Inventory**

Open **DPDP → Personal Data Inventory**. It is the company's record of processing: each field in the map with its purpose, lawful ground, whose data, category, retention period, the vendors it is shared with, and who reviewed it. The tiles at the top count fields confirmed and awaiting review, purposes not yet approved or without a retention period, and vendors with contract gaps. Filter by purpose, whose data, category or DocType, or show sensitive fields only. Export it from the menu for auditors.

## Privacy notices for everyone

Every person whose data the company holds must be told what it holds, why, and how to use their rights (section 5). A privacy notice is written for one kind of person (employees, customers, leads and so on) in one language, and lists the purposes that concern them.

**Writing and publishing a notice (Data Protection Officer)**

1. Approve the purposes it will cover, and have their fields confirmed in the data map; a notice lists only confirmed data.
2. Open **DPDP → Privacy Notice → New**. Choose **For** (the kind of person) and the **Language**.
3. Under **Purposes**, add each purpose that concerns them. Save: each row shows whether it needs consent, the personal data from the map, and how long it is kept.
4. Click **Write the Notice**. A draft appears with, for each purpose, the data, the basis, the retention and who it is shared with, followed by withdrawal, rights, contact and the right to complain to the Board.
5. Edit it into plain language, or translate it, then click **Publish**.

Publishing is refused, with the reasons, until every purpose is approved and has confirmed data, the notice has text, and DPDP Settings has a published contact email. A published notice cannot be changed: its words are fingerprinted, so any consent can prove what the person read. To change it, click **New Version**, edit the draft and publish it; the old version is then marked Superseded and stays on record. **View Public Page** opens it at `/privacy-notice/…`, the address sent to people.

**Telling people whose data you already hold (Data Protection Officer)**

People whose data was collected before the Act must be given the notice as soon as reasonably practicable (section 5(2)).

1. Open **DPDP → Notice Campaign → New**. Choose the published **Notice** and **Send To**: Employee, Customer, Contact, Lead, Supplier, Job Applicant or User.
2. Leave **Email Field** empty to use the usual one (for employees: preferred, then personal, then company email). Set **Records Created Before** to tell only people whose data pre-dates a date.
3. Save, then click **Prepare**. Each person becomes a Notice Delivery; an email address is sent to once, and people without one are listed as **No Email**.
4. Check the numbers, then click **Send**. The emails go out in the background with the notice and its online address; each delivery records when it was sent and which version.

People without an email must be told another way, such as on paper; keep that evidence.

## Consent from people without a login

Where a purpose rests on consent, the company must be able to prove it was given freely, for that purpose, after the notice (section 6). A Consent Record is that proof, one per person per purpose.

**Recording consent (Data Protection Officer, grievance officer, Compliance Manager)**

1. Open **DPDP → Consent Record → New**.
2. Enter the person, their email and who they are; link their record (Lead, Customer, Employee…) if there is one.
3. Choose the **Notice Shown**: only the published notice for that kind of person can be chosen. Then the **Purpose**: only its purposes that need consent are offered.
4. Enter when and how it was given. For a signed paper form or an email, attach it under **Evidence**. If a parent or guardian gave it, name them.
5. Submit.

Once submitted it cannot be edited or deleted. The person is emailed what they agreed to, the notice's address, and a link to withdraw in one click (untick **Email a Confirmation** to skip this).

**Withdrawing**

- **The person**: clicks the link in their confirmation email and then **Withdraw my consent**. Nothing else is asked.
- **Staff, for them**: open the Consent Record, click **Withdraw**, choose how they asked and note their reason.

Either way the record is cancelled, keeping when and how, and the Data Protection Officer gets a task to stop the processing and to tell the vendors serving that purpose, who are named in it (section 6(6)). Until a DPO is appointed, the System Managers get the task. A withdrawn consent cannot be revived; if the person agrees again, record a new consent.

## The privacy notice and consent in the /compliance app

Everyone using the `/compliance` app reads and accepts a privacy notice before they start, and again whenever it changes.

**Writing the notice (Compliance Manager)**

1. In the app, open **Settings → Privacy**.
2. Enter the grievance officer and grievance email. They also appear in DPDP Settings.
3. Edit the privacy notice. Until you write your own, the app shows a standard notice with your company, grievance officer and the 90-day answer time filled in.
4. Save. A changed notice becomes a new version, and everyone is asked to accept it on their next visit.

A client's login of a CA/CS firm always reads the app's standard notice for clients, not the firm's own.

**Accepting (every user)**

The notice opens the first time you use the app. Read it and click **I have read this and agree**. If the notice changes while you are reading it, you are asked to read the new one.

**Withdrawing (every user)**

1. Open **Account → Your privacy**.
2. Click **Withdraw consent**.

Every consent of yours ends at once. As the notice says, you can then no longer use the app; it asks you to accept the notice again before you continue. Withdrawal does not undo what was done with your data before it.

For everyone else, such as customers, leads and job applicants, see the two sections above.

## Children and employees' family members

The company holds employees' family members' data, including children's names and ages. A child's data (anyone under 18) may be processed only with the verifiable consent of a parent, and never for tracking, behavioural monitoring or targeted advertising (section 9, Rule 10).

**Recording a family member (HR, Data Protection Officer)**

1. Open **DPDP → Family Member → New**.
2. Choose the **Employee**, enter the family member's name, relationship and date of birth, and save.

**Age** and **Under 18** are worked out from the date of birth, and again each day. **Consent** shows what is needed: **Needed from parent** for a child, **Needed from them** for an adult (a spouse or parent, or a child who has turned 18), **Given**, or **Withdrawn**. Please move what is now written in Employee → Family Background into Family Member records, so this data is covered by notices, requests, erasure and these checks.

**Recording consent**

1. Publish the privacy notice for Employee's Family Member first (see Privacy notices for everyone).
2. On the family member, click **Record Consent**. A Consent Record opens, filled in: for a child, given by the employee as parent, with the parent's identity **already held (employee record)**, which Rule 10 accepts.
3. Choose how it was given (for example a signed form, attached as evidence), and submit.

If the parent's identity was checked another way, choose **DigiLocker or other virtual token** or **Identity document checked**, and give its reference. The family member then shows **Given**, and by whom. Withdrawing the Consent Record shows **Withdrawn**.

The app refuses: a child's consent not given by a parent; a parent's consent without saying how their identity was checked; and any consent for a child to a purpose marked **Tracking, Monitoring or Targeted Advertising**. Such a purpose cannot even be saved if it covers people who may be children. The starting Sales enquiries and marketing purpose is marked this way.

**When a child turns 18**

The parent's consent no longer covers them: the family member shows **Needed from them**, and the Data Protection Officer gets a task to ask them for their own consent. The daily Safeguard Check fails while any child under 18 has no parent's consent in force.

## Requests from people

People can ask to see, correct or erase their data, raise a grievance, or nominate someone to act for them if they die or cannot act (sections 11 to 14). Each request is answered within the days set in DPDP Settings, at most 90.

**Asking on the public privacy page (anyone)**

Anyone, with or without a login, can use `https://<your site>/privacy`:

1. Enter your email and click **Send me a code**. A six-digit code is emailed to you; it works once, for the minutes set in DPDP Settings (default 10), and five wrong tries end it.
2. Enter the code and click **Verify**. For the next half hour you can see your requests and make new ones.
3. Enter your name, choose what you want, describe it, and click **Send request**. To nominate someone, give their name, email and relationship.

The page never shows your data: the answer is emailed to the address you verified.

**Asking in the /compliance app (its users)**

1. Open **Account → Your privacy → Ask about my data**.
2. Choose what you want: See my data, Correct my data, Erase my data, or Grievance.
3. Describe it in Details (up to 2,000 characters) and click **Send**.

The request appears under Your privacy with its status and the date the answer is due.

**Answering (Grievance Officer, Data Protection Officer, Compliance Manager)**

Compliance Managers and the grievance officer named in DPDP Settings are alerted to each new request. Open it in Desk under **DPDP → Privacy Request** (requests from the app also appear in the app under **Settings → Privacy requests**). A request made by letter or phone is recorded here too: click **New**, set Received Through to **Recorded by staff** and enter the person's email.

Every request is linked to the person (**Data Principal**): one record listing every Employee, Contact, Lead, Customer, Supplier, job application and User record that has their email or mobile number. Open it with the **Person** button. Click **Find Records** there to look again, and remove any record that belongs to someone else before answering.

- **See my data**: click **Write Access Summary**. It lists the personal data the data map has confirmed in each of their records, why it is held, for how long, and with whom it is shared. Sensitive values (identity numbers, bank details, health) show only their last four characters. Check it, then close the request: the summary is sent with your response.
- **Correct my data**: under **Corrections**, add a row for each change (record, field name, correct value); the current value is filled in. A Data Steward or the Data Protection Officer clicks **Apply Corrections**: each record is changed and notes the request; a change the record refuses shows why under Could Not Apply.
- **Erase my data**: a Data Protection Officer clicks **Prepare Erasure**. It makes an Erasure Batch of every field the data map lets you erase from each of the person's records (fields marked Keep (required by law) stay). Check it, then click **Erase** there; no notice period applies, as they asked. Say in your response what was kept and why.
- **Nominate someone**: check the nominee's details and close the request as **Done**: the nominee is recorded on the person, marked verified when the request came from their login or verified email.

Then:

1. Set the status to **In Progress** while you work on it.
2. Do what is asked: show the data, correct the record, or erase what the law does not require you to keep.
3. Write the **Response**: what you did, or why you could not.
4. Set the status to **Done**, or **Declined** with the reason.

A request cannot be closed without a response. When it is closed, the person is told by email, with your response and any access summary (and in the app, if they asked there). If a request is still open on day 60, the grievance officer and Compliance Managers are reminded; on day 80 it is escalated to the Data Protection Officer (the System Managers until one is appointed). The days are set in DPDP Settings.

Erasure has limits: records a law requires you to keep, such as tax, payroll or company law records, stay. Say which, and for how long, in the response. A person must bring a grievance to you before they can complain to the Data Protection Board (section 13(3)), so answer every grievance fully.

## Retention and erasure

Personal data must be erased once it is no longer needed for its purpose, unless a law requires it to be kept (section 8(7)). Erasing is always the Data Protection Officer's decision; nothing is erased by itself.

**What decides what is erased**

- **Retention Rule**: one per record type (Lead, Job Applicant, Employee, Employee Checkin to start with, all switched off). It says which date the retention period counts from (for example the last change, or the relieving date), and can limit the rule to some records (for example Employee status = Left).
- **The data map**: only confirmed fields are erased, each as its **On Erasure** says: **Blank** empties it; **Anonymise** replaces it with a placeholder (e.g. "Erased 3f2a…", or an @erased.invalid email); **Keep (required by law)** is never touched.
- **The purpose**: a field is erased by the retention run only when its purpose is **Approved** and has a **Keep For** period, and that period has passed since the rule's date.

**Switching a rule on (Data Protection Officer)**

1. Approve the purposes concerned and set their retention periods.
2. Check the **On Erasure** of each confirmed field of that record type.
3. Open **DPDP → Retention Rule**, select the record type, check **Counted From Field** and **Only When**, and tick **Enabled**.

Each morning the run looks for records whose fields have outlived their period, and proposes up to **At Most per Run** of them in an **Erasure Batch**. You are notified.

**Erasing a batch (Data Protection Officer)**

1. Open the batch and click **Records** to check them: each lists the fields to be erased, never their values. Click **Cancel Batch** to keep them all.
2. Click **Send Notices**. Each person with an email is told their data will be erased after the notice period in DPDP Settings (at least 48 hours, Rule 8) unless they write to you. **Erase After** shows when the period ends.
3. After that time, click **Erase**. For each record:
   - if it changed after its notice (the person came back), it is **Kept**;
   - otherwise its fields are blanked or anonymised, its change history is deleted, and files in erased attachment fields are deleted.
4. If processors serve the purposes concerned, you get a task to ask each to erase its copies and keep their confirmation (section 8(7)(b)).

A field that is the record's own name (for example a customer named after the person) cannot be erased this way and is noted under Outcome: rename the record by hand. Mandatory dates and options are noted too.

**The erasure log**

**DPDP → Erasure Log** lists every record in every batch with its status (Erased, Kept, Failed, Cancelled), when, and its outcome. It holds no personal values, and is never deleted: it is the evidence the Rules ask for.

## Security safeguards

The company must protect personal data with reasonable security safeguards (section 8(5), Rule 6): controlled access, logs kept for a year, encryption, and oversight.

**The daily Safeguard Check (DPO, auditors)**

Each morning a Safeguard Check records whether the site keeps these safeguards; it changes nothing. Open **DPDP → Safeguard Check** and the latest one. Each row is **Pass**, **Warn** or **Fail**, with what was found and how to fix it:

| Check | Passes when |
| --- | --- |
| Two-factor sign-in | It is on, and required for System Manager, Data Protection Officer, Grievance Officer, HR Manager and Accounts Manager |
| Password strength | The password policy is on with a minimum score of 3 or 4 |
| Lock-out after wrong passwords | Allow Consecutive Login Attempts is set |
| Session length | Idle sessions end within 12 hours |
| Logs kept a year | Activity Log, Route History, View Log and Access Log are not cleared before the days in DPDP Settings (365) |
| Encrypted backups | The site configuration has a backup encryption key |
| Encrypted connections | The site is served over HTTPS |
| System Managers | At most three people hold the role |
| Dormant accounts | Every enabled user has signed in within 90 days |
| Developer mode, server scripts | Both are off |
| Views of sensitive records logged | Every record type with confirmed sensitive data logs who opens it |
| Children's data has a parent's consent | Every family member under 18 has a parent's consent in force |

When more checks fail than the day before, the DPO is notified. **Run Check Now** on the list runs it at once, for example after a fix.

**Hiding sensitive fields (Data Protection Officer)**

1. Open **DPDP → Field Protection → New** and choose the **Record Type**, for example Employee. Save: **Sensitive Fields** lists its confirmed sensitive fields from the data map, and **Not Hidden** those that will stay visible (mandatory fields, fields in child tables, fields already restricted).
2. Under **Roles**, choose who may still see them, for example HR Manager. A role must already be able to open the record.
3. Keep **Log Who Opens Each Record** ticked, and click **Apply**.

Everyone else now sees the record without those fields, in forms, lists, reports and exports; the allowed roles see and edit them as before. To change the roles, click **Undo**, change them, and apply again. Undo removes exactly what Apply added. Note: Apply turns the record type's standard permissions into customised ones (as the Role Permission Manager does), so later app updates to its standard permissions do not apply until a System Manager resets them there.

**Who opened what**

**DPDP → Record Views** lists each opening of a protected record: who, which record, when. The DPO and auditors can read it.

**The quarterly Access Review (Data Protection Officer)**

On the first of January, April, July and October an Access Review lists every enabled user whose roles let them open a record type with sensitive data, with those roles and when they were last active; you get a task, due in 30 days. **Start This Quarter's Review** on the list makes it at once.

1. For each user, set **Decision** to **Keep** or **Remove**.
2. Click **Apply Decisions**: the listed roles are taken from each user marked Remove. You cannot remove your own access.
3. Once every user has a decision, the review is **Completed** and kept as evidence.

## Personal data breaches

Record a breach the moment it is found: every clock starts at discovery, and every breach is reported, whatever its size.

**Recording it (Data Protection Officer, Compliance Manager)**

1. In Desk, open **DPDP → Personal Data Breach → New** (or in the app, **Settings → Breaches → New**).
2. Enter a title, when it was discovered and what happened. Leave **A Cyber Incident** ticked unless it was not one (for example papers lost in transit).
3. Save. The record shows **Report to CERT-In By** (6 hours after discovery) and **Report to the Board By** (72 hours), from DPDP Settings. The Data Protection Officer is notified at once with both deadlines, and again two hours before the CERT-In deadline and a day before the Board's, if they have not been met.
4. As you learn more, fill in where it happened, when it ended, how and why, the likely consequences for people, what has been done, what people can do, who caused it, and how a repeat will be prevented.

**What to do, and when**

| When | What | To whom | Recorded in |
| --- | --- | --- | --- |
| Within 6 hours | Report a cyber incident | CERT-In, under its directions of 28 April 2022 | CERT-In Told On, CERT-In Reference |
| Without delay | First intimation: what happened, when, where, how many people, the likely impact | Data Protection Board | Board First Told On |
| Without delay | Notice in plain language | Each affected person | People Affected Told On (filled when notices are sent) |
| Within 72 hours | Detailed report: facts, causes, measures taken, findings on who caused it, steps to prevent a repeat, and the notices sent | Data Protection Board | Board Told On |

The status moves on as you record each step: **Board not told** until Board Told On (the detailed report) is filled, then **People not told** until People Affected Told On is filled, then **Reported**.

**Drafting the reports to the Board**

Under **Board**, click **Write Board Intimation** for the first intimation, or **Write Board Report** for the detailed report. Each is drafted from the record, into Reports to the Board; check and complete it, send it to the Board as it directs, and record when.

**Telling the people affected (Data Protection Officer)**

1. Under **Telling the People Affected**, add a row for each kind of record affected (Employee, Customer, Contact, Lead, Supplier, Job Applicant or User) and say which: all records, those changed between two dates, or one record.
2. Under **People**, click **Prepare Notices**. Each person becomes a Breach Notice; an email address is sent to once, and people without one are listed as **No Email**, to be told another way. If People Affected was empty, it is filled with the number.
3. Fill in Likely Consequences for People, Measures Taken and What People Can Do: the notice cannot go without them (Rule 7(1)).
4. Click **Send Notices**. Each person gets a plain-language email: what happened, when and where, what data, what it may mean for them, what the company has done, what they can do, and whom to contact. People Affected Told On is filled, and **Notices** lists each one sent.

**Breach drills**

Each quarter a **Breach Drill** is planned, with a task for the Data Protection Officer due in 60 days. Hold a tabletop exercise on a likely scenario, then record when it was held, how long the team took to a draft Board intimation, whether the 6-hour CERT-In clock would have been met, what went well and what did not, and the actions agreed; set it to **Done**.

## Records kept as evidence

The company must be able to prove notice and consent (section 6(10)); these records do that.

- **Privacy Consent**: who accepted which version of the notice, when, and when they withdrew. Nobody can edit it; the DPO, grievance officer, auditors and managers can read it.
- **Privacy Request** and **Personal Data Breach**: every change is kept in the record's history in Desk.
- **DPDP Settings**: every change is kept in its history.
- **Reminder emails**: addresses are erased after the period set in the app's Settings → Privacy, at least 365 days.

**One step for the System Manager now.** Frappe keeps sign-in records (Activity Log) for only 90 days by default, below the one year the Rules require. In Desk, open **Log Settings** and set Activity Log and Route History to at least 365 days. Access Log is not cleared unless someone adds it there; if it is added, give it at least 365 days too. Phase 6 checks this every day.

## Dashboard, registers and the monthly summary

**The dashboard.** The top of the DPDP workspace shows seven counts: open and overdue privacy requests, breaches not fully reported, consents in force, fields awaiting review, children without a parent's consent, and erasures waiting. Click one to see the records.

**This Month.** **DPDP → This Month** (on the guide page) shows what needs attention now, from a missing DPO or contact email to overdue requests, failing safeguards and processors with contract gaps, and what happened last month. The same summary is emailed to the Data Protection Officer on the first of each month (to the System Managers until a DPO is appointed).

**The six registers** (**DPDP → Registers**), each filterable by date and exportable for an auditor or the Board:

| Register | What it records |
| --- | --- |
| Personal Data Inventory | Every personal-data field, with whose data, purpose, lawful ground, retention and who receives it |
| Consent Register | Every consent: who, for what purpose, which notice version, how and by whom given, and whether withdrawn |
| Rights Request Register | Every request: when received and due, when answered, days taken, whether on time, reminders and escalations |
| Breach Register | Every breach: CERT-In within 6 hours, the Board's first intimation and the 72-hour report on time or not, people told |
| Processor Register | Every vendor: purposes, data shared, where it is stored, contract and its gaps |
| Erasure Register | Every erasure batch: why, how many records erased, kept or failed, and when |

**The compliance calendar.** The app's obligation library now has four DPDP entries, switched off: Quarterly Access Review, Quarterly Breach Drill, Annual Privacy Notice Review, and the Annual Impact Assessment and Audit (only for a Significant Data Fiduciary). A Compliance Manager adds the first three to the company in the app, so each appears in the compliance calendar with its due date, reminders and proof of completion.

## Consent through a Consent Manager

A person may give, review and withdraw consent through a Consent Manager registered with the Data Protection Board (section 6(7) to (9), Rule 4). This is switched off until the company agrees to work with one.

**Setting it up (Data Protection Officer, System Manager)**

1. Agree a shared secret with the Consent Manager (at least 32 characters), and their address for notices (https).
2. Open **DPDP → Consent Manager → New**: enter its name, Board registration number, address and the secret.
3. In **DPDP Settings → Consent Managers**, tick **Accept Consent Through Consent Managers**.
4. Give the Consent Manager the technical details below.

Each consent it sends becomes a Consent Record (How It Was Given: **Consent Manager**) against the notice in force, with its artefact reference; it cannot be edited, as with any consent. If the person withdraws it here instead (the email link, or staff), the Consent Manager is told automatically. Every call either way is in **DPDP → Consent Manager Log**. To stop working with one, set its Status to **Suspended**.

**For the Consent Manager's technical team**

Every call is an HTTPS POST with a JSON body to `https://<site>/api/method/kxcompliance.dpdpa.consent_manager.<endpoint>`, with three headers:

| Header | Value |
| --- | --- |
| X-Consent-Manager | Its name, exactly as set up here |
| X-Consent-Manager-Timestamp | The Unix time of the call; more than five minutes off is refused |
| X-Consent-Manager-Signature | Hex HMAC-SHA256 of `<timestamp>.<body>`, keyed with the shared secret |

| Endpoint | Body | Answer |
| --- | --- | --- |
| published_notices | `{}` | The notices in force: their address, version, fingerprint, and each purpose needing consent with its data and retention |
| give_consent | `artefact_id`, `principal_name`, `principal_type`, `purpose`; optionally `email`, `given_on`, `language`; for a child `given_by` = "Parent or guardian", `guardian_name`, `guardian_verification_ref` | The consent record and status; the same artefact again returns the first |
| withdraw_consent | `artefact_id`, optionally `reason` | The status, now Withdrawn |
| consent_status | `artefact_id` | Status, when given, when withdrawn |

A withdrawal made at the company is sent to `<its address>/consent-withdrawn` as `{artefact_id, withdrawn_on, how, fiduciary}`, signed the same way with headers X-Data-Fiduciary, X-Data-Fiduciary-Timestamp and X-Data-Fiduciary-Signature.

## If the company is a Significant Data Fiduciary

The government may notify a company as a Significant Data Fiduciary (section 10). It then has more duties (Rule 13), which the app supports once **Notified as a Significant Data Fiduciary** is ticked in DPDP Settings with the date and reference.

- **Data Protection Officer**: appointed, based in India and answering to the Board of Directors. Tick **The Data Protection Officer Is Based in India**.
- **Impact assessment every twelve months** (**DPDP → Impact Assessment**). A draft is made two months before one falls due. Click **Fill From the Data Map**: it lists the purposes, describes the processing, and adds a risk for each kind of sensitive data held, children's data, data stored outside India, a processor's contract gaps, data with no retention period, and each safeguard failing. Rate each risk's likelihood and impact (the rating follows), record the measures and rate it again after them. Fill in Algorithmic Software Checked (Rule 13(3)), Data Kept in India (Rule 13(4)), Significant Observations and Conclusion, then **Approve**: it can no longer change. Enter when the observations were sent to the Board.
- **Independent data audit every twelve months** (**DPDP → Data Audit**). A planned audit is made two months ahead. Name the auditor, record their declaration of independence, attach the report, list the findings and close each when fixed; mark it Completed, then enter when the observations were sent to the Board.

The daily Safeguard Check fails while the DPO is not confirmed, or the assessment or audit is overdue; This Month shows them, with any open audit findings.

## Messages you may see

| Message | What it means | What to do |
| --- | --- | --- |
| "Answer Requests Within (Days) can be at most 90, as Rule 14 of the DPDP Rules requires." | A timeline was set looser than the law allows | Enter a value within the limit shown |
| "Notice Before Erasure (Hours) must be at least 48, as Rule 8 of the DPDP Rules requires." | As above, for a minimum | Enter at least the value shown |
| "Remind After (Days) (60) must be fewer than the 30 days a request has to be answered in." | A reminder falls after the due date | Lower the reminder, or set it to 0 |
| "The reminder (80 days) must come before the escalation (60 days)." | The two reminders are in the wrong order | Make the reminder earlier than the escalation |
| "Write the response to … before marking request … Done." | A request was closed without an answer | Write the response, then close it |
| "Discovered On cannot be in the future." | The discovery time is later than now | Enter when the breach was actually found |
| "Board Reported On … cannot be before the breach was discovered." | A reporting date is earlier than discovery | Correct the date |
| "The privacy notice has changed since you opened it." | A new version was saved while you read | Read the new notice, then accept |
| "Say what you are asking for." | A request was sent without details | Describe the request |
| "… has been published and cannot change. Click New Version to change the notice." | A published notice was edited | Make a new version |
| "The purpose … is not approved." / "No personal data of … is confirmed for …" | The notice is not ready to publish | Approve the purpose; confirm its fields in the data map |
| "The purpose … does not cover …." | The purpose is not about that kind of person | Add them under Whose Data in the purpose, or choose another purpose |
| "… rests on …, not consent, so no consent is recorded for it." | Consent was recorded for a purpose with another lawful ground | No consent is needed; nothing to record |
| "A withdrawn consent stays withdrawn." | Amend was tried on a withdrawn consent | Record a new consent |
| "That code is not right." / "The code has expired. Ask for a new one." | On the privacy page, a wrong or old code | Ask for a new code |
| "Your session has ended. Verify your email again." | More than half an hour since verifying | Verify again |
| "Only a Data Steward or the Data Protection Officer applies corrections." | Apply Corrections by another role | Ask a steward or the DPO |
| "Send the notices first: people must be told before their data is erased (Rule 8)." | Erase was clicked before Send Notices | Send the notices |
| "The notice period ends at …. Erase the batch after that." | Erase was clicked too early | Wait until Erase After |
| "Nothing in … will be erased yet …" | A rule was switched on with no erasable field | Approve the purpose, set its period, and check the fields' erasure actions |

## Going live

Everything in this manual is built. What remains is the company's own work before 13 May 2027:

- **Go-Live Readiness** (on the DPDP Guide page) lists every condition, worked out from the records: Ready, Gap or Not applicable, with where to act. This Month shows how many gaps remain.
- **Training** gives each role its duties and exercises to do on a practice copy of the site.
- **Mock Audit** is the script for rehearsing a Board inquiry or audit.
- **Going Live** is the runbook: rehearsal on a copy of the live site, the move, and how to go back.

Record the dates of training, the mock audit and going live in **DPDP Settings → Go-Live**.
