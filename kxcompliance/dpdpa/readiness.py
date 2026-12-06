# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Go-Live Readiness: everything that must be true before the DPDP Rules' duties become
enforceable on 13 May 2027, worked out from the records themselves.

Each item is Ready, Gap or Not applicable, with the provision behind it and where to fix it.
Shown on the DPDP Guide page under Go-Live Readiness; its gap count is on This Month."""

import frappe
from frappe import _
from frappe.utils import add_months, cint, escape_html, get_url, getdate, today
from frappe.utils.user import get_users_with_role

from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER, DATA_STEWARD, GRIEVANCE_OFFICER

READY, GAP, NOT_APPLICABLE = "Ready", "Gap", "Not applicable"
PLACEHOLDER_DOMAINS = ("example.com", "example.org", "localhost")
ENFORCEABLE_FROM = "2027-05-13"


def item(area, requirement, status, detail, where, basis):
	return {"area": area, "requirement": requirement, "status": status, "detail": detail, "where": where, "basis": basis}


def _count(doctype, filters=None) -> int:
	return frappe.db.count(doctype, filters or {}) if frappe.db.table_exists(doctype) else 0


def _real(email: str | None) -> bool:
	"""Not empty, and not a placeholder such as admin@example.com."""
	return bool(email) and not any(email.lower().endswith("@" + domain) for domain in PLACEHOLDER_DOMAINS)


def people() -> list[dict]:
	s = frappe.get_cached_doc("DPDP Settings")
	dpo = get_users_with_role(DATA_PROTECTION_OFFICER)
	grievance = get_users_with_role(GRIEVANCE_OFFICER)
	stewards = get_users_with_role(DATA_STEWARD)
	contact = s.contact_email or s.grievance_officer_email
	return [
		item(
			_("People"),
			_("A Data Protection Officer, or a person to answer for the company, is appointed"),
			READY if dpo else GAP,
			", ".join(dpo) if dpo else _("No user has the Data Protection Officer role."),
			_("User → Roles"),
			_("s.8(9)"),
		),
		item(
			_("People"),
			_("A grievance officer is appointed and told of new requests"),
			READY if grievance and s.grievance_officer_user else GAP,
			s.grievance_officer_user or _("No Grievance Officer's Login in DPDP Settings."),
			_("DPDP Settings → Published Contact"),
			_("s.13, Rule 14"),
		),
		item(
			_("People"),
			_("Each department has a Data Steward"),
			READY if stewards else GAP,
			_("{0} Data Stewards.").format(len(stewards)),
			_("User → Roles"),
			_("s.8(1)"),
		),
		item(
			_("People"),
			_("The published contact and grievance emails are real"),
			READY if _real(contact) and _real(s.grievance_officer_email) else GAP,
			_("Contact: {0}; grievance officer: {1}.").format(contact or "-", s.grievance_officer_email or "-"),
			_("DPDP Settings → Published Contact"),
			_("s.8(9), Rule 9"),
		),
	]


def knowing_the_data() -> list[dict]:
	proposed = _count("Personal Data Field", {"status": "Proposed", "field_missing": 0})
	reviewed = _count("Personal Data Field", {"status": ("!=", "Proposed"), "field_missing": 0})
	drafts = _count("Processing Purpose", {"status": "Draft"})
	Purpose = frappe.qb.DocType("Processing Purpose")
	no_period = (
		frappe.qb.from_(Purpose)
		.select(Purpose.name)
		.where((Purpose.status != "Retired") & (Purpose.retention_period.isnull() | (Purpose.retention_period <= 0)))
		.run(pluck=True)
	)
	processors = _count("Data Processor", {"status": "Active"})
	gaps = _count("Data Processor", {"status": "Active", "gaps": ("is", "set")})
	return [
		item(
			_("Knowing the data"),
			_("Every proposed personal-data field is reviewed"),
			READY if reviewed and not proposed else GAP,
			_("{0} reviewed, {1} waiting.").format(reviewed, proposed),
			_("DPDP → Personal Data Map"),
			_("s.8(1)"),
		),
		item(
			_("Knowing the data"),
			_("Every processing purpose is approved"),
			READY if not drafts else GAP,
			_("{0} still drafts.").format(drafts),
			_("DPDP → Processing Purpose"),
			_("s.4, s.5"),
		),
		item(
			_("Knowing the data"),
			_("Every purpose has a retention period"),
			READY if not no_period else GAP,
			", ".join(no_period) or _("All set."),
			_("DPDP → Processing Purpose"),
			_("s.8(7)"),
		),
		item(
			_("Knowing the data"),
			_("Vendors that process personal data are recorded, with complete contracts"),
			READY if processors and not gaps else GAP,
			_("{0} active, {1} with contract gaps.").format(processors, gaps)
			if processors
			else _("None recorded: record each vendor, or confirm there are none."),
			_("DPDP → Data Processor"),
			_("s.8(2)"),
		),
	]


def telling_people() -> list[dict]:
	Field = frappe.qb.DocType("Personal Data Field")
	whose = set(
		frappe.qb.from_(Field)
		.select(Field.data_principal_type)
		.where((Field.status == "Confirmed") & Field.data_principal_type.isnotnull())
		.distinct()
		.run(pluck=True)
	)
	published = set(frappe.get_all("Privacy Notice", {"status": "Published"}, pluck="data_principal_type"))
	missing = sorted(whose - published)
	told = {
		frappe.db.get_value("Privacy Notice", n, "data_principal_type")
		for n in frappe.get_all("Notice Campaign", {"status": "Sent"}, pluck="privacy_notice")
	}
	untold = sorted(published - told)
	children = _count("Family Member", {"is_minor": 1, "consent_status": ("!=", "Given")})
	recorded = _count("Family Member", {"is_minor": 1})
	s = frappe.get_cached_doc("DPDP Settings")
	page_open = cint(s.privacy_page_enabled) and get_url().startswith("https://")
	managers = _count("Consent Manager", {"status": "Active"})
	if not whose:
		notice_detail = _("No confirmed personal data yet.")
	elif missing:
		notice_detail = _("Missing for: {0}.").format(", ".join(missing))
	else:
		notice_detail = _("{0} published.").format(len(published))
	return [
		item(
			_("Notice and consent"),
			_("A notice is published for each kind of person whose data is held"),
			READY if whose and not missing else GAP,
			notice_detail,
			_("DPDP → Privacy Notice"),
			_("s.5, Rule 3"),
		),
		item(
			_("Notice and consent"),
			_("People whose data was already held are sent the notice"),
			READY if published and not untold else GAP,
			(_("Not yet sent for: {0}.").format(", ".join(untold)) if untold else _("Sent for every notice."))
			if published
			else _("No notice published yet."),
			_("DPDP → Notice Campaign"),
			_("s.5(2)"),
		),
		item(
			_("Notice and consent"),
			_("Children's data has a parent's verifiable consent"),
			(READY if not children else GAP) if recorded else NOT_APPLICABLE,
			_("{0} of {1} children without it.").format(children, recorded)
			if recorded
			else _("No children recorded. If the company holds children's data, record it under Family Member."),
			_("DPDP → Family Member"),
			_("s.9, Rule 10"),
		),
		item(
			_("Rights"),
			_("The public privacy page is open, over HTTPS"),
			READY if page_open else GAP,
			_("{0}; page {1}.").format(
				get_url("/privacy"), _("open") if cint(s.privacy_page_enabled) else _("closed")
			),
			_("DPDP Settings → Privacy Page; the site's certificate"),
			_("s.11 to 14, Rule 14"),
		),
		item(
			_("Consent Managers"),
			_("An active Consent Manager is set up"),
			(READY if managers else GAP) if cint(s.consent_manager_enabled) else NOT_APPLICABLE,
			_("{0} active.").format(managers) if cint(s.consent_manager_enabled) else _("Switched off in DPDP Settings."),
			_("DPDP → Consent Manager"),
			_("Rule 4"),
		),
	]


def safeguards_and_records() -> list[dict]:
	from frappe.utils.scheduler import is_scheduler_disabled

	from kxcompliance.dpdpa import safeguards

	latest = frappe.get_all("Safeguard Check", fields=["name", "failures"], order_by="creation desc", limit=1)
	logs = safeguards.check_logs()
	quarter_ago = add_months(today(), -3)
	drills = _count("Breach Drill", {"status": "Done", "drill_date": (">=", quarter_ago)})
	reviews = _count("Access Review", {"status": "Completed", "completed_on": (">=", quarter_ago)})
	rules = _count("Retention Rule", {"enabled": 1})
	sending = frappe.db.exists("Email Account", {"enable_outgoing": 1, "default_outgoing": 1})
	scheduler_off = is_scheduler_disabled(verbose=False)
	return [
		item(
			_("Safeguards"),
			_("The daily Safeguard Check passes"),
			READY if latest and not latest[0].failures else GAP,
			_("Latest {0}: {1} failing.").format(latest[0].name, latest[0].failures) if latest else _("Never run."),
			_("DPDP → Safeguard Check"),
			_("s.8(5), Rule 6"),
		),
		item(
			_("Safeguards"),
			_("Logs are kept a year"),
			READY if logs["status"] == "Pass" else GAP,
			logs["finding"],
			_("Log Settings"),
			_("Rules 6 and 8"),
		),
		item(
			_("Safeguards"),
			_("A breach drill was held this quarter"),
			READY if drills else GAP,
			_("{0} in the last three months.").format(drills),
			_("DPDP → Breach Drill"),
			_("s.8(6), Rule 7"),
		),
		item(
			_("Safeguards"),
			_("An access review was completed this quarter"),
			READY if reviews else GAP,
			_("{0} in the last three months.").format(reviews),
			_("DPDP → Access Review"),
			_("Rule 6"),
		),
		item(
			_("Retention"),
			_("Retention rules are switched on where data outlives its purpose"),
			READY if rules else GAP,
			_("{0} switched on.").format(rules),
			_("DPDP → Retention Rule"),
			_("s.8(7), Rule 8"),
		),
		item(
			_("System"),
			_("Scheduled jobs run (daily checks, clocks, reminders)"),
			GAP if scheduler_off else READY,
			_("The scheduler is off.") if scheduler_off else _("The scheduler is on."),
			_("bench --site <site> enable-scheduler"),
			_("Rules 7 and 14"),
		),
		item(
			_("System"),
			_("The site sends email"),
			READY if sending else GAP,
			sending or _("No default outgoing Email Account."),
			_("Email Account"),
			_("Rules 3, 7 and 8"),
		),
	]


def significant() -> list[dict]:
	from kxcompliance.dpdpa import sdf

	if not sdf.is_sdf():
		return [
			item(
				_("Significant Data Fiduciary"),
				_("Impact assessment, independent audit and DPO in India"),
				NOT_APPLICABLE,
				_("Not notified as a Significant Data Fiduciary."),
				_("DPDP Settings"),
				_("s.10, Rule 13"),
			)
		]
	return [
		item(
			_("Significant Data Fiduciary"),
			row["check"],
			READY if row["status"] == "Pass" else GAP,
			row["finding"],
			row["fix"] or _("DPDP"),
			row["basis"],
		)
		for row in sdf.checks()
	]


def going_live() -> list[dict]:
	s = frappe.get_cached_doc("DPDP Settings")
	live = bool(s.go_live_on) and getdate(s.go_live_on) <= getdate(ENFORCEABLE_FROM)
	return [
		item(
			_("Going live"),
			_("Officers, stewards and HR are trained"),
			READY if s.training_completed_on else GAP,
			str(s.training_completed_on or _("Not recorded.")),
			_("DPDP Settings → Go-Live"),
			_("s.8(5)"),
		),
		item(
			_("Going live"),
			_("A mock audit has been held"),
			READY if s.mock_audit_on else GAP,
			str(s.mock_audit_on or _("Not recorded.")),
			_("DPDP Settings → Go-Live"),
			_("s.27, s.28"),
		),
		item(
			_("Going live"),
			_("The DPDP processes are live before 13 May 2027"),
			READY if live else GAP,
			str(s.go_live_on or _("Not recorded.")),
			_("DPDP Settings → Go-Live"),
			_("Rule 1 (commencement)"),
		),
	]


def items() -> list[dict]:
	return [*people(), *knowing_the_data(), *telling_people(), *safeguards_and_records(), *significant(), *going_live()]


def gaps() -> int:
	return sum(1 for row in items() if row["status"] == GAP)


def readiness_html() -> str:
	e = escape_html
	rows = items()
	ready = sum(1 for r in rows if r["status"] == READY)
	applicable = sum(1 for r in rows if r["status"] != NOT_APPLICABLE)
	colours = {READY: "green", GAP: "red", NOT_APPLICABLE: "gray"}
	parts = [
		f"<h3>{e(_('Go-Live Readiness'))}</h3>",
		"<p>" + e(_("{0} of {1} ready. Every gap must be closed before 13 May 2027.").format(ready, applicable)) + "</p>",
		"<table class='table table-bordered'><tr>"
		+ "".join(f"<th>{e(h)}</th>" for h in (_("Area"), _("Requirement"), _("Status"), _("Found"), _("Where"), _("Why")))
		+ "</tr>",
	]
	for r in rows:
		parts.append(
			"<tr>"
			+ f"<td>{e(r['area'])}</td><td>{e(r['requirement'])}</td>"
			+ f"<td><span class='indicator-pill {colours[r['status']]}'>{e(_(r['status']))}</span></td>"
			+ f"<td>{e(str(r['detail']))}</td><td>{e(r['where'])}</td><td>{e(r['basis'])}</td>"
			+ "</tr>"
		)
	parts.append("</table>")
	return "\n".join(parts)
