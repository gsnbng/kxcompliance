# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""One person across the ERP: a Data Principal lists the records about them, found by their email
and mobile number, so that a request about "my data" can be answered from all of them."""

import re

import frappe
from frappe import _
from frappe.utils import now_datetime
from pypika.functions import Replace

DATA_PRINCIPAL = "Data Principal"

# Record type: (email fields, mobile fields)
SOURCES = {
	"Employee": (("prefered_email", "personal_email", "company_email"), ("cell_number",)),
	"Contact": (("email_id",), ("mobile_no", "phone")),
	"Lead": (("email_id",), ("mobile_no", "phone")),
	"Customer": (("email_id",), ("mobile_no",)),
	"Supplier": (("email_id",), ("mobile_no",)),
	"Job Applicant": (("email_id",), ("phone_number",)),
	"User": (("email",), ("mobile_no", "phone")),
}
# A contact's other addresses and numbers, in its own tables: (table, field, what it holds)
CONTACT_TABLES = (("Contact Email", "email_id", "email"), ("Contact Phone", "phone", "mobile"))
NOT_PEOPLE = {"User": ("Administrator", "Guest")}


def last_digits(mobile: str | None) -> str:
	"""The last ten digits, so +91 98450 12345 and 9845012345 match."""
	digits = re.sub(r"\D", "", mobile or "")
	return digits[-10:] if len(digits) >= 10 else ""


def bare(column):
	"""A stored number without its spaces and dashes, so its last ten digits can be matched."""
	return Replace(Replace(column, " ", ""), "-", "")


def find_records(email: str | None, mobile: str | None = None) -> list[tuple[str, str, str]]:
	"""(record type, record, matched on) for every record with this email or mobile number."""
	email = (email or "").strip().lower()
	digits = last_digits(mobile)
	if not (email or digits):
		return []
	found: dict[tuple[str, str], str] = {}

	def add(doctype, name, how):
		if name not in NOT_PEOPLE.get(doctype, ()):
			found.setdefault((doctype, name), how)

	for doctype, (email_fields, mobile_fields) in SOURCES.items():
		meta = frappe.get_meta(doctype)
		table = frappe.qb.DocType(doctype)
		if email:
			for field in (f for f in email_fields if meta.get_field(f)):
				for name in frappe.qb.from_(table).select(table.name).where(table[field] == email).run(pluck=True):
					add(doctype, name, _("Email ({0})").format(meta.get_label(field)))
		if digits:
			for field in (f for f in mobile_fields if meta.get_field(f)):
				query = frappe.qb.from_(table).select(table.name).where(bare(table[field]).like(f"%{digits}"))
				for name in query.run(pluck=True):
					add(doctype, name, _("Mobile ({0})").format(meta.get_label(field)))

	for child, field, kind in CONTACT_TABLES:
		value = email if kind == "email" else digits
		if not value:
			continue
		table = frappe.qb.DocType(child)
		match = table[field] == value if kind == "email" else bare(table[field]).like(f"%{value}")
		query = frappe.qb.from_(table).select(table.parent).where(match & (table.parenttype == "Contact"))
		for name in query.run(pluck=True):
			add("Contact", name, _("Email (Contact)") if kind == "email" else _("Mobile (Contact)"))

	return [(doctype, name, how) for (doctype, name), how in found.items()]


def add_records(doc) -> int:
	"""Add the records not yet listed on a Data Principal; returns how many were added."""
	listed = {(row.reference_doctype, row.reference_name) for row in doc.records}
	added = 0
	for doctype, name, how in find_records(doc.email, doc.mobile):
		if (doctype, name) not in listed:
			doc.append("records", {"reference_doctype": doctype, "reference_name": name, "matched_on": how})
			added += 1
	doc.records_found_on = now_datetime()
	return added


def for_email(email: str, full_name: str | None = None) -> str:
	"""The Data Principal with this email, made (with their records found) if there is none."""
	email = (email or "").strip().lower()
	name = frappe.db.get_value(DATA_PRINCIPAL, {"email": email})
	if name:
		return name
	doc = frappe.get_doc({"doctype": DATA_PRINCIPAL, "full_name": full_name or email, "email": email})
	add_records(doc)
	doc.insert(ignore_permissions=True)
	return doc.name
