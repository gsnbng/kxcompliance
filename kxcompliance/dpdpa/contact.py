# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The grievance officer is named in two places: DPDP Settings, where the DPDP programme is run,
and KX Compliance Settings, whose privacy notice the app shows. A change in either is copied to the
other, so the notice always names the officer the programme has.

The copy is written with set_single_value, which runs no hooks, so it cannot loop. A site whose
KX Compliance Settings come from another app (the kxcompliance_settings hook) keeps its own."""

import frappe

DPDP_SETTINGS = "DPDP Settings"
COMPLIANCE_SETTINGS = "KX Compliance Settings"

# (field in DPDP Settings, field in KX Compliance Settings)
SHARED_FIELDS = (
	("grievance_officer_name", "grievance_officer"),
	("grievance_officer_email", "grievance_email"),
)


def to_compliance_settings(dpdp):
	"""After DPDP Settings is saved."""
	stored = frappe.db.get_singles_dict(COMPLIANCE_SETTINGS, cast=False)
	_copy(
		{compliance: dpdp.get(field) or "" for field, compliance in SHARED_FIELDS},
		stored,
		COMPLIANCE_SETTINGS,
	)


def from_compliance_settings(doc, method=None):
	"""After KX Compliance Settings is saved (doc_events)."""
	if doc.doctype != COMPLIANCE_SETTINGS:
		return
	stored = frappe.db.get_singles_dict(DPDP_SETTINGS, cast=False)
	_copy({field: doc.get(compliance) or "" for field, compliance in SHARED_FIELDS}, stored, DPDP_SETTINGS)


def _copy(values: dict, stored: dict, doctype: str):
	changed = {field: value for field, value in values.items() if (stored.get(field) or "") != value}
	for field, value in changed.items():
		frappe.db.set_single_value(doctype, field, value)
	if changed:
		frappe.clear_document_cache(doctype, doctype)
