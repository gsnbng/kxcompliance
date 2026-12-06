# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The DPDP registers: the records an auditor or the Board asks for, each as a report with its
own summary. With the Personal Data Inventory (Phase 2) they are the six registers.

Each takes an optional From and To date on its main date. A wrong range is answered with a
message, not an error."""

import frappe
from frappe import _
from frappe.utils import add_days, date_diff, get_datetime, getdate, today


def _dates(filters, column, query):
	"""Limit a query to the From and To dates; (query, message) where message says what is wrong."""
	filters = frappe._dict(filters or {})
	if filters.from_date and filters.to_date and getdate(filters.from_date) > getdate(filters.to_date):
		return query, _("From must be on or before To.")
	if filters.from_date:
		query = query.where(column >= getdate(filters.from_date))
	if filters.to_date:
		query = query.where(column < add_days(getdate(filters.to_date), 1))
	return query, None


def _tile(label, value, colour="Blue", datatype="Int"):
	return {"label": label, "value": value, "datatype": datatype, "indicator": colour}


def _col(label, fieldname, fieldtype="Data", width=130, options=None):
	column = {"label": label, "fieldname": fieldname, "fieldtype": fieldtype, "width": width}
	if options:
		column["options"] = options
	return column


def _empty(message, columns):
	return columns, [], message, None, []


# Consent ----------------------------------------------------------------------------------------


def consent_register(filters=None):
	Record = frappe.qb.DocType("Consent Record")
	query = (
		frappe.qb.from_(Record)
		.select(
			Record.name,
			Record.principal_name,
			Record.data_principal_type,
			Record.processing_purpose,
			Record.privacy_notice,
			Record.notice_version,
			Record.notice_hash,
			Record.given_on,
			Record.method,
			Record.given_by,
			Record.guardian_name,
			Record.status,
			Record.withdrawn_on,
			Record.withdrawal_method,
		)
		.where(Record.docstatus > 0)
		.orderby(Record.given_on, order=frappe.qb.desc)
	)
	query, message = _dates(filters, Record.given_on, query)
	columns = [
		_col(_("Consent"), "name", "Link", 150, "Consent Record"),
		_col(_("Person"), "principal_name", width=160),
		_col(_("Who They Are"), "data_principal_type", width=150),
		_col(_("Purpose"), "processing_purpose", "Link", 200, "Processing Purpose"),
		_col(_("Notice"), "privacy_notice", "Link", 170, "Privacy Notice"),
		_col(_("Version"), "notice_version", "Int", 70),
		_col(_("Fingerprint"), "fingerprint", width=110),
		_col(_("Given On"), "given_on", "Datetime", 150),
		_col(_("How"), "method", width=130),
		_col(_("Given By"), "given_by_name", width=170),
		_col(_("Status"), "status", width=90),
		_col(_("Withdrawn On"), "withdrawn_on", "Datetime", 150),
		_col(_("How Withdrawn"), "withdrawal_method", width=130),
	]
	if message:
		return _empty(message, columns)
	rows = query.run(as_dict=True)
	for row in rows:
		row.fingerprint = (row.notice_hash or "")[:12]
		row.given_by_name = (
			_("{0} (parent)").format(row.guardian_name) if row.given_by == "Parent or guardian" else _("The person")
		)
	given = sum(1 for r in rows if r.status == "Given")
	summary = [
		_tile(_("In Force"), given, "Green"),
		_tile(_("Withdrawn"), len(rows) - given, "Grey"),
		_tile(_("Given by a Parent"), sum(1 for r in rows if r.given_by == "Parent or guardian"), "Blue"),
	]
	return columns, rows, None if rows else _("No consent recorded in this period."), None, summary


# Rights requests --------------------------------------------------------------------------------


def rights_request_register(filters=None):
	Request = frappe.qb.DocType("Privacy Request")
	query = (
		frappe.qb.from_(Request)
		.select(
			Request.name,
			Request.request_type,
			Request.source,
			Request.requester_name,
			Request.received_on,
			Request.due_by,
			Request.status,
			Request.closed_on,
			Request.reminded_on,
			Request.escalated_on,
		)
		.orderby(Request.received_on, order=frappe.qb.desc)
	)
	query, message = _dates(filters, Request.received_on, query)
	columns = [
		_col(_("Request"), "name", "Link", 130, "Privacy Request"),
		_col(_("Asked For"), "request_type", width=130),
		_col(_("Received Through"), "source", width=130),
		_col(_("Person"), "requester_name", width=160),
		_col(_("Received On"), "received_on", "Datetime", 150),
		_col(_("Due By"), "due_by", "Date", 100),
		_col(_("Status"), "status", width=100),
		_col(_("Closed On"), "closed_on", "Datetime", 150),
		_col(_("Days Taken"), "days_taken", "Int", 90),
		_col(_("On Time"), "on_time", "Check", 80),
		_col(_("Reminded"), "reminded_on", "Datetime", 150),
		_col(_("Escalated"), "escalated_on", "Datetime", 150),
	]
	if message:
		return _empty(message, columns)
	rows = query.run(as_dict=True)
	for row in rows:
		end = getdate(row.closed_on) if row.closed_on else getdate(today())
		row.days_taken = date_diff(end, getdate(row.received_on)) if row.received_on else None
		row.on_time = int(bool(row.closed_on and row.due_by and getdate(row.closed_on) <= getdate(row.due_by)))
	closed = [r for r in rows if r.closed_on]
	overdue = sum(1 for r in rows if not r.closed_on and r.due_by and getdate(r.due_by) < getdate(today()))
	on_time = round(100 * sum(r.on_time for r in closed) / len(closed)) if closed else 0
	summary = [
		_tile(_("Received"), len(rows)),
		_tile(_("Answered"), len(closed), "Green"),
		_tile(_("Answered on Time"), on_time, "Green" if on_time == 100 else "Orange", "Percent"),
		_tile(_("Open and Overdue"), overdue, "Red" if overdue else "Green"),
	]
	return columns, rows, None if rows else _("No requests in this period."), None, summary


# Breaches ---------------------------------------------------------------------------------------


def _within(done, due):
	return int(bool(done and due and get_datetime(done) <= get_datetime(due)))


def breach_register(filters=None):
	Breach = frappe.qb.DocType("Personal Data Breach")
	query = (
		frappe.qb.from_(Breach)
		.select(
			Breach.name,
			Breach.title,
			Breach.discovered_on,
			Breach.people_affected,
			Breach.is_cyber_incident,
			Breach.cert_in_due_by,
			Breach.cert_in_reported_on,
			Breach.board_intimated_on,
			Breach.board_due_by,
			Breach.board_reported_on,
			Breach.people_informed_on,
			Breach.notices_sent,
			Breach.status,
		)
		.orderby(Breach.discovered_on, order=frappe.qb.desc)
	)
	query, message = _dates(filters, Breach.discovered_on, query)
	columns = [
		_col(_("Breach"), "name", "Link", 120, "Personal Data Breach"),
		_col(_("Title"), "title", width=200),
		_col(_("Discovered"), "discovered_on", "Datetime", 150),
		_col(_("People Affected"), "people_affected", "Int", 100),
		_col(_("Cyber"), "is_cyber_incident", "Check", 60),
		_col(_("CERT-In Told"), "cert_in_reported_on", "Datetime", 150),
		_col(_("Within 6 Hours"), "cert_in_on_time", "Check", 100),
		_col(_("Board First Told"), "board_intimated_on", "Datetime", 150),
		_col(_("Board Report"), "board_reported_on", "Datetime", 150),
		_col(_("Within 72 Hours"), "board_on_time", "Check", 100),
		_col(_("People Told"), "people_informed_on", "Datetime", 150),
		_col(_("Notices Sent"), "notices_sent", "Int", 90),
		_col(_("Status"), "status", width=120),
	]
	if message:
		return _empty(message, columns)
	rows = query.run(as_dict=True)
	for row in rows:
		row.cert_in_on_time = _within(row.cert_in_reported_on, row.cert_in_due_by) if row.is_cyber_incident else None
		row.board_on_time = _within(row.board_reported_on, row.board_due_by)
	late = sum(
		1
		for r in rows
		if (r.board_reported_on and not r.board_on_time) or (r.cert_in_reported_on and r.cert_in_on_time == 0)
	)
	summary = [
		_tile(_("Breaches"), len(rows), "Blue"),
		_tile(_("Not Fully Reported"), sum(1 for r in rows if r.status != "Reported"), "Red"),
		_tile(_("Reported Late"), late, "Red" if late else "Green"),
		_tile(_("People Affected"), sum(r.people_affected or 0 for r in rows), "Orange"),
	]
	return columns, rows, None if rows else _("No breaches recorded in this period."), None, summary


# Processors -------------------------------------------------------------------------------------


def processor_register(filters=None):
	Processor = frappe.qb.DocType("Data Processor")
	query = frappe.qb.from_(Processor).select(
		Processor.name,
		Processor.supplier,
		Processor.status,
		Processor.services,
		Processor.data_location,
		Processor.cross_border,
		Processor.contract_signed,
		Processor.contract_end_date,
		Processor.gaps,
		Processor.creation,
	).orderby(Processor.name)
	query, message = _dates(filters, Processor.creation, query)
	columns = [
		_col(_("Processor"), "name", "Link", 180, "Data Processor"),
		_col(_("Supplier"), "supplier", "Link", 150, "Supplier"),
		_col(_("Status"), "status", width=80),
		_col(_("Services"), "services", width=200),
		_col(_("Purposes"), "purposes", width=240),
		_col(_("Personal Data Shared"), "categories", width=220),
		_col(_("Stored In"), "data_location", width=100),
		_col(_("Outside India"), "cross_border", "Check", 90),
		_col(_("Contract"), "contract_signed", "Check", 80),
		_col(_("Valid Until"), "contract_end_date", "Date", 100),
		_col(_("Gaps"), "gaps", width=260),
	]
	if message:
		return _empty(message, columns)
	rows = query.run(as_dict=True)
	for child, field, key in (
		("Data Processor Purpose", "processing_purpose", "purposes"),
		("Data Processor Category", "category", "categories"),
	):
		table = frappe.qb.DocType(child)
		pairs = (
			frappe.qb.from_(table)
			.select(table.parent, table[field])
			.where(table.parenttype == "Data Processor")
			.orderby(table.idx)
			.run()
		)
		found: dict[str, list[str]] = {}
		for parent, value in pairs:
			found.setdefault(parent, []).append(value)
		for row in rows:
			row[key] = ", ".join(found.get(row.name, []))
	active = [r for r in rows if r.status == "Active"]
	summary = [
		_tile(_("Active Processors"), len(active)),
		_tile(_("With Contract Gaps"), sum(1 for r in active if r.gaps), "Red"),
		_tile(_("Outside India"), sum(1 for r in active if r.cross_border), "Orange"),
	]
	return columns, rows, None if rows else _("No processors recorded."), None, summary


# Erasure ----------------------------------------------------------------------------------------


def erasure_register(filters=None):
	Batch = frappe.qb.DocType("Erasure Batch")
	query = (
		frappe.qb.from_(Batch)
		.select(
			Batch.name,
			Batch.source,
			Batch.retention_rule,
			Batch.privacy_request,
			Batch.status,
			Batch.records,
			Batch.notified,
			Batch.kept,
			Batch.erased,
			Batch.failed,
			Batch.creation,
			Batch.notices_sent_on,
			Batch.erased_on,
			Batch.erased_by,
		)
		.orderby(Batch.creation, order=frappe.qb.desc)
	)
	query, message = _dates(filters, Batch.creation, query)
	columns = [
		_col(_("Batch"), "name", "Link", 140, "Erasure Batch"),
		_col(_("Why"), "source", width=130),
		_col(_("Rule"), "retention_rule", "Link", 140, "Retention Rule"),
		_col(_("Request"), "privacy_request", "Link", 130, "Privacy Request"),
		_col(_("Status"), "status", width=110),
		_col(_("Records"), "records", "Int", 80),
		_col(_("Notified"), "notified", "Int", 80),
		_col(_("Kept"), "kept", "Int", 70),
		_col(_("Erased"), "erased", "Int", 70),
		_col(_("Failed"), "failed", "Int", 70),
		_col(_("Proposed On"), "creation", "Datetime", 150),
		_col(_("Notices Sent"), "notices_sent_on", "Datetime", 150),
		_col(_("Erased On"), "erased_on", "Datetime", 150),
		_col(_("Erased By"), "erased_by", "Link", 150, "User"),
	]
	if message:
		return _empty(message, columns)
	rows = query.run(as_dict=True)
	summary = [
		_tile(_("Records Erased"), sum(r.erased or 0 for r in rows), "Green"),
		_tile(_("Records Kept"), sum(r.kept or 0 for r in rows), "Grey"),
		_tile(_("Batches Waiting"), sum(1 for r in rows if r.status in ("Proposed", "Notices Sent")), "Orange"),
	]
	return columns, rows, None if rows else _("No erasure in this period."), None, summary
