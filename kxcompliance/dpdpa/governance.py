# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The monthly management summary: what happened last month, and what needs attention now.

It is emailed to the Data Protection Officer on the first of each month (to the System Managers
until a DPO is appointed), and can be read at any time on the DPDP Guide page under This Month."""

import frappe
from frappe import _
from frappe.utils import add_months, date_diff, escape_html, get_first_day, getdate, today
from frappe.utils.user import get_users_with_role

from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

ENFORCEABLE_FROM = "2027-05-13"  # Rules 3, 5 to 16, 22 and 23 of the DPDP Rules, 2025


def _count(doctype, filters=None) -> int:
	return frappe.db.count(doctype, filters or {}) if frappe.db.table_exists(doctype) else 0


def last_month() -> tuple:
	end = get_first_day(today())
	return add_months(end, -1), end


def activity(start, end) -> list[tuple[str, int]]:
	between = ("between", (start, add_months(start, 1)))
	within = {"creation": ("between", (start, end))}
	return [
		(_("Requests received"), _count("Privacy Request", {"received_on": between})),
		(_("Requests answered"), _count("Privacy Request", {"closed_on": between})),
		(_("Consents given"), _count("Consent Record", {"docstatus": ("!=", 0), "given_on": between})),
		(_("Consents withdrawn"), _count("Consent Record", {"withdrawn_on": between})),
		(_("Breaches recorded"), _count("Personal Data Breach", {"discovered_on": between})),
		(_("Records erased"), _count("Erasure Item", {"status": "Erased", "erased_on": between})),
		(_("Safeguard checks failing"), _count("Safeguard Check", {**within, "failures": (">", 0)})),
	]


def attention() -> list[tuple[str, int, str]]:
	"""(what, how many, where to act); only what needs action is shown."""
	settings = frappe.get_cached_doc("DPDP Settings")
	latest = frappe.get_all("Safeguard Check", fields=["name", "failures"], order_by="creation desc", limit=1)
	items = [
		(
			_("No Data Protection Officer appointed"),
			int(not get_users_with_role(DATA_PROTECTION_OFFICER)),
			_("User → Roles"),
		),
		(
			_("No published contact email"),
			int(not (settings.contact_email or settings.grievance_officer_email)),
			_("DPDP Settings"),
		),
		(
			_("Requests open past their due date"),
			_count("Privacy Request", {"status": ("in", ("Open", "In Progress")), "due_by": ("<", today())}),
			_("Privacy Request"),
		),
		(
			_("Breaches not fully reported"),
			_count("Personal Data Breach", {"status": ("!=", "Reported")}),
			_("Personal Data Breach"),
		),
		(
			_("Safeguard checks failing today"),
			latest[0].failures if latest else 0,
			_("Safeguard Check"),
		),
		(
			_("Children without a parent's consent"),
			_count("Family Member", {"is_minor": 1, "consent_status": ("!=", "Given")}),
			_("Family Member"),
		),
		(
			_("Fields awaiting a steward's review"),
			_count("Personal Data Field", {"status": "Proposed"}),
			_("Personal Data Map"),
		),
		(_("Purposes not yet approved"), _count("Processing Purpose", {"status": "Draft"}), _("Processing Purpose")),
		(
			_("Purposes without a retention period"),
			_count("Processing Purpose", {"status": ("!=", "Retired"), "retention_period": ("in", (0, None))}),
			_("Processing Purpose"),
		),
		(
			_("Processors with contract gaps"),
			_count("Data Processor", {"status": "Active", "gaps": ("is", "set")}),
			_("Data Processor"),
		),
		(
			_("Erasure batches waiting"),
			_count("Erasure Batch", {"status": ("in", ("Proposed", "Notices Sent"))}),
			_("Erasure Batch"),
		),
		(_("Access reviews open"), _count("Access Review", {"status": "Open"}), _("Access Review")),
		(
			_("Breach drills past their date"),
			_count("Breach Drill", {"status": "Planned", "due_by": ("<", today())}),
			_("Breach Drill"),
		),
	]
	from kxcompliance.dpdpa import sdf

	items += sdf.attention()
	from kxcompliance.dpdpa import readiness

	items.append((_("Go-live gaps"), readiness.gaps(), _("DPDP → Go-Live Readiness")))
	return [item for item in items if item[1]]


def status_html() -> str:
	e = escape_html
	start, end = last_month()
	days_left = date_diff(getdate(ENFORCEABLE_FROM), getdate(today()))
	parts = [f"<h3>{e(_('DPDP compliance: where we stand'))}</h3>"]
	if days_left > 0:
		parts.append(
			"<p>"
			+ e(_("{0} days until the DPDP Rules' duties become enforceable on 13 May 2027.").format(days_left))
			+ "</p>"
		)
	todo = attention()
	parts.append(f"<h4>{e(_('Needs attention now'))}</h4>")
	if todo:
		parts.append(
			"<table class='table table-bordered'><tr>"
			+ "".join(f"<th>{e(h)}</th>" for h in (_("What"), _("How many"), _("Where")))
			+ "</tr>"
			+ "".join(f"<tr><td>{e(a)}</td><td>{b}</td><td>{e(c)}</td></tr>" for a, b, c in todo)
			+ "</table>"
		)
	else:
		parts.append(f"<p>{e(_('Nothing is waiting.'))}</p>")
	parts.append(f"<h4>{e(_('Last month ({0})').format(getdate(start).strftime('%B %Y')))}</h4>")
	parts.append(
		"<table class='table table-bordered'>"
		+ "".join(f"<tr><td>{e(a)}</td><td>{b}</td></tr>" for a, b in activity(start, end))
		+ "</table>"
	)
	return "\n".join(parts)


def recipients() -> list[str]:
	users = get_users_with_role(DATA_PROTECTION_OFFICER) or get_users_with_role("System Manager")
	return [email for email in (frappe.db.get_value("User", u, "email") for u in users) if email]


def run_monthly():
	to = recipients()
	if not to:
		return
	frappe.sendmail(
		recipients=to,
		subject=_("DPDP monthly summary: {0}").format(getdate(last_month()[0]).strftime("%B %Y")),
		message=status_html(),
	)
