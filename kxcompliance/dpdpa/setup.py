# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Setting up the Dpdpa module: its roles, the defaults of DPDP Settings, the starting entries of the
data map, and a first scan for personal data."""

import frappe

from kxcompliance.dpdpa import rules
from kxcompliance.dpdpa.contact import COMPLIANCE_SETTINGS, SHARED_FIELDS
from kxcompliance.install import create_role

DPDP_SETTINGS = "DPDP Settings"

DATA_PROTECTION_OFFICER = "Data Protection Officer"
GRIEVANCE_OFFICER = "Grievance Officer"
DATA_STEWARD = "Data Steward"
DPDP_AUDITOR = "DPDP Auditor"
ROLES = (DATA_PROTECTION_OFFICER, GRIEVANCE_OFFICER, DATA_STEWARD, DPDP_AUDITOR)

SETTINGS_DEFAULTS = {
	"response_days": rules.MAX_RESPONSE_DAYS,
	"first_reminder_days": 60,
	"escalate_after_days": 80,
	"board_report_hours": rules.MAX_BOARD_REPORT_HOURS,
	"cert_in_hours": rules.MAX_CERT_IN_HOURS,
	"erasure_notice_hours": rules.MIN_ERASURE_NOTICE_HOURS,
	"log_retention_days": rules.MIN_LOG_RETENTION_DAYS,
	"privacy_page_enabled": 1,
	"code_valid_minutes": 10,
	"contact_role": "Person answering for the company",
}


def set_up():
	# Imported here: both import this module's role names.
	from kxcompliance.dpdpa import catalogue, data_map, erasure

	for role in ROLES:
		create_role(role, desk_access=1)
	set_settings_defaults()
	catalogue.seed()
	data_map.scan()
	erasure.seed_rules()
	let_officers_read_view_log()
	from kxcompliance.dpdpa import family

	family.mark_tracking_purposes()


def let_officers_read_view_log():
	"""Frappe's View Log, which records who opened a protected record, is readable by System
	Managers only; the DPO and auditors read it too (Rule 6: logs and oversight)."""
	from frappe.permissions import add_permission

	for role in (DATA_PROTECTION_OFFICER, DPDP_AUDITOR):
		if not frappe.db.exists("Custom DocPerm", {"parent": "View Log", "role": role, "permlevel": 0}):
			add_permission("View Log", role, 0)


def set_settings_defaults():
	"""Fill what is empty: a Single does not take its defaults by itself, and a site's own
	choices are kept."""
	stored = frappe.db.get_singles_dict(DPDP_SETTINGS, cast=False)
	values = {field: value for field, value in SETTINGS_DEFAULTS.items() if stored.get(field) in (None, "")}

	company = frappe.defaults.get_global_default("company")
	if company and not stored.get("company"):
		values["company"] = company
	if company and not stored.get("fiduciary_name"):
		values["fiduciary_name"] = company

	# The grievance officer the app's notice already names.
	compliance = frappe.db.get_singles_dict(COMPLIANCE_SETTINGS, cast=False)
	for dpdp_field, compliance_field in SHARED_FIELDS:
		if not stored.get(dpdp_field) and compliance.get(compliance_field):
			values[dpdp_field] = compliance.get(compliance_field)

	for field, value in values.items():
		frappe.db.set_single_value(DPDP_SETTINGS, field, value)
	if values:
		frappe.clear_document_cache(DPDP_SETTINGS, DPDP_SETTINGS)
