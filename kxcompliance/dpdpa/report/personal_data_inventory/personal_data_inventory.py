# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The company's record of processing: every mapped personal-data field, with whose data it is,
why it is held, on what lawful ground, for how long, and which processors receive it."""

import frappe
from frappe import _
from frappe.query_builder.functions import Count

from kxcompliance.dpdpa.doctype.processing_purpose.processing_purpose import retention_text

IN_USE = ("Proposed", "Confirmed")


def execute(filters: dict | None = None):
	filters = frappe._dict(filters or {})
	rows = get_rows(filters)
	message = None
	if not rows:
		message = _(
			"No personal-data fields match these filters. If the map is empty, open Personal Data Field "
			"and click Scan for Personal Data."
		)
	return get_columns(), rows, message, None, get_summary()


def get_rows(filters) -> list[dict]:
	Field = frappe.qb.DocType("Personal Data Field")
	Purpose = frappe.qb.DocType("Processing Purpose")
	query = (
		frappe.qb.from_(Field)
		.left_join(Purpose)
		.on(Purpose.name == Field.processing_purpose)
		.select(
			Field.name,
			Field.processing_purpose,
			Purpose.status.as_("purpose_status"),
			Purpose.lawful_ground,
			Purpose.retention_period,
			Purpose.retention_unit,
			Purpose.retention_from,
			Field.data_principal_type,
			Field.reference_doctype,
			Field.field_label,
			Field.fieldname,
			Field.category,
			Field.sensitive,
			Field.status,
			Field.data_steward,
			Field.confirmed_by,
			Field.confirmed_on,
		)
		.orderby(Field.processing_purpose)
		.orderby(Field.reference_doctype)
		.orderby(Field.fieldname)
	)
	status = filters.status or "In use"
	if status == "In use":
		query = query.where(Field.status.isin(IN_USE))
	elif status != "All":
		query = query.where(Field.status == status)
	for field in ("processing_purpose", "data_principal_type", "category", "reference_doctype"):
		if filters.get(field):
			query = query.where(Field[field] == filters.get(field))
	if filters.sensitive_only:
		query = query.where(Field.sensitive == 1)
	if not filters.include_removed:
		query = query.where(Field.field_missing == 0)

	processors = processors_by_purpose()
	rows = query.run(as_dict=True)
	for row in rows:
		row.retention = retention_text(row.retention_period, row.retention_unit, row.retention_from)
		row.processors = ", ".join(processors.get(row.processing_purpose, []))
	return rows


def processors_by_purpose() -> dict[str, list[str]]:
	Processor = frappe.qb.DocType("Data Processor")
	Link = frappe.qb.DocType("Data Processor Purpose")
	found = (
		frappe.qb.from_(Link)
		.join(Processor)
		.on(Processor.name == Link.parent)
		.select(Link.processing_purpose, Processor.name)
		.where((Processor.status == "Active") & (Link.parenttype == "Data Processor"))
		.orderby(Processor.name)
		.run()
	)
	result: dict[str, list[str]] = {}
	for purpose, processor in found:
		result.setdefault(purpose, []).append(processor)
	return result


def get_summary() -> list[dict]:
	Field = frappe.qb.DocType("Personal Data Field")
	counts = dict(
		frappe.qb.from_(Field)
		.select(Field.status, Count("*"))
		.where(Field.field_missing == 0)
		.groupby(Field.status)
		.run()
	)
	Purpose = frappe.qb.DocType("Processing Purpose")
	no_retention = (
		frappe.qb.from_(Purpose)
		.select(Count("*"))
		.where(
			(Purpose.status != "Retired")
			& (Purpose.retention_period.isnull() | (Purpose.retention_period <= 0))
		)
		.run()[0][0]
	)
	not_approved = frappe.db.count("Processing Purpose", {"status": "Draft"})
	gaps = frappe.db.count("Data Processor", {"status": "Active", "gaps": ("is", "set")})
	return [
		_tile(_("Fields Confirmed"), counts.get("Confirmed", 0), "Green"),
		_tile(_("Fields Awaiting Review"), counts.get("Proposed", 0), "Orange"),
		_tile(_("Purposes Not Yet Approved"), not_approved, "Orange"),
		_tile(_("Purposes Without a Retention Period"), no_retention, "Red"),
		_tile(_("Processors With Contract Gaps"), gaps, "Red"),
	]


def _tile(label, value, colour):
	return {"label": label, "value": value, "datatype": "Int", "indicator": colour if value else "Green"}


def get_columns() -> list[dict]:
	return [
		{
			"label": _("Purpose"),
			"fieldname": "processing_purpose",
			"fieldtype": "Link",
			"options": "Processing Purpose",
			"width": 220,
		},
		{"label": _("Purpose Status"), "fieldname": "purpose_status", "fieldtype": "Data", "width": 90},
		{"label": _("Lawful Ground"), "fieldname": "lawful_ground", "fieldtype": "Data", "width": 200},
		{
			"label": _("Whose Data"),
			"fieldname": "data_principal_type",
			"fieldtype": "Link",
			"options": "Data Principal Type",
			"width": 140,
		},
		{"label": _("DocType"), "fieldname": "reference_doctype", "fieldtype": "Link", "options": "DocType", "width": 160},
		{"label": _("Field"), "fieldname": "field_label", "fieldtype": "Data", "width": 160},
		{"label": _("Field Name"), "fieldname": "fieldname", "fieldtype": "Data", "width": 140},
		{
			"label": _("Category"),
			"fieldname": "category",
			"fieldtype": "Link",
			"options": "Personal Data Category",
			"width": 150,
		},
		{"label": _("Sensitive"), "fieldname": "sensitive", "fieldtype": "Check", "width": 80},
		{"label": _("Kept For"), "fieldname": "retention", "fieldtype": "Data", "width": 230},
		{"label": _("Shared With"), "fieldname": "processors", "fieldtype": "Data", "width": 180},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
		{"label": _("Data Steward"), "fieldname": "data_steward", "fieldtype": "Link", "options": "User", "width": 140},
		{"label": _("Reviewed By"), "fieldname": "confirmed_by", "fieldtype": "Link", "options": "User", "width": 140},
		{"label": _("Reviewed On"), "fieldname": "confirmed_on", "fieldtype": "Datetime", "width": 150},
		{
			"label": _("Map Entry"),
			"fieldname": "name",
			"fieldtype": "Link",
			"options": "Personal Data Field",
			"width": 200,
		},
	]
