# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Responding to a personal data breach (section 8(6), Rule 7), on top of the app's breach log.

- Three clocks from discovery, set in DPDP Settings: CERT-In within 6 hours for a cyber incident;
  the Board told without delay; the Board's detailed report within 72 hours. The DPO is alerted
  when a breach is recorded, and again as each deadline nears.
- The people affected are chosen by record type, and each gets a notice in plain language with
  what Rule 7(1) asks: what happened, when and where, the likely consequences, what the company
  has done, what they can do, and whom to contact. Each notice sent is logged.
- The Board's first intimation and detailed report are drafted from the breach record, for the
  DPO to check and send.
- A breach drill is planned each quarter."""

import frappe
from frappe import _
from frappe.utils import (
	add_days,
	add_to_date,
	cint,
	escape_html,
	format_datetime,
	get_datetime,
	getdate,
	now_datetime,
	today,
)
from frappe.utils.user import get_users_with_role

from kxcompliance.dpdpa import notice
from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

BREACH = "Personal Data Breach"
NOTICE = "Breach Notice"
DRILL = "Breach Drill"
SENDERS = ("System Manager", DATA_PROTECTION_OFFICER)
NEW_DATES = ("board_intimated_on", "cert_in_reported_on", "breach_ended_on")
CERT_IN_WARNING_HOURS = 2
BOARD_WARNING_HOURS = 24
NOTICE_NEEDS = (
	("description", "What Happened"),
	("likely_consequences", "Likely Consequences for People"),
	("measures_taken", "Measures Taken"),
	("what_people_can_do", "What People Can Do"),
)


def settings():
	return frappe.get_cached_doc("DPDP Settings")


def officers() -> list[str]:
	return get_users_with_role(DATA_PROTECTION_OFFICER) or get_users_with_role("System Manager")


def alert(breach_name: str, subject: str):
	from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification

	users = officers()
	if users:
		enqueue_create_notification(
			users, {"type": "Alert", "document_type": BREACH, "document_name": breach_name, "subject": subject}
		)


def check_sender():
	# Checked here, not with frappe.only_for, which lets everyone through in tests.
	if set(SENDERS).isdisjoint(frappe.get_roles()):
		raise frappe.PermissionError(_("Only the Data Protection Officer tells people about a breach."))


# Hooks on Personal Data Breach -------------------------------------------------------------------


def validate(doc, method=None):
	discovered = get_datetime(doc.discovered_on)
	for field in NEW_DATES:
		value = doc.get(field)
		if not value:
			continue
		label = _(doc.meta.get_label(field))
		if get_datetime(value) < discovered:
			frappe.throw(_("{0} cannot be before the breach was discovered ({1}).").format(label, doc.discovered_on))
		if get_datetime(value) > now_datetime():
			frappe.throw(_("{0} cannot be in the future.").format(label))
	s = settings()
	doc.board_due_by = add_to_date(discovered, hours=cint(s.board_report_hours) or 72)
	doc.cert_in_due_by = add_to_date(discovered, hours=cint(s.cert_in_hours) or 6) if doc.is_cyber_incident else None


def after_insert(doc, method=None):
	steps = [_("tell the Board without delay"), _("send its detailed report by {0}").format(format_datetime(doc.board_due_by))]
	if doc.is_cyber_incident:
		steps.insert(0, _("report to CERT-In by {0}").format(format_datetime(doc.cert_in_due_by)))
	alert(doc.name, _("Breach {0} recorded: {1}.").format(doc.name, "; ".join(steps)))


# The clocks --------------------------------------------------------------------------------------


def run_hourly():
	Breach = frappe.qb.DocType(BREACH)
	open_breaches = (
		frappe.qb.from_(Breach)
		.select(
			Breach.name,
			Breach.is_cyber_incident,
			Breach.cert_in_due_by,
			Breach.cert_in_reported_on,
			Breach.cert_in_alerted_on,
			Breach.board_due_by,
			Breach.board_reported_on,
			Breach.board_alerted_on,
		)
		.where((Breach.board_reported_on.isnull()) | (Breach.cert_in_reported_on.isnull() & (Breach.is_cyber_incident == 1)))
		.run(as_dict=True)
	)
	now = now_datetime()
	for b in open_breaches:
		if (
			b.is_cyber_incident
			and b.cert_in_due_by
			and not b.cert_in_reported_on
			and not b.cert_in_alerted_on
			and now >= add_to_date(b.cert_in_due_by, hours=-CERT_IN_WARNING_HOURS)
		):
			alert(b.name, _("Breach {0}: report it to CERT-In by {1}.").format(b.name, format_datetime(b.cert_in_due_by)))
			frappe.db.set_value(BREACH, b.name, "cert_in_alerted_on", now, update_modified=False)
		if (
			b.board_due_by
			and not b.board_reported_on
			and not b.board_alerted_on
			and now >= add_to_date(b.board_due_by, hours=-BOARD_WARNING_HOURS)
		):
			alert(
				b.name,
				_("Breach {0}: the detailed report to the Board is due by {1}.").format(
					b.name, format_datetime(b.board_due_by)
				),
			)
			frappe.db.set_value(BREACH, b.name, "board_alerted_on", now, update_modified=False)


# The people affected -----------------------------------------------------------------------------


def affected_people(doc) -> list[tuple[str, str, str, str | None]]:
	"""(record type, record, person, email) for every record chosen as affected, one per email."""
	from kxcompliance.dpdpa.doctype.notice_campaign.notice_campaign import SOURCES

	people, seen = [], set()
	for row in doc.affected_records:
		if row.reference_doctype not in SOURCES:
			frappe.throw(
				_("{0}: choose a record type with an email: {1}.").format(row.reference_doctype, ", ".join(SOURCES))
			)
		emails, name_field = SOURCES[row.reference_doctype]
		meta = frappe.get_meta(row.reference_doctype)
		emails = [f for f in emails if meta.get_field(f)]
		table = frappe.qb.DocType(row.reference_doctype)
		query = frappe.qb.from_(table).select(table.name, table[name_field], *[table[f] for f in emails])
		if row.scope == "One record":
			if not row.reference_name:
				frappe.throw(_("Choose the {0} record that was affected.").format(row.reference_doctype))
			query = query.where(table.name == row.reference_name)
		elif row.scope == "Changed between":
			if not (row.from_date and row.to_date):
				frappe.throw(_("Give the dates between which the {0} records were affected.").format(row.reference_doctype))
			query = query.where(
				(table.modified >= getdate(row.from_date)) & (table.modified < add_days(getdate(row.to_date), 1))
			)
		if row.reference_doctype == "User":
			query = query.where(table.name.notin(("Administrator", "Guest")))
		for name, person, *addresses in query.run():
			email = next((a.strip().lower() for a in addresses if a and a.strip()), None)
			if email and email in seen:
				continue
			if email:
				seen.add(email)
			people.append((row.reference_doctype, name, person or name, email))
	return people


@frappe.whitelist()
def prepare_notices(name: str) -> int:
	check_sender()
	doc = frappe.get_doc(BREACH, name)
	doc.check_permission("write")
	if not doc.affected_records:
		frappe.throw(_("List the records affected first."))
	frappe.db.delete(NOTICE, {"personal_data_breach": name, "status": ("in", ("Pending", "No Email"))})
	for doctype, record, person, email in affected_people(doc):
		frappe.get_doc(
			{
				"doctype": NOTICE,
				"personal_data_breach": name,
				"status": "Pending" if email else "No Email",
				"reference_doctype": doctype,
				"reference_name": record,
				"recipient_name": person,
				"email": email,
			}
		).insert(ignore_permissions=True)
	prepared = frappe.db.count(NOTICE, {"personal_data_breach": name})
	values = {"notices_prepared": prepared}
	if not doc.people_affected:
		values["people_affected"] = prepared
	doc.db_set(values)
	return prepared


def notice_text(doc, person: str) -> str:
	"""The notice to one person, in plain language (Rule 7(1))."""
	c = notice.contact()
	e = escape_html
	when = format_datetime(doc.discovered_on)
	parts = [
		f"<p>{e(_('Dear {0},').format(person))}</p>",
		"<p>"
		+ e(
			_("We are writing to tell you that personal data {0} holds about you was affected by a breach.").format(
				c.fiduciary
			)
		)
		+ "</p>",
		f"<p><strong>{e(_('What happened'))}</strong><br>{e(doc.description or '')}</p>",
		"<p>"
		+ e(
			_("We found it on {0}{1}.").format(
				when, _(", at {0}").format(doc.breach_location) if doc.breach_location else ""
			)
		)
		+ (f" {e(_('Your data affected: {0}.').format(doc.data_affected))}" if doc.data_affected else "")
		+ "</p>",
		f"<p><strong>{e(_('What it may mean for you'))}</strong><br>{e(doc.likely_consequences or '')}</p>",
		f"<p><strong>{e(_('What we have done'))}</strong><br>{e(doc.measures_taken or '')}</p>",
		f"<p><strong>{e(_('What you can do'))}</strong><br>{e(doc.what_people_can_do or '')}</p>",
		"<p>"
		+ e(_("If you have questions, contact {0} at {1}.").format(c.name or c.fiduciary, c.email or ""))
		+ "</p>",
	]
	return "".join(parts)


@frappe.whitelist()
def send_notices(name: str) -> int:
	check_sender()
	doc = frappe.get_doc(BREACH, name)
	doc.check_permission("write")
	missing = [_(label) for field, label in NOTICE_NEEDS if not (doc.get(field) or "").strip()]
	if missing:
		frappe.throw(_("Fill in {0} before telling people: their notice needs it (Rule 7(1)).").format(", ".join(missing)))
	pending = frappe.get_all(NOTICE, {"personal_data_breach": name, "status": "Pending"}, ["name", "email", "recipient_name"])
	if not pending:
		frappe.throw(_("Prepare the notices first."))
	subject = _("Important: a breach of your personal data held by {0}").format(notice.contact().fiduciary)
	now = now_datetime()
	sent = 0
	for row in pending:
		try:
			frappe.sendmail(
				recipients=[row.email],
				subject=subject,
				message=notice_text(doc, row.recipient_name),
				reference_doctype=NOTICE,
				reference_name=row.name,
			)
			frappe.db.set_value(NOTICE, row.name, {"status": "Sent", "sent_on": now})
			sent += 1
		except Exception as e:
			frappe.db.set_value(NOTICE, row.name, {"status": "Failed", "error": str(e)[:500]})
	doc.reload()
	doc.notices_sent = frappe.db.count(NOTICE, {"personal_data_breach": name, "status": "Sent"})
	if sent and not doc.people_informed_on:
		doc.people_informed_on = now
	doc.save()
	return sent


# The Board ---------------------------------------------------------------------------------------


def _section(title, text):
	if not (text or "").strip():
		return ""
	return f"<p><strong>{escape_html(title)}</strong><br>{escape_html(text)}</p>"


def _facts(doc) -> str:
	c = notice.contact()
	return "".join(
		[
			_section(_("Data Fiduciary"), c.fiduciary),
			_section(_("Contact"), f"{c.name or ''}, {c.email or ''}{', ' + c.phone if c.phone else ''}"),
			_section(_("Nature of the breach"), doc.description),
			_section(_("When"), _("Discovered on {0}{1}.").format(
				format_datetime(doc.discovered_on),
				_("; ended on {0}").format(format_datetime(doc.breach_ended_on)) if doc.breach_ended_on else _("; not yet ended"),
			)),
			_section(_("Where"), doc.breach_location),
			_section(
				_("Extent"),
				_("About {0} people affected. Personal data affected: {1}").format(
					cint(doc.people_affected), doc.data_affected or _("being established")
				),
			),
			_section(_("Likely impact"), doc.likely_consequences),
		]
	)


@frappe.whitelist()
def write_intimation(name: str) -> str:
	"""The first intimation to the Board, without delay (Rule 7(2)(a))."""
	doc = frappe.get_doc(BREACH, name)
	doc.check_permission("write")
	doc.board_intimation = (
		f"<p><strong>{escape_html(_('Intimation of a personal data breach under section 8(6) and Rule 7(2)(a)'))}</strong></p>"
		+ _facts(doc)
	)
	doc.save()
	return doc.board_intimation


@frappe.whitelist()
def write_report(name: str) -> str:
	"""The detailed report to the Board, within 72 hours (Rule 7(2)(b))."""
	doc = frappe.get_doc(BREACH, name)
	doc.check_permission("write")
	sent = frappe.db.count(NOTICE, {"personal_data_breach": name, "status": "Sent"})
	without = frappe.db.count(NOTICE, {"personal_data_breach": name, "status": ("in", ("No Email", "Failed"))})
	told = (
		_("{0} people were told by email on {1}; {2} could not be reached by email.").format(
			sent, format_datetime(doc.people_informed_on), without
		)
		if doc.people_informed_on
		else _("The people affected have not yet been told.")
	)
	doc.board_report = (
		f"<p><strong>{escape_html(_('Report on a personal data breach under section 8(6) and Rule 7(2)(b)'))}</strong></p>"
		+ _facts(doc)
		+ _section(_("Events, circumstances and reasons"), doc.cause)
		+ _section(_("Measures taken to mitigate the risk"), doc.measures_taken)
		+ _section(_("Findings on the person who caused it"), doc.person_responsible)
		+ _section(_("Remedial measures to prevent a repeat"), doc.prevention)
		+ _section(_("Intimations to the people affected"), told)
		+ (
			_section(
				_("CERT-In"),
				_("Reported on {0}, reference {1}.").format(format_datetime(doc.cert_in_reported_on), doc.cert_in_reference or "-"),
			)
			if doc.cert_in_reported_on
			else ""
		)
	)
	doc.save()
	return doc.board_report


# Drills ------------------------------------------------------------------------------------------


def plan_drill(period: str | None = None) -> str | None:
	from kxcompliance.dpdpa.access_review import quarter

	period = period or quarter()
	if frappe.db.exists(DRILL, {"quarter": period}):
		return None
	drill = frappe.get_doc(
		{"doctype": DRILL, "quarter": period, "status": "Planned", "due_by": add_days(today(), 60)}
	).insert(ignore_permissions=True)
	for user in officers():
		frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": user,
				"description": _("Hold this quarter's breach drill ({0}) and record what was learnt.").format(period),
				"reference_type": DRILL,
				"reference_name": drill.name,
				"date": drill.due_by,
				"assigned_by": "Administrator",
			}
		).insert(ignore_permissions=True)
	return drill.name


def run_monthly():
	from kxcompliance.dpdpa.access_review import QUARTER_MONTHS

	if getdate(today()).month in QUARTER_MONTHS:
		plan_drill()
