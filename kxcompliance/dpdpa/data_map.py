# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The personal-data map: which field of which DocType holds personal data.

The scan reads every DocType's fields, its customisations included, and proposes a Personal Data
Field for each one whose name or type suggests personal data. A Data Steward then confirms it, or
marks it as not personal data. The scan never changes a field someone has reviewed; it only adds
new proposals and flags mapped fields that no longer exist."""

import re

import frappe
from frappe import _

from kxcompliance.dpdpa import catalogue
from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

PERSONAL_DATA_FIELD = "Personal Data Field"
# The Dpdpa module's own record types are left out of the scan, except these, which hold people's data.
PEOPLE_IN_DPDPA = ("Family Member",)
SCANNERS = ("System Manager", DATA_PROTECTION_OFFICER)

# Field types that store a value a person could be identified by.
STORED_TYPES = {
	"Data",
	"Small Text",
	"Text",
	"Long Text",
	"Text Editor",
	"Select",
	"Date",
	"Datetime",
	"Int",
	"Float",
	"Currency",
	"Phone",
	"Geolocation",
	"Attach",
	"Attach Image",
	"Read Only",
}

# Field names, by category, in the order they are tried: a father's name is family data before it
# is a name, and a provident fund account is an identifier before it is a bank detail.
NAME_RULES = (
	(
		catalogue.FAMILY,
		r"(^|_)(family|family_background|dependents?|spouse|children|child_name|child_age|kids?|father|mother"
		r"|guardian|relation|relationship|person_to_be_contacted)(_|$)",
	),
	(
		catalogue.GOVERNMENT_ID,
		r"(^|_)(pan|aadhaar|aadhar|adhaar|passport|voter|uan|esic|pf_number|provident_fund|tax_id"
		r"|driving_licen[cs]e)(_|$)",
	),
	(catalogue.HEALTH, r"(^|_)(blood_group|medical|health|disability|disabilities|allergy|allergies|illness)(_|$)"),
	(
		catalogue.FINANCIAL,
		r"(^|_)(bank_ac_no|bank_account_no|account_no|account_number|iban|ifsc|ifsc_code|micr|micr_code|upi_id"
		r"|salary|ctc|gross_pay|net_pay)$",
	),
	(catalogue.LOCATION, r"(^|_)(latitude|longitude|geolocation|gps)(_|$)"),
	(catalogue.ONLINE, r"(^|_)(ip|ip_address|user_agent|device_id|mac_address|imei)$"),
	(
		catalogue.CONTACT,
		r"(^|_)(email|email_id|email_address|phone|phone_no|phone_number|mobile|mobile_no|mobile_number"
		r"|cell_number|whatsapp|whatsapp_no|contact_no|contact_number|fax)$"
		r"|(^|_)address_line[12]$|^(current_|permanent_)?address$|address_display$|^(pincode|pin_code|postal_code)$",
	),
	(
		catalogue.IDENTITY,
		r"^(first|middle|last|full)_name$"
		r"|^(employee|customer|lead|applicant|contact|person|patient|driver|student|candidate|party|supplier"
		r"|nominee|referrer)_name$"
		r"|^(contact_display|contact_person|gender|date_of_birth|dob|birth_date|marital_status|nationality"
		r"|photo|user_image)$",
	),
)
NAME_PATTERNS = tuple((category, re.compile(pattern)) for category, pattern in NAME_RULES)

# Fields the names alone would miss.
KNOWN_FIELDS = {("Employee", "image"): catalogue.IDENTITY}
# Links are skipped, as they point to a record rather than hold data, except to these lists of values.
LINKED_PERSONAL_DATA = {"Gender": catalogue.IDENTITY}


def classify(doctype: str, df) -> tuple[str | None, str | None]:
	"""The category of personal data a field probably holds, and why it was chosen."""
	if df.fieldtype == "Link" and df.options in LINKED_PERSONAL_DATA:
		return LINKED_PERSONAL_DATA[df.options], _("Field links to {0}").format(df.options)
	if df.fieldtype not in STORED_TYPES or df.get("is_virtual"):
		return None, None
	known = KNOWN_FIELDS.get((doctype, df.fieldname))
	if known:
		return known, _("Known personal-data field")
	if df.fieldtype == "Geolocation":
		return catalogue.LOCATION, _("Field type is Geolocation")
	if df.fieldtype == "Phone" or (df.fieldtype == "Data" and df.options in ("Email", "Phone")):
		return catalogue.CONTACT, _("Field holds an email or phone number")
	fieldname = (df.fieldname or "").lower()
	for category, pattern in NAME_PATTERNS:
		if pattern.search(fieldname):
			return category, _("Field name suggests {0}").format(category)
	return None, None


def doctypes_to_scan() -> list[str]:
	"""Every DocType that stores records: Single settings and virtual DocTypes are left out, and so
	is the Dpdpa module, which holds the map itself, but for its records about people."""
	DocType = frappe.qb.DocType("DocType")
	return (
		frappe.qb.from_(DocType)
		.select(DocType.name)
		.where((DocType.issingle == 0) & (DocType.is_virtual == 0))
		.where((DocType.module != "Dpdpa") | DocType.name.isin(PEOPLE_IN_DPDPA))
		.orderby(DocType.name)
		.run(pluck=True)
	)


def scan(doctypes: list[str] | None = None, notify: str | None = None) -> dict:
	"""Propose a Personal Data Field for each new field that looks personal, and flag mapped fields
	that are gone. Limited to the given DocTypes, it flags only theirs."""
	Field = frappe.qb.DocType(PERSONAL_DATA_FIELD)
	query = frappe.qb.from_(Field).select(Field.name, Field.reference_doctype, Field.fieldname, Field.field_missing)
	if doctypes:
		query = query.where(Field.reference_doctype.isin(doctypes))
	mapped = {(r.reference_doctype, r.fieldname): r for r in query.run(as_dict=True)}

	present, proposed = set(), 0
	for doctype in doctypes or doctypes_to_scan():
		try:
			meta = frappe.get_meta(doctype)
		except Exception:  # a DocType whose app is gone: its mapped fields are flagged below
			continue
		for df in meta.fields:
			key = (doctype, df.fieldname)
			if key in mapped:
				present.add(key)
				continue
			category, reason = classify(doctype, df)
			if category:
				propose(meta, df, category, reason)
				proposed += 1

	flagged = 0
	for key, row in mapped.items():
		missing = int(key not in present)
		if missing != row.field_missing:
			frappe.db.set_value(PERSONAL_DATA_FIELD, row.name, "field_missing", missing)
			flagged += missing

	result = {"proposed": proposed, "flagged": flagged}
	if notify:
		frappe.publish_realtime(
			"msgprint",
			_("The personal-data scan proposed {0} new fields and found {1} mapped fields that no longer exist.").format(
				proposed, flagged
			),
			user=notify,
		)
	return result


def propose(meta, df, category: str, reason: str):
	purpose, principal = catalogue.suggest(meta.name, meta.module, category)
	# A suggestion the DPO has since renamed or deleted is left for the steward to choose.
	category = _existing("Personal Data Category", category)
	purpose = _existing("Processing Purpose", purpose)
	principal = _existing("Data Principal Type", principal)
	frappe.get_doc(
		{
			"doctype": PERSONAL_DATA_FIELD,
			"reference_doctype": meta.name,
			"fieldname": df.fieldname,
			"status": "Proposed",
			"category": category,
			"processing_purpose": purpose,
			"data_principal_type": principal,
			"found_by": "Scan",
			"match_reason": reason,
		}
	).insert(ignore_permissions=True)


def _existing(doctype: str, name: str | None) -> str | None:
	return name if name and frappe.db.exists(doctype, name, cache=True) else None


def scan_weekly():
	"""Catch fields added by customisations and updates since the last scan."""
	scan()


@frappe.whitelist()
def start_scan() -> str:
	if set(SCANNERS).isdisjoint(frappe.get_roles()):
		raise frappe.PermissionError(_("Only the Data Protection Officer or a System Manager can run the scan."))
	frappe.enqueue(
		"kxcompliance.dpdpa.data_map.scan",
		queue="long",
		timeout=3600,
		job_id=f"dpdpa-scan-{frappe.local.site}",
		deduplicate=True,
		notify=frappe.session.user,
	)
	return _("The scan has started. You will see a message here when it finishes, in a few minutes.")
