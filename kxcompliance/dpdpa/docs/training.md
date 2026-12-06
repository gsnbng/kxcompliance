# Dpdpa Module — Training

Short, role-by-role training for the people who run DPDP compliance in the app. Each part says what the role is responsible for, what to do and when, and gives exercises to do on a **practice copy** of the site, never on live records. Record the date training finished in **DPDP Settings → Go-Live**.

## Everyone in the company

**What the law asks of you.** Personal data is anything that identifies a person: a name, phone number, PAN, bank account, location, photograph. Use it only for the job it was collected for, share it only with people who need it, and report anything that goes wrong at once.

**Report a breach immediately.** A breach is any loss, leak, theft or wrong change of personal data: a lost laptop, an email to the wrong person, a stolen file, a hacked account. Tell the Data Protection Officer straight away. The company has only **6 hours** to report a cyber incident to CERT-In, counted from when it is found, not from when the DPO hears of it.

**Pass on requests.** If anyone asks to see, correct or erase their data, or complains about how it is used, send them to `/privacy` on the company website, or pass the request to the grievance officer the same day.

## Data Protection Officer

**You are responsible for** the whole DPDP programme, and you are the company's contact for people and for the Data Protection Board.

| When | What | Where |
| --- | --- | --- |
| Every morning | Read notifications: new breaches, deadlines, safeguard failures | Desk notifications |
| Weekly | Look at This Month and the dashboard; chase anything overdue | DPDP → This Month |
| On each breach | Clocks: CERT-In 6 hours, Board without delay, detailed report 72 hours; notices to people | Personal Data Breach |
| When the run proposes | Review erasure batches, send notices, erase after 48 hours | Erasure Batch |
| Each quarter | Access review; breach drill | Access Review, Breach Drill |
| Each year | Review notices; if a Significant Data Fiduciary, impact assessment and independent audit | Privacy Notice, Impact Assessment, Data Audit |

**Exercises**

1. Approve a processing purpose, then publish a privacy notice for Customer that lists it.
2. Record a breach discovered an hour ago. Note the CERT-In and Board deadlines it shows, draft the Board intimation, and list the affected records.
3. Run the Safeguard Check and fix one failing item (for example, Log Settings to 365 days).
4. Apply a Field Protection on Employee, allowing HR Manager, and confirm a sales user can no longer see the bank details.

## Grievance officer

**You are responsible for** answering every request about personal data within the deadline (90 days at most), and every grievance fully: a person must come to you before they can complain to the Board.

1. Each new request reaches you as a notification. Open it under **DPDP → Privacy Request**.
2. Check the **Person** linked to it and their records; remove any that are someone else's.
3. Answer as the request asks:
   - **See my data**: Write Access Summary, check it, write the response, close.
   - **Correct my data**: list each correction; a Data Steward applies them; close.
   - **Erase my data**: ask the DPO to Prepare Erasure, then close, saying what was kept by law.
   - **Nominate someone**: check the details and close as Done.
   - **Grievance**: investigate, answer fully, close.
4. A request still open at day 60 is reminded to you; at day 80 it is escalated to the DPO.

**Exercises**

1. On the practice copy, open `/privacy`, verify an email you can read, and ask to see your data. Answer it with an access summary and check the email that arrives.
2. Record a request received by letter (Received Through: Recorded by staff) and answer it.
3. Find in the Rights Request Register how many requests were answered on time last month.

## Data Stewards

**You are responsible for** knowing what personal data your department holds and why, and for correcting people's data when they ask.

1. Open **DPDP → Personal Data Map**, filtered to your purposes or your department's record types.
2. For each **Proposed** field, check its category, whose data it is and its purpose; set **Confirmed** or **Not Personal Data**. Use Actions → Edit to do many at once.
3. Check **On Erasure** for each confirmed field: Blank, Anonymise, or **Keep (required by law)** where a law needs it kept (tax, payroll, company law).
4. When a correction request reaches you, check the change and click **Apply Corrections**.
5. Tell the DPO of any new form, spreadsheet or vendor that holds your department's personal data.

**Exercises**

1. Review ten proposed fields of your department and confirm or dismiss each.
2. Find, in the Personal Data Inventory, every sensitive field of your department and who receives it.
3. Apply a correction to a test lead's surname from a Correct my data request.

## HR

**You are responsible for** employees' and their families' data, including children's.

1. Record each employee's children, spouse and dependent parents under **DPDP → Family Member**, with dates of birth. Move what is written in Employee → Family Background into these records.
2. For each child, click **Record Consent**: the employee gives it as parent; attach the signed form.
3. When the DPO is told a child has turned 18, ask the young person for their own consent.
4. Never use family members' data for marketing, tracking or profiling.

**Exercises**

1. Record a family member aged 10 and record the parent's consent with a signed form.
2. Change a family member's date of birth so they are 18, wait for the daily run (or ask the DPO), and see the status change.

## System Manager

**You are responsible for** the technical safeguards: roles, two-factor sign-in, passwords, sessions, logs, backups and encryption, and keeping the scheduler and email running.

1. Give the DPDP roles to the people named by management, and two-factor sign-in to every privileged role.
2. Keep Log Settings at 365 days or more for Activity Log, Route History, View Log and Access Log.
3. Act on each Safeguard Check failure.
4. Keep the scheduler on, and an outgoing email account working.
