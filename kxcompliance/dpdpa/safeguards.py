# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The daily Safeguard Check: whether the site keeps the reasonable security safeguards that
section 8(5) and Rule 6 require (access control, logs kept a year, encryption, oversight).

It reads settings and changes nothing; each finding says how to fix it. The Data Protection Officer
is told when more checks fail than the day before."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, get_url, now_datetime

from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER, DPDP_AUDITOR, GRIEVANCE_OFFICER

CHECK = "Safeguard Check"
PASS, WARN, FAIL = "Pass", "Warn", "Fail"
PRIVILEGED_ROLES = ("System Manager", DATA_PROTECTION_OFFICER, GRIEVANCE_OFFICER, "HR Manager", "Accounts Manager")
LOGS = ("Activity Log", "Route History", "View Log", "Access Log")
MAX_SYSTEM_MANAGERS = 3
DORMANT_DAYS = 90
TABLE_TYPES = ("Table", "Table MultiSelect")
ACCESS = _("Rule 6: access control")
ENCRYPTION = _("Rule 6: encryption")
OVERSIGHT = _("Rule 6: organisational measures")
LOGGING = _("Rule 6: logs and monitoring")


def sensitive_doctypes() -> list[str]:
	"""Record types holding confirmed sensitive personal data, a child table counting as its parent."""
	Field = frappe.qb.DocType("Personal Data Field")
	found = (
		frappe.qb.from_(Field)
		.select(Field.reference_doctype)
		.where((Field.status == "Confirmed") & (Field.sensitive == 1) & (Field.field_missing == 0))
		.distinct()
		.run(pluck=True)
	)
	result = set()
	DocField = frappe.qb.DocType("DocField")
	for doctype in found:
		if not frappe.get_meta(doctype).istable:
			result.add(doctype)
			continue
		result.update(
			frappe.qb.from_(DocField)
			.select(DocField.parent)
			.where((DocField.options == doctype) & DocField.fieldtype.isin(TABLE_TYPES))
			.run(pluck=True)
		)
	return sorted(result)


def result(check, status, finding, fix="", basis=ACCESS):
	return {"check": check, "status": status, "finding": finding, "fix": fix, "basis": basis}


def check_two_factor(system):
	name = _("Two-factor sign-in")
	fix = _(
		"In System Settings → Login, turn on two-factor authentication; then tick Two Factor Authentication "
		"on each role listed."
	)
	roles = [r for r in PRIVILEGED_ROLES if frappe.db.exists("Role", r)]
	if not cint(system.enable_two_factor_auth):
		return result(name, FAIL, _("Two-factor sign-in is off for everyone."), fix)
	missing = [r for r in roles if not frappe.db.get_value("Role", r, "two_factor_auth")]
	if missing:
		return result(name, WARN, _("Not required for: {0}.").format(", ".join(missing)), fix)
	return result(name, PASS, _("Required for {0}.").format(", ".join(roles)))


def check_passwords(system):
	name = _("Password strength")
	score = cint(system.minimum_password_score)
	fix = _("In System Settings → Password, turn on the password policy with a minimum score of 3 or 4.")
	if not cint(system.enable_password_policy):
		return result(name, FAIL, _("No password policy."), fix)
	if score < 3:
		return result(name, WARN, _("Minimum score is {0} of 4.").format(score), fix)
	return result(name, PASS, _("Minimum score {0} of 4.").format(score))


def check_lockout(system):
	name = _("Lock-out after wrong passwords")
	attempts = cint(system.allow_consecutive_login_attempts)
	if not attempts:
		return result(
			name,
			FAIL,
			_("Wrong passwords can be tried without limit."),
			_("In System Settings → Login, set Allow Consecutive Login Attempts (for example 5)."),
		)
	return result(
		name,
		PASS,
		_("Locked for {0} seconds after {1} wrong tries.").format(cint(system.allow_login_after_fail), attempts),
	)


