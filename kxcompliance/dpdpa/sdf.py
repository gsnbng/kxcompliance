# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The duties of a Significant Data Fiduciary (section 10, Rule 13), for a company the government
has notified as one: tick Notified as a Significant Data Fiduciary in DPDP Settings.

- A Data Protection Impact Assessment every twelve months: what is processed and why, the risks to
  people's rights rated before and after the measures, due diligence on algorithmic software
  (Rule 13(3)) and data kept in India (Rule 13(4)). It can be drafted from the data map.
- An audit by an independent data auditor every twelve months, with its findings followed to
  closure.
- The significant observations of both sent to the Board (Rule 13(2)).
- A Data Protection Officer based in India, answering to the Board of Directors (section 10(2)(a)).

When the company is one, each month the next assessment and audit are drafted if due within 60
days, and the daily Safeguard Check fails while either is overdue."""

import frappe
from frappe import _
from frappe.utils import add_days, add_months, cint, getdate, now_datetime, today
from frappe.utils.user import get_users_with_role

from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

DPIA = "Data Protection Impact Assessment"
AUDIT = "Data Audit"
SCORE = {"Low": 1, "Medium": 2, "High": 3}
APPROVERS = ("System Manager", DATA_PROTECTION_OFFICER)
DRAFT_AHEAD_DAYS = 60


def is_sdf() -> bool:
	return bool(cint(frappe.db.get_single_value("DPDP Settings", "is_sdf")))


def rating(likelihood: str | None, impact: str | None) -> str | None:
	if not (likelihood and impact):
		return None
	score = SCORE[likelihood] * SCORE[impact]
	return "High" if score >= 6 else "Medium" if score >= 3 else "Low"


def next_due(period_to) -> str:
	return add_months(getdate(period_to), 12)


# Drafting an assessment from what the company holds ---------------------------------------------


def risks_from_the_map() -> list[dict]:
	"""Risks the records already show: sensitive data held, children, data abroad, weak contracts,
	data kept without a period, and safeguards failing."""
	risks = []
	Field = frappe.qb.DocType("Personal Data Field")
	sensitive = (
		frappe.qb.from_(Field)
		.select(Field.category, Field.processing_purpose, Field.field_label)
		.where((Field.status == "Confirmed") & (Field.sensitive == 1) & (Field.field_missing == 0))
		.run()
	)
	by_category: dict[tuple, list[str]] = {}
	for category, purpose, label in sensitive:
		by_category.setdefault((category, purpose), []).append(label)
	for (category, purpose), labels in sorted(by_category.items(), key=lambda kv: (kv[0][0] or "", kv[0][1] or "")):
		risks.append(
			{
				"risk": _("{0} ({1}) could be seen or misused by someone who should not have it, causing loss, fraud or discrimination.").format(
					category, ", ".join(sorted(set(labels))[:8])
				),
				"processing_purpose": purpose,
				"likelihood": "Medium",
				"impact": "High",
			}
		)
	if frappe.db.table_exists("Family Member"):
		children = frappe.db.count("Family Member", {"is_minor": 1})
		if children:
			waiting = frappe.db.count("Family Member", {"is_minor": 1, "consent_status": ("!=", "Given")})
			risks.append(
				{
					"risk": _("Data of {0} children is held; {1} without a parent's verifiable consent (section 9).").format(
						children, waiting
					),
					"likelihood": "High" if waiting else "Low",
					"impact": "High",
				}
			)
	for name, location in frappe.get_all(
		"Data Processor", {"status": "Active", "cross_border": 1}, ["name", "data_location"], as_list=True
	):
		risks.append(
			{
				"risk": _("{0} keeps personal data outside India ({1}), beyond Indian enforcement.").format(name, location),
				"likelihood": "Medium",
				"impact": "Medium",
			}
		)
	for name, gaps in frappe.get_all(
		"Data Processor", {"status": "Active", "gaps": ("is", "set")}, ["name", "gaps"], as_list=True
	):
		risks.append(
			{
				"risk": _("{0}'s contract lacks: {1}.").format(name, gaps.replace("\n", "; ")),
				"likelihood": "Medium",
				"impact": "High",
			}
		)
	Purpose = frappe.qb.DocType("Processing Purpose")
	for name in (
		frappe.qb.from_(Purpose)
		.select(Purpose.name)
		.where((Purpose.status != "Retired") & (Purpose.retention_period.isnull() | (Purpose.retention_period <= 0)))
		.run(pluck=True)
	):
		risks.append(
			{
				"risk": _("Data for {0} has no retention period, so it may be kept longer than needed (section 8(7)).").format(name),
				"processing_purpose": name,
				"likelihood": "High",
				"impact": "Medium",
			}
		)
	latest = frappe.get_all("Safeguard Check", order_by="creation desc", limit=1, pluck="name")
	if latest:
		for check, finding in frappe.get_all(
			"Safeguard Check Result",
			{"parent": latest[0], "parenttype": "Safeguard Check", "status": "Fail"},
			["check", "finding"],
			as_list=True,
		):
			risks.append(
				{"risk": _("Safeguard failing: {0}. {1}").format(check, finding), "likelihood": "Medium", "impact": "High"}
			)
	for risk in risks:
		risk["found_by"] = "Data map"
		risk["rating"] = rating(risk["likelihood"], risk["impact"])
	return risks


def processing_description() -> str:
	from frappe.utils import escape_html

	from kxcompliance.dpdpa.notice import processors_for
	from kxcompliance.dpdpa.report.personal_data_inventory.personal_data_inventory import get_rows

	rows = get_rows(frappe._dict(status="Confirmed"))
	by_purpose: dict[str, dict] = {}
	for row in rows:
		entry = by_purpose.setdefault(row.processing_purpose or _("No purpose"), {"whose": set(), "data": set()})
		entry["whose"].add(row.data_principal_type or "")
		entry["data"].add(row.category or "")
	if not by_purpose:
		return "<p>" + escape_html(_("No personal data is confirmed in the data map yet.")) + "</p>"
	items = []
	for purpose, entry in sorted(by_purpose.items()):
		shared = processors_for(purpose)
		items.append(
			"<li>"
			+ escape_html(
				_("{0}: {1} of {2}; shared with {3}.").format(
					purpose,
					", ".join(sorted(filter(None, entry["data"]))),
					", ".join(sorted(filter(None, entry["whose"]))),
					"; ".join(shared) or _("nobody outside the company"),
				)
			)
			+ "</li>"
		)
	return "<ul>" + "".join(items) + "</ul>"


@frappe.whitelist()
def fill_from_map(name: str) -> int:
	doc = frappe.get_doc(DPIA, name)
	doc.check_permission("write")
	if doc.status != "Draft":
		frappe.throw(_("Only a draft assessment can be filled."))
	if not doc.purposes:
		for purpose in frappe.get_all("Processing Purpose", {"status": ("!=", "Retired")}, pluck="name", order_by="name"):
			doc.append("purposes", {"processing_purpose": purpose})
	if not (doc.processing_description or "").strip():
		doc.processing_description = processing_description()
	have = {(row.risk or "").strip() for row in doc.risks}
	added = 0
	for risk in risks_from_the_map():
		if risk["risk"] not in have:
			doc.append("risks", risk)
			added += 1
	doc.save()
	return added


@frappe.whitelist()
def approve(name: str):
	doc = frappe.get_doc(DPIA, name)
	doc.check_permission("write")
	# Checked here, not with frappe.only_for, which lets everyone through in tests.
	if set(APPROVERS).isdisjoint(frappe.get_roles()):
		raise frappe.PermissionError(_("Only the Data Protection Officer approves an impact assessment."))
	missing = [
		label
		for field, label in (
			("risks", _("Risks")),
			("algorithmic_due_diligence", _("Algorithmic Software Checked")),
			("significant_observations", _("Significant Observations")),
			("conclusion", _("Conclusion")),
		)
		if not doc.get(field)
	]
	unmitigated = [row.idx for row in doc.risks if not (row.measures and row.residual_rating)]
	if unmitigated:
		missing.append(_("measures and the rating after them for risks {0}").format(", ".join(map(str, unmitigated))))
	if missing:
		frappe.throw(_("Before approving, fill in: {0}.").format("; ".join(missing)), title=_("Not Ready"))
	doc.status = "Approved"
	doc.approved_by = frappe.session.user
	doc.approved_on = now_datetime()
	doc.save()


# Every twelve months -----------------------------------------------------------------------------


def latest(doctype: str, done: tuple) -> frappe._dict | None:
	found = frappe.get_all(
		doctype, {"status": ("in", done)}, ["name", "period_to", "due_by"], order_by="period_to desc", limit=1
	)
	return found[0] if found else None


def overdue(doctype: str, done: tuple) -> bool:
	last = latest(doctype, done)
	return not last or getdate(last.due_by) < getdate(today())


def draft_due(doctype: str, done: tuple, open_states: tuple, values: dict) -> str | None:
	last = latest(doctype, done)
	if last and getdate(last.due_by) > getdate(add_days(today(), DRAFT_AHEAD_DAYS)):
		return None
	if frappe.db.exists(doctype, {"status": ("in", open_states)}):
		return None
	period_from = add_days(last.period_to, 1) if last else add_months(today(), -12)
	doc = frappe.get_doc(
		{"doctype": doctype, "period_from": period_from, "period_to": add_days(add_months(period_from, 12), -1), **values}
	).insert(ignore_permissions=True)
	for user in get_users_with_role(DATA_PROTECTION_OFFICER) or get_users_with_role("System Manager"):
		frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": user,
				"description": _("Complete {0} {1} (Rule 13).").format(_(doctype), doc.name),
				"reference_type": doctype,
				"reference_name": doc.name,
				"date": last.due_by if last else add_days(today(), DRAFT_AHEAD_DAYS),
				"assigned_by": "Administrator",
			}
		).insert(ignore_permissions=True)
	return doc.name


def run_monthly():
	if not is_sdf():
		return
	year = getdate(today()).year
	dpia = draft_due(DPIA, ("Approved", "Reported to Board"), ("Draft",), {"title": _("Impact assessment {0}").format(year)})
	if dpia:
		fill_from_map(dpia)
	draft_due(
		AUDIT,
		("Completed", "Reported to Board"),
		("Planned", "In Progress"),
		{"title": _("Data audit {0}").format(year), "auditor_name": _("To be appointed"), "status": "Planned"},
	)


# Checks and attention ---------------------------------------------------------------------------


def checks() -> list[dict]:
	"""Safeguard Check rows for a Significant Data Fiduciary; none for other companies."""
	if not is_sdf():
		return []
	from kxcompliance.dpdpa.safeguards import FAIL, PASS, result

	settings = frappe.get_cached_doc("DPDP Settings")
	basis = _("Section 10, Rule 13")
	rows = []
	dpo = get_users_with_role(DATA_PROTECTION_OFFICER)
	rows.append(
		result(
			_("Data Protection Officer in India"),
			PASS if dpo and settings.dpo_in_india else FAIL,
			_("Appointed and based in India.") if dpo and settings.dpo_in_india else _("Not appointed, or not confirmed as based in India."),
			_("Give the DPO role to the officer, and tick The Data Protection Officer Is Based in India in DPDP Settings."),
			basis,
		)
	)
	for doctype, done, label in (
		(DPIA, ("Approved", "Reported to Board"), _("Impact assessment within twelve months")),
		(AUDIT, ("Completed", "Reported to Board"), _("Independent data audit within twelve months")),
	):
		late = overdue(doctype, done)
		last = latest(doctype, done)
		rows.append(
			result(
				label,
				FAIL if late else PASS,
				_("Last completed covers to {0}; next due by {1}.").format(last.period_to, last.due_by)
				if last
				else _("None completed yet."),
				_("Complete and approve the {0} under DPDP.").format(_(doctype)) if late else "",
				basis,
			)
		)
	return rows


def attention() -> list[tuple[str, int, str]]:
	if not is_sdf():
		return []
	return [
		(_("Impact assessment overdue"), int(overdue(DPIA, ("Approved", "Reported to Board"))), _(DPIA)),
		(_("Independent data audit overdue"), int(overdue(AUDIT, ("Completed", "Reported to Board"))), _(AUDIT)),
		(
			_("Audit findings still open"),
			frappe.db.count("Data Audit Finding", {"parenttype": AUDIT, "finding_status": "Open"}),
			_(AUDIT),
		),
	]
