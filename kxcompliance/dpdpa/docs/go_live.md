# Dpdpa Module — Going Live

How to rehearse the move on a copy of the live site, then move, and how to go back if needed. The person doing it needs System Manager on the site and shell access to the bench. Nothing here is done on the live site until the rehearsal has passed.

## 1. Rehearse on a copy of the live site

1. **Take a full backup of the live site**, with files:
   `bench --site <live site> backup --with-files`
   If it fails on a large row, take the database dump with `--max-allowed-packet=1G` instead.
2. **Make a staging site** on a separate bench or server (never beside the live site on the same domain), and restore the backup into it:
   `bench --site <staging site> restore <database.sql.gz> --with-public-files <files> --with-private-files <files>`
3. **Stop it reaching people.** On the staging site, before anything else: `bench --site <staging site> set-config mute_emails 1`, and keep the scheduler disabled until step 6.
4. **Install the app's DPDP version**: check out the `dpdpa` branch of `kxcompliance` (or the release tag), then `bench --site <staging site> migrate` and `bench build --app kxcompliance`. Check that every patch ran: `Personal Data Field`, `Retention Rule` and the DPDP workspace exist, and the scan proposed fields.
5. **Run the tests** on the staging site: `bench --site <staging site> run-tests --module kxcompliance.dpdpa.test_<name>` for each Dpdpa test module. All must pass.
6. **Walk through the setup below** on the staging site, enable the scheduler, and leave it for a day. Check the next morning's Safeguard Check, notifications and This Month.
7. **Hold the mock audit** on the staging site.

The rehearsal passes when the tests pass, every patch has run, and Go-Live Readiness shows no gap other than those to be closed on the live site itself.

## 2. Set up (on the staging site first, then on the live site)

| Step | Who | Where |
| --- | --- | --- |
| Give the DPDP roles: DPO, grievance officer, Data Stewards, auditors | System Manager | User → Roles |
| Fill DPDP Settings: company, published contact, grievance officer and their login | DPO | DPDP Settings |
| Two-factor sign-in, password policy, lock-out, session expiry | System Manager | System Settings |
| Log Settings: Activity Log, Route History, View Log, Access Log at 365 days or more | System Manager | Log Settings |
| Review the data map | Data Stewards | Personal Data Map |
| Approve purposes with retention periods | DPO | Processing Purpose |
| Record vendors and their contracts | DPO | Data Processor |
| Publish a notice for each kind of person, in the languages needed | DPO | Privacy Notice |
| Record family members and parents' consent | HR | Family Member |
| Apply Field Protection, Employee first | DPO | Field Protection |
| Decide and switch on retention rules | DPO | Retention Rule |
| Serve the site over HTTPS; link `/privacy` from the website | System Manager | Server; website |
| Add the DPDP obligations to the company in the compliance calendar | Compliance Manager | the compliance app |

## 3. Move to the live site

1. Agree a time with low use; announce a short maintenance window.
2. Take a full backup of the live site, with files, and copy it off the server.
3. `bench --site <live site> set-maintenance-mode on`
4. Check out the tested commit of `kxcompliance`; `bench --site <live site> migrate`; `bench build --app kxcompliance`; restart the bench.
5. `bench --site <live site> set-maintenance-mode off`
6. Check: the site opens; the DPDP workspace and guide open; `/privacy` loads over HTTPS; a Safeguard Check run from its list completes.
7. Do the setup in section 2 that was not carried over, enable the scheduler, and send the first notice campaign to a small group before the rest.
8. Record **Went Live On** in DPDP Settings.

## 4. Going back

If the site does not work after step 4, and it cannot be fixed within the window:

1. `bench --site <live site> set-maintenance-mode on`
2. Check out the previous commit of `kxcompliance`.
3. Restore the backup from step 2: `bench --site <live site> restore <database.sql.gz> --with-public-files <files> --with-private-files <files>`
4. `bench build --app kxcompliance`; restart the bench; maintenance mode off.
5. Write down what went wrong, fix it on the staging site, and rehearse again.

Nothing in the DPDP module changes data it did not create, except erasure (which only the DPO starts) and Field Protection (which Undo reverses exactly), so going back loses only DPDP records made after the backup.