def check_sessions(system):
	name = _("Session length")
	hours = cint((system.session_expiry or "0:0").split(":")[0])
	status = PASS if hours <= 12 else WARN if hours <= 24 else FAIL
	fix = "" if status == PASS else _("In System Settings → Login, set Session Expiry to 12:00 or less.")
	return result(name, status, _("Idle sessions end after {0}.").format(system.session_expiry), fix)


def check_logs():
	name = _("Logs kept a year")
	basis = _("Rules 6 and 8: logs kept one year")
	needed = cint(frappe.db.get_single_value("DPDP Settings", "log_retention_days")) or 365
	kept = {row.ref_doctype: cint(row.days) for row in frappe.get_single("Log Settings").logs_to_clear}
	short = [f"{log} ({kept[log]} days)" for log in LOGS if log in kept and kept[log] < needed]
	if short:
		return result(
			name,
			FAIL,
			_("Cleared too soon: {0}.").format(", ".join(short)),
			_("In Log Settings, set each of them to at least {0} days.").format(needed),
			basis,
		)
	return result(name, PASS, _("Sign-in, page and view logs are kept at least {0} days.").format(needed), basis=basis)


def check_backups():
	name = _("Encrypted backups")
	if frappe.conf.get("backup_encryption_key"):
		return result(name, PASS, _("Backups are encrypted."), basis=ENCRYPTION)
	return result(
		name,
		WARN,
		_("Backups are not encrypted."),
		_("Ask the server administrator to set backup_encryption_key in the site configuration."),
		ENCRYPTION,
	)


def check_https():
	name = _("Encrypted connections")
	url = get_url()
	if url.startswith("https://"):
		return result(name, PASS, _("The site is served over HTTPS."), basis=ENCRYPTION)
	return result(
		name,
		WARN,
		_("The site's address is {0}.").format(url),
		_("Serve the site over HTTPS with a certificate, and set host_name to the https address."),
		ENCRYPTION,
	)


def enabled_users(role: str) -> list[str]:
	User = frappe.qb.DocType("User")
	HasRole = frappe.qb.DocType("Has Role")
	return (
		frappe.qb.from_(HasRole)
		.join(User)
		.on(User.name == HasRole.parent)
		.select(User.name)
		.where(
			(HasRole.role == role)
			& (HasRole.parenttype == "User")
			& (User.enabled == 1)
			& (User.name != "Administrator")
		)
		.distinct()
		.run(pluck=True)
	)


def check_system_managers():
	name = _("System Managers")
	users = enabled_users("System Manager")
	if len(users) > MAX_SYSTEM_MANAGERS:
		return result(
			name,
			WARN,
			_("{0} people can change anything: {1}.").format(len(users), ", ".join(sorted(users))),
			_("Keep System Manager to at most {0} people; give others narrower roles.").format(MAX_SYSTEM_MANAGERS),
		)
	return result(name, PASS, _("{0} System Managers.").format(len(users)))


def check_dormant():
	name = _("Dormant accounts")
	User = frappe.qb.DocType("User")
	cutoff = add_days(now_datetime(), -DORMANT_DAYS)
	dormant = sorted(
		frappe.qb.from_(User)
		.select(User.name)
		.where(
			(User.enabled == 1)
			& (User.user_type == "System User")
			& User.name.notin(("Administrator", "Guest"))
			& (User.last_active.isnull() | (User.last_active < cutoff))
		)
		.run(pluck=True)
	)
	if dormant:
		shown = ", ".join(dormant[:20]) + (" …" if len(dormant) > 20 else "")
		return result(
			name,
			WARN,
			_("{0} enabled users have not signed in for {1} days: {2}.").format(len(dormant), DORMANT_DAYS, shown),
			_("Disable the accounts no longer needed."),
		)
	return result(name, PASS, _("Every enabled user has signed in within {0} days.").format(DORMANT_DAYS))


