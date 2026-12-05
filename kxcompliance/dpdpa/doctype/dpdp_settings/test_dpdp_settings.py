# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe

from kxcompliance.dpdpa import rules
from kxcompliance.dpdpa.setup import DPDP_SETTINGS, ROLES, set_up
from kxcompliance.testing import IntegrationTestCase

COMPLIANCE_SETTINGS = "KX Compliance Settings"


def dpdp_settings(**values):
	doc = frappe.get_single(DPDP_SETTINGS)
	doc.update(values)
	return doc


class TestDPDPSettings(IntegrationTestCase):
	"""Each test leaves both settings as it found them: they are Singles on a working site."""

	def setUp(self):
		set_up()
		self.saved = {
			doctype: frappe.db.get_singles_dict(doctype, cast=False)
			for doctype in (DPDP_SETTINGS, COMPLIANCE_SETTINGS)
		}

	def tearDown(self):
		for doctype, values in self.saved.items():
			frappe.db.delete("Singles", {"doctype": doctype})
			for field, value in values.items():
				if value is not None:
					frappe.db.set_single_value(doctype, field, value)
			frappe.clear_document_cache(doctype, doctype)

	def test_roles_and_defaults_are_set_up(self):
		for role in ROLES:
			self.assertTrue(frappe.db.exists("Role", role), role)
		doc = frappe.get_single(DPDP_SETTINGS)
		self.assertEqual(doc.response_days, rules.MAX_RESPONSE_DAYS)
		self.assertEqual(doc.board_report_hours, rules.MAX_BOARD_REPORT_HOURS)
		self.assertEqual(doc.cert_in_hours, rules.MAX_CERT_IN_HOURS)
		self.assertEqual(doc.erasure_notice_hours, rules.MIN_ERASURE_NOTICE_HOURS)
		self.assertEqual(doc.log_retention_days, rules.MIN_LOG_RETENTION_DAYS)

	def test_set_up_keeps_what_the_site_chose(self):
		dpdp_settings(response_days=30, first_reminder_days=10, escalate_after_days=20).save()
		set_up()
		self.assertEqual(frappe.db.get_single_value(DPDP_SETTINGS, "response_days"), 30)

	def test_legal_limits_cannot_be_relaxed(self):
		for field, value in (
			("response_days", rules.MAX_RESPONSE_DAYS + 1),
			("board_report_hours", rules.MAX_BOARD_REPORT_HOURS + 1),
			("cert_in_hours", rules.MAX_CERT_IN_HOURS + 1),
			("erasure_notice_hours", rules.MIN_ERASURE_NOTICE_HOURS - 1),
			("log_retention_days", rules.MIN_LOG_RETENTION_DAYS - 1),
			("code_valid_minutes", 61),
		):
			with self.subTest(field=field), self.assertRaises(frappe.ValidationError):
				dpdp_settings(**{field: value}).save()

	def test_legal_limits_can_be_tightened(self):
		dpdp_settings(
			response_days=30,
			first_reminder_days=10,
			escalate_after_days=20,
			board_report_hours=24,
			erasure_notice_hours=96,
			log_retention_days=730,
		).save()
		self.assertEqual(frappe.db.get_single_value(DPDP_SETTINGS, "board_report_hours"), 24)

	def test_reminders_come_before_the_due_date_and_in_order(self):
		for remind, escalate in ((95, 0), (0, 90), (80, 60), (60, 60)):
			with self.subTest(remind=remind, escalate=escalate), self.assertRaises(frappe.ValidationError):
				dpdp_settings(
					response_days=90, first_reminder_days=remind, escalate_after_days=escalate
				).save()
		dpdp_settings(response_days=90, first_reminder_days=0, escalate_after_days=0).save()

	def test_name_shown_defaults_to_the_company(self):
		company = frappe.db.get_value("Company", {}, "name")
		if not company:
			self.skipTest("No company on this site")
		dpdp_settings(company=company, fiduciary_name="").save()
		self.assertEqual(frappe.db.get_single_value(DPDP_SETTINGS, "fiduciary_name"), company)

	def test_grievance_officer_is_the_same_in_both_settings(self):
		dpdp_settings(grievance_officer_name="Asha Rao", grievance_officer_email="asha@example.com").save()
		self.assertEqual(frappe.db.get_single_value(COMPLIANCE_SETTINGS, "grievance_officer"), "Asha Rao")
		self.assertEqual(
			frappe.db.get_single_value(COMPLIANCE_SETTINGS, "grievance_email"), "asha@example.com"
		)

		compliance = frappe.get_single(COMPLIANCE_SETTINGS)
		compliance.grievance_officer = "Vikram Iyer"
		compliance.grievance_email = "vikram@example.com"
		compliance.save()
		self.assertEqual(frappe.db.get_single_value(DPDP_SETTINGS, "grievance_officer_name"), "Vikram Iyer")
		self.assertEqual(
			frappe.db.get_single_value(DPDP_SETTINGS, "grievance_officer_email"), "vikram@example.com"
		)
