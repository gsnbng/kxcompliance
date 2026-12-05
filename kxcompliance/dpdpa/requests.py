# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Requests from people about their data (sections 11 to 14), on top of the app's Privacy Request.

- Every request is linked to the person (Data Principal) and falls due within the days DPDP
  Settings allows, at most 90 (Rule 14).
- A request to see one's data is answered with a summary drafted from the data map: the personal
  data held in each of their records, why, for how long, and with whom it is shared (section 11).
  Sensitive values are shown only by their last characters.
- Corrections are listed on the request and applied by a Data Steward or the DPO (section 12).
- A nomination, once the request is done, is recorded on the person (section 14).
- Open requests are reminded and then escalated on the days DPDP Settings sets."""

import frappe
from frappe import _
from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification
from frappe.utils import add_days, date_diff, escape_html, getdate, now_datetime, strip_html, today
from frappe.utils.formatters import format_value
from frappe.utils.user import get_users_with_role

from kxcompliance.dpdpa import notice, principal
from kxcompliance.dpdpa.doctype.processing_purpose.processing_purpose import retention_text
from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER, DATA_STEWARD

REQUEST = "Privacy Request"
OPEN = ("Open", "In Progress")
NOMINATE = "Nominate someone"
CORRECTORS = ("System Manager", DATA_PROTECTION_OFFICER, DATA_STEWARD)
# Shown as a note rather than a value: a photo, a file, coordinates.
NOT_SHOWN = {"Attach", "Attach Image", "Geolocation"}


def settings():
	return frappe.get_cached_doc("DPDP Settings")


# Hooks on Privacy Request ------------------------------------------------------------------------


def before_insert(doc, method=None):
	if not (doc.requested_by or doc.requester_email):
		frappe.throw(_("Say who is asking: an app user, or a verified email."))
	days = settings().response_days
	if days:
		doc.due_by = add_days(getdate(doc.received_on or now_datetime()), days)
	if not doc.data_principal:
		email = doc.requester_email or (doc.requested_by and frappe.db.get_value("User", doc.requested_by, "email"))
		if email:
			doc.data_principal = principal.for_email(email, doc.requester_name)


def validate(doc, method=None):
	if doc.request_type == NOMINATE and not (doc.nominee_name and doc.nominee_email):
		frappe.throw(_("Give the nominee's name and email."))
	for row in doc.get("corrections") or []:
		if not row.applied_on:
			row.current_value = current_value(row.reference_doctype, row.reference_name, row.fieldname)


def after_insert(doc, method=None):
	officer = settings().grievance_officer_user
	if officer and officer != doc.requested_by:
		enqueue_create_notification(
			officer,
			{
				"type": "Alert",
				"document_type": REQUEST,
				"document_name": doc.name,
				"subject": _("New privacy request {0}: {1}. Answer by {2}.").format(
					doc.name, _(doc.request_type), frappe.utils.formatdate(doc.due_by)
				),
			},
		)


def on_update(doc, method=None):
	before = doc.get_doc_before_save()
	done_now = doc.status == "Done" and not (before and before.status == "Done")
	if done_now and doc.request_type == NOMINATE and doc.data_principal:
		person = frappe.get_doc(principal.DATA_PRINCIPAL, doc.data_principal)
		person.update(
			{
				"nominee_name": doc.nominee_name,
				"nominee_email": doc.nominee_email,
				"nominee_relation": doc.nominee_relation,
				# From the app login or a verified email: the person themselves asked.
				"nominee_verified": int(bool(doc.requested_by or doc.verified_on)),
			}
		)
		person.save(ignore_permissions=True)


# Access summary (section 11) ---------------------------------------------------------------------


def mask(value: str) -> str:
	text = str(value)
	return "••••" if len(text) <= 4 else "•" * min(len(text) - 4, 8) + text[-4:]


def mapped_fields(doctype: str) -> list[frappe._dict]:
	Field = frappe.qb.DocType("Personal Data Field")
	return (
		frappe.qb.from_(Field)
		.select(Field.fieldname, Field.field_label, Field.category, Field.sensitive, Field.processing_purpose)
		.where((Field.reference_doctype == doctype) & (Field.status == "Confirmed") & (Field.field_missing == 0))
		.orderby(Field.field_label)
		.run(as_dict=True)
	)


def shown_value(meta, field, value) -> str:
	df = meta.get_field(field.fieldname)
	if df and df.fieldtype in NOT_SHOWN:
		return _("held")
	if field.sensitive:
		return mask(value)
	text = format_value(value, df) if df else str(value)
	return strip_html(str(text))


def record_data(doctype: str, name: str, purposes: set) -> list[tuple[str, str, str]]:
	"""(field, value, category) of the confirmed personal data in one record and its tables."""
	rows = []
	meta = frappe.get_meta(doctype)
	fields = [f for f in mapped_fields(doctype) if meta.get_field(f.fieldname)]
	if fields:
		values = frappe.db.get_value(doctype, name, [f.fieldname for f in fields], as_dict=True) or {}
		for field in fields:
			value = values.get(field.fieldname)
			if value not in (None, "", 0):
				rows.append((field.field_label, shown_value(meta, field, value), field.category))
				purposes.add(field.processing_purpose)
	for table in meta.get_table_fields():
		child = frappe.get_meta(table.options)
		child_fields = [f for f in mapped_fields(table.options) if child.get_field(f.fieldname)]
		if not child_fields:
			continue
		lines = frappe.get_all(
			table.options,
			filters={"parent": name, "parenttype": doctype, "parentfield": table.fieldname},
			fields=[f.fieldname for f in child_fields],
			order_by="idx",
		)
		for line in lines:
			for field in child_fields:
				value = line.get(field.fieldname)
				if value not in (None, "", 0):
					label = f"{_(table.label or table.options)}: {field.field_label}"
					rows.append((label, shown_value(child, field, value), field.category))
					purposes.add(field.processing_purpose)
	return rows


def access_summary(person: str) -> str:
	doc = frappe.get_doc(principal.DATA_PRINCIPAL, person)
	e = escape_html
	purposes: set = set()
	parts = [f"<h4>{e(_('The personal data we hold about you'))}</h4>"]
	for row in doc.records:
		if not frappe.db.exists(row.reference_doctype, row.reference_name):
			continue
		data = record_data(row.reference_doctype, row.reference_name, purposes)
		if not data:
			continue
		parts.append(f"<p><strong>{e(_(row.reference_doctype))} {e(row.reference_name)}</strong></p>")
		parts.append(
			"<table class='table table-bordered'><tr>"
			+ "".join(f"<th>{e(h)}</th>" for h in (_("Data"), _("What we hold"), _("Kind")))
			+ "</tr>"
			+ "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td></tr>" for a, b, c in data)
			+ "</table>"
		)
	if not purposes:
		parts.append(f"<p>{e(_('We found no personal data about you in our records.'))}</p>")
		return "\n".join(parts)

	parts.append(f"<h4>{e(_('Why we hold it, and for how long'))}</h4><ul>")
	shared = []
	for name in sorted(p for p in purposes if p):
		purpose = frappe.get_doc("Processing Purpose", name)
		kept = retention_text(purpose.retention_period, purpose.retention_unit, purpose.retention_from)
		parts.append(
			f"<li><strong>{e(purpose.purpose_name)}</strong>: {e(purpose.description or '')} "
			f"{e(_('Basis: {0}. Kept for: {1}.').format(_(purpose.lawful_ground), kept))}</li>"
		)
		shared += [(p, name) for p in processors(name)]
	parts.append("</ul>")
	parts.append(f"<h4>{e(_('Who we share it with'))}</h4>")
	if shared:
		parts.append(
			"<ul>"
			+ "".join(f"<li>{e(p.processor_name)} ({e(p.services)}), {e(_('for'))} {e(why)}</li>" for p, why in shared)
			+ "</ul>"
		)
	else:
		parts.append(f"<p>{e(_('Nobody outside the company.'))}</p>")
	parts.append(
		"<p>"
		+ e(_("Values of sensitive data are shown only by their last characters. Contact: {0}.").format(notice.contact().email or ""))
		+ "</p>"
	)
	return "\n".join(parts)


def processors(purpose: str) -> list[frappe._dict]:
	Processor = frappe.qb.DocType("Data Processor")
	Link = frappe.qb.DocType("Data Processor Purpose")
	return (
		frappe.qb.from_(Link)
		.join(Processor)
		.on(Processor.name == Link.parent)
		.select(Processor.processor_name, Processor.services)
		.where((Link.processing_purpose == purpose) & (Processor.status == "Active"))
		.run(as_dict=True)
	)


@frappe.whitelist()
def write_access_summary(name: str) -> str:
	doc = frappe.get_doc(REQUEST, name)
	doc.check_permission("write")
	if not doc.data_principal:
		frappe.throw(_("Link the person first."))
	person = frappe.get_doc(principal.DATA_PRINCIPAL, doc.data_principal)
	if not person.records:
		principal.add_records(person)
		person.save(ignore_permissions=True)
	doc.access_summary = access_summary(person.name)
	doc.save()
	return doc.access_summary


# Corrections (section 12) ------------------------------------------------------------------------


def current_value(doctype: str, name: str, fieldname: str) -> str | None:
	if not (doctype and name and fieldname) or not frappe.get_meta(doctype).get_field(fieldname):
		return None
	value = frappe.db.get_value(doctype, name, fieldname)
	return None if value is None else str(value)


@frappe.whitelist()
def apply_corrections(name: str) -> dict:
	"""Make each correction listed on the request in its record, keeping who and when."""
	doc = frappe.get_doc(REQUEST, name)
	doc.check_permission("write")
	# Checked here, not with frappe.only_for, which lets everyone through in tests.
	if set(CORRECTORS).isdisjoint(frappe.get_roles()):
		raise frappe.PermissionError(_("Only a Data Steward or the Data Protection Officer applies corrections."))
	applied = failed = 0
	for row in doc.corrections:
		if row.applied_on:
			continue
		try:
			if not frappe.get_meta(row.reference_doctype).get_field(row.fieldname):
				frappe.throw(_("{0} has no field called {1}.").format(row.reference_doctype, row.fieldname))
			target = frappe.get_doc(row.reference_doctype, row.reference_name)
			row.current_value = current_value(row.reference_doctype, row.reference_name, row.fieldname)
			target.set(row.fieldname, row.new_value)
			target.save(ignore_permissions=True)
			target.add_comment("Info", _("{0} corrected under privacy request {1}.").format(row.fieldname, doc.name))
			row.applied_on, row.applied_by, row.error = now_datetime(), frappe.session.user, None
			applied += 1
		except Exception as e:
			frappe.clear_last_message()
			row.error = strip_html(str(e))[:500]
			failed += 1
	doc.save()
	return {"applied": applied, "failed": failed}


# The clock (Rule 14) -----------------------------------------------------------------------------


def run_daily():
	s = settings()
	Request = frappe.qb.DocType(REQUEST)
	open_requests = (
		frappe.qb.from_(Request)
		.select(Request.name, Request.received_on, Request.due_by, Request.reminded_on, Request.escalated_on)
		.where(Request.status.isin(OPEN))
		.run(as_dict=True)
	)
	for request in open_requests:
		age = date_diff(today(), getdate(request.received_on))
		if s.first_reminder_days and age >= s.first_reminder_days and not request.reminded_on:
			tell(request, answerers(), _("Privacy request {0} is {1} days old. Answer it by {2}."))
			frappe.db.set_value(REQUEST, request.name, "reminded_on", now_datetime(), update_modified=False)
		if s.escalate_after_days and age >= s.escalate_after_days and not request.escalated_on:
			escalate_to = get_users_with_role(DATA_PROTECTION_OFFICER) or get_users_with_role("System Manager")
			tell(request, escalate_to, _("Escalated: privacy request {0} is {1} days old and must be answered by {2}."))
			frappe.db.set_value(REQUEST, request.name, "escalated_on", now_datetime(), update_modified=False)


def answerers() -> list[str]:
	from kxcompliance.kx_compliance.reminders import compliance_managers

	users = set(compliance_managers())
	officer = settings().grievance_officer_user
	if officer:
		users.add(officer)
	return sorted(users) or get_users_with_role(DATA_PROTECTION_OFFICER)


def tell(request, users, subject):
	if not users:
		return
	enqueue_create_notification(
		users,
		{
			"type": "Alert",
			"document_type": REQUEST,
			"document_name": request.name,
			"subject": subject.format(
				request.name, date_diff(today(), getdate(request.received_on)), frappe.utils.formatdate(request.due_by)
			),
		},
	)
