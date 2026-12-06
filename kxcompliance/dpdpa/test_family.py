# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.utils import add_days, add_months, today

from kxcompliance.dpdpa import catalogue, family, safeguards
from kxcompliance.testing import IntegrationTestCase

SETTINGS = "DPDP Settings"
PURPOSE = catalogue.FAMILY_BENEFITS
TEST_NAME = "_Test Child"


def years_ago(years, days=0):
	return add_days(add_months(today(), -12 * years), -days)


class FamilyTestCase(IntegrationTestCase):
	def setUp(self):
		# Never send mail from a test, and leave DPDP Settings and its cache as found.
		sending = patch("frappe.sendmail")
		sending.start()
		self.addCleanup(sending.stop)
		saved = frappe.db.get_singles_dict(SETTINGS, cast=False)

		def restore():
			frappe.db.set_single_value(SETTINGS, {k: v for k, v in saved.items() if k not in ("name", "doctype")})
			frappe.clear_document_cache(SETTINGS, SETTINGS)

		self.addCleanup(restore)
		frappe.db.set_single_value(SETTINGS, "contact_email", "privacy@example.com")
		frappe.clear_document_cache(SETTINGS, SETTINGS)

		self.employee = frappe.get_all("Employee", pluck="name", limit=1)
		if not self.employee:
			self.skipTest("No employee on this site")
		self.employee = self.employee[0]
		# Frappe 15 rolls back after the whole class, not after each test.
		frappe.db.set_value("Processing Purpose", PURPOSE, "is_tracking", 0)
		for name in frappe.get_all("Family Member", {"full_name": ("like", "_Test%")}, pluck="name"):
			frappe.db.delete("Consent Record", {"reference_doctype": "Family Member", "reference_name": name})
			frappe.delete_doc("Family Member", name, force=True, ignore_permissions=True)

	def member(self, years, **values):
		return frappe.get_doc(
			{
				"doctype": "Family Member",
				"employee": self.employee,
				"full_name": TEST_NAME,
				"relationship": "Daughter",
				"date_of_birth": years_ago(years),
				"processing_purpose": PURPOSE,
				**values,
			}
		).insert()

	def publish_family_notice(self):
		purpose = frappe.get_doc("Processing Purpose", PURPOSE)
		if purpose.status != "Approved":
			purpose.status = "Approved"
			purpose.save()
		self.member(10)  # so the map has the field
		frappe.db.set_value(
			"Personal Data Field",
			"Family Member.full_name",
			{
				"status": "Confirmed",
				"category": catalogue.FAMILY,
				"processing_purpose": PURPOSE,
				"data_principal_type": catalogue.FAMILY_MEMBER,
			},
		)
		for name in frappe.get_all("Privacy Notice", {"data_principal_type": catalogue.FAMILY_MEMBER}, pluck="name"):
			frappe.db.delete("Consent Record", {"privacy_notice": name})
			frappe.delete_doc("Privacy Notice", name, force=True, ignore_permissions=True)
		shown = frappe.get_doc(
			{
				"doctype": "Privacy Notice",
				"data_principal_type": catalogue.FAMILY_MEMBER,
				"purposes": [{"processing_purpose": PURPOSE}],
			}
		).insert()
		shown.write_notice()
		shown.publish()


class TestFamilyMember(FamilyTestCase):
	def test_age_and_whose_consent(self):
		child = self.member(10)
		self.assertEqual((child.age, child.is_minor, child.consent_status), (10, 1, "Needed from parent"))
		adult = self.member(40, relationship="Father")
		self.assertEqual((adult.is_minor, adult.consent_status), (0, "Needed from them"))
		with self.assertRaises(frappe.ValidationError):
			self.member(-1)

	def test_parent_consents_for_a_child(self):
		self.publish_family_notice()
		child = self.member(10)
		values = family.consent_defaults(child.name)
		self.assertEqual(values["given_by"], family.PARENT)
		self.assertEqual(values["guardian_verification"], family.HELD)

		consent = frappe.get_doc({"doctype": "Consent Record", **values, "method": "In the app", "send_confirmation": 0})
		consent.insert()
		consent.submit()
		child.reload()
		self.assertEqual((child.consent_status, child.consent_record), ("Given", consent.name))
		self.assertIn("(parent)", child.consent_given_by)

		consent.withdraw("Written request")
		child.reload()
		self.assertEqual(child.consent_status, "Withdrawn")

	def test_a_child_cannot_consent_alone(self):
		self.publish_family_notice()
		child = self.member(10)
		values = family.consent_defaults(child.name)
		values.update({"given_by": "The person", "guardian_name": None, "guardian_verification": None})
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({"doctype": "Consent Record", **values, "method": "In the app"}).insert()

	def test_the_parent_must_be_verified(self):
		self.publish_family_notice()
		values = family.consent_defaults(self.member(10).name)
		values["guardian_verification"] = None
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({"doctype": "Consent Record", **values, "method": "In the app"}).insert()

	def test_no_tracking_of_children(self):
		purpose = frappe.get_doc("Processing Purpose", PURPOSE)
		purpose.is_tracking = 1
		with self.assertRaises(frappe.ValidationError):  # it covers employees' family members
			purpose.save()

		self.publish_family_notice()
		values = family.consent_defaults(self.member(10).name)
		frappe.db.set_value("Processing Purpose", PURPOSE, "is_tracking", 1)
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({"doctype": "Consent Record", **values, "method": "In the app"}).insert()

	def test_turning_eighteen(self):
		self.publish_family_notice()
		child = self.member(17)
		consent = frappe.get_doc(
			{"doctype": "Consent Record", **family.consent_defaults(child.name), "method": "In the app", "send_confirmation": 0}
		)
		consent.insert()
		consent.submit()
		# A year on: move the birthday back so they are now 18.
		frappe.db.set_value("Family Member", child.name, "date_of_birth", years_ago(18, days=1))
		family.run_daily()
		child.reload()
		self.assertEqual((child.is_minor, child.consent_status), (0, "Needed from them"))
		self.assertTrue(frappe.db.exists("ToDo", {"reference_type": "Family Member", "reference_name": child.name}))

	def test_safeguard_check_counts_children_without_consent(self):
		self.member(10)
		self.assertEqual(safeguards.check_children()["status"], "Fail")