def check_developer_tools():
	found = []
	if frappe.conf.get("developer_mode"):
		found.append(
			result(
				_("Developer mode"),
				FAIL,
				_("Developer mode is on: a System Manager can change the system's code."),
				_("Turn developer_mode off in the site configuration of a live site."),
				OVERSIGHT,
			)
		)
	if frappe.conf.get("server_script_enabled"):
		count = frappe.db.count("Server Script", {"disabled": 0})
		found.append(
			result(
				_("Server scripts"),
				WARN,
				_("Server scripts are allowed; {0} are enabled.").format(count),
				_("Review each enabled server script, or turn server_script_enabled off."),
				OVERSIGHT,
			)
		)
	return found or [result(_("Developer tools"), PASS, _("Developer mode and server scripts are off."), basis=OVERSIGHT)]


def check_children():
	name = _("Children's data has a parent's consent")
	if not frappe.db.table_exists("Family Member"):
		return result(name, PASS, _("No family members recorded."), basis=_("Section 9"))
	waiting = frappe.db.count("Family Member", {"is_minor": 1, "consent_status": ("!=", "Given")})
	if waiting:
		return result(
			name,
			FAIL,
			_("{0} children under 18 have no parent's consent in force.").format(waiting),
			_("Open Family Member, filter Under 18, and record each parent's consent (Record Consent)."),
			_("Section 9, Rule 10"),
		)
	return result(name, PASS, _("Every child recorded has a parent's consent in force."), basis=_("Section 9, Rule 10"))


def check_view_logging():
	name = _("Views of sensitive records logged")
	untracked = [d for d in sensitive_doctypes() if not frappe.get_meta(d).track_views]
	if untracked:
		return result(
			name,
			WARN,
			_("Opening these is not logged: {0}.").format(", ".join(untracked)),
			_("Add a Field Protection for each with Log Who Opens Each Record ticked, and apply it."),
			LOGGING,
		)
	return result(name, PASS, _("Every record type with sensitive data logs who opens it."), basis=LOGGING)


def checks() -> list[dict]:
	system = frappe.get_single("System Settings")
	return [
		check_two_factor(system),
		check_passwords(system),
		check_lockout(system),
		check_sessions(system),
		check_logs(),
		check_backups(),
		check_https(),
		check_system_managers(),
		check_dormant(),
		*check_developer_tools(),
		check_view_logging(),
		check_children(),
		*sdf_checks(),
	]


def sdf_checks() -> list[dict]:
	from kxcompliance.dpdpa import sdf

	return sdf.checks()


def run() -> str:
	results = checks()
	counts = {s: sum(r["status"] == s for r in results) for s in (PASS, WARN, FAIL)}
	overall = "Failures" if counts[FAIL] else "Warnings" if counts[WARN] else "Pass"
	previous = frappe.get_all(CHECK, fields=["failures"], order_by="creation desc", limit=1)
	doc = frappe.get_doc(
		{
			"doctype": CHECK,
			"checked_on": now_datetime(),
			"result": overall,
			"passed": counts[PASS],
			"warnings": counts[WARN],
			"failures": counts[FAIL],
			"results": results,
		}
	).insert(ignore_permissions=True)
	if counts[FAIL] and (not previous or counts[FAIL] > cint(previous[0].failures)):
		from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification
		from frappe.utils.user import get_users_with_role

		users = get_users_with_role(DATA_PROTECTION_OFFICER) or get_users_with_role("System Manager")
		if users:
			enqueue_create_notification(
				users,
				{
					"type": "Alert",
					"document_type": CHECK,
					"document_name": doc.name,
					"subject": _("Safeguard check {0}: {1} failed.").format(doc.name, counts[FAIL]),
				},
			)
	return doc.name


def run_daily():
	run()


@frappe.whitelist()
def run_now() -> str:
	# Checked here, not with frappe.only_for, which lets everyone through in tests.
	if {"System Manager", DATA_PROTECTION_OFFICER, DPDP_AUDITOR}.isdisjoint(frappe.get_roles()):
		raise frappe.PermissionError(_("Only the Data Protection Officer or an auditor can run the check."))
	return run()
