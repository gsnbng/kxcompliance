# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe

from kxcompliance.dpdpa import access_review, catalogue, safeguards
from kxcompliance.dpdpa.doctype.field_protection.field_protection import LEVEL
from kxcompliance.testing import IntegrationTestCase, as_user

TEST_USER = "_test.sales@example.com"


def confirm_sensitive(doctype, fieldname):
	values = {
		"status": "Confirmed",
		"category": catalogue.GOVERNMENT_ID,
		"sensitive": 1,
		"processing_purpose": catalogue.MARKETING,
		"data_principal_type": catalogue.LEAD,
		"field_missing": 0,
	}
	name = f"{doctype}.{fieldname}"
	if frappe.db.exists("Personal Data Field", name):
		frappe.db.set_value("Personal Data Field", name, values)
	else:
		frappe.get_doc(
			{"doctype": "Personal Data Field", "reference_doctype": doctype, "fieldname": fieldname, **values}
		).insert()


class SafeguardTestCase(IntegrationTestCase):
	def setUp(self):
		# Never send mail from a test; permissions and metadata are cached outside the rollback.
		sending = patch("frappe.sendmail")
		sending.start()
		self.addCleanup(sending.stop)
		self.addCleanup(frappe.clear_cache, doctype="Lead")
		confirm_sensitive("Lead", "mobile_no")


class TestChecks(SafeguardTestCase):
	def test_access_settings(self):
		weak = frappe._dict(
			enable_two_factor_auth=0,
			enable_password_policy=1,
			minimum_password_score="2",
			allow_consecutive_login_attempts=0,
			allow_login_after_fail=60,
			session_expiry="170:00",
		)
		self.assertEqual(safeguards.check_two_factor(weak)["status"], "Fail")
		self.assertEqual(safeguards.check_passwords(weak)["status"], "Warn")
		self.assertEqual(safeguards.check_lockout(weak)["status"], "Fail")
		self.assertEqual(safeguards.check_sessions(weak)["status"], "Fail")
		strong = frappe._dict(
			weak, minimum_password_score="4", allow_consecutive_login_attempts=5, session_expiry="06:00"
		)
		self.assertEqual(safeguards.check_passwords(strong)["status"], "Pass")
		self.assertEqual(safeguards.check_lockout(strong)["status"], "Pass")
		self.assertEqual(safeguards.check_sessions(strong)["status"], "Pass")

	def test_logs_kept_a_year(self):
		short = frappe._dict(logs_to_clear=[frappe._dict(ref_doctype="Activity Log", days=90)])
		with patch.object(safeguards.frappe, "get_single", return_value=short):
			self.assertEqual(safeguards.check_logs()["status"], "Fail")
		long = frappe._dict(logs_to_clear=[frappe._dict(ref_doctype="Activity Log", days=400)])
		with patch.object(safeguards.frappe, "get_single", return_value=long):
			self.assertEqual(safeguards.check_logs()["status"], "Pass")

	def test_sensitive_doctypes_follow_the_map(self):
		self.assertIn("Lead", safeguards.sensitive_doctypes())
		confirm_sensitive("Employee Education", "school_univ")
		self.assertIn("Employee", safeguards.sensitive_doctypes())  # a table counts as its record

	def test_daily_run_records_results(self):
		doc = frappe.get_doc("Safeguard Check", safeguards.run())
		self.assertEqual(doc.passed + doc.warnings + doc.failures, len(doc.results))
		self.assertIn("Logs kept a year", [r.check for r in doc.results])


class TestFieldProtection(SafeguardTestCase):
	def make(self, roles=("Sales Manager",)):
		frappe.delete_doc_if_exists("Field Protection", "Lead", force=True)
		return frappe.get_doc(
			{"doctype": "Field Protection", "reference_doctype": "Lead", "allowed_roles": [{"role": r} for r in roles]}
		).insert()

	def test_apply_then_undo(self):
		if frappe.db.exists("Custom DocPerm", {"parent": "Lead", "permlevel": LEVEL}):
			self.skipTest("Lead already uses this permission level")
		protection = self.make()
		self.assertIn("mobile_no", protection.sensitive_fields)
		protection.apply()
		frappe.clear_cache(doctype="Lead")
		meta = frappe.get_meta("Lead")
		self.assertEqual(meta.get_field("mobile_no").permlevel, LEVEL)
		self.assertTrue(meta.track_views)
		self.assertTrue(
			frappe.db.exists("Custom DocPerm", {"parent": "Lead", "role": "Sales Manager", "permlevel": LEVEL})
		)
		self.assertFalse(
			frappe.db.exists("Custom DocPerm", {"parent": "Lead", "role": "Sales User", "permlevel": LEVEL})
		)

		protection.reload()
		protection.undo()
		frappe.clear_cache(doctype="Lead")
		self.assertEqual(frappe.get_meta("Lead").get_field("mobile_no").permlevel, 0)
		self.assertFalse(frappe.db.exists("Custom DocPerm", {"parent": "Lead", "permlevel": LEVEL}))

	def test_a_role_must_open_the_record(self):
		protection = self.make(roles=("Supplier",))
		with self.assertRaises(frappe.ValidationError):
			protection.apply()

	def test_mandatory_fields_are_not_hidden(self):
		confirm_sensitive("Employee", "first_name")
		frappe.delete_doc_if_exists("Field Protection", "Employee", force=True)
		protection = frappe.get_doc({"doctype": "Field Protection", "reference_doctype": "Employee"}).insert()
		self.assertIn("first_name: mandatory", protection.not_hidden)

	def test_only_the_dpo_applies(self):
		protection = self.make()
		with as_user("Guest"), self.assertRaises(frappe.PermissionError):
			protection.apply()


class TestAccessReview(SafeguardTestCase):
	def test_review_and_remove(self):
		if not frappe.db.exists("User", TEST_USER):
			frappe.get_doc(
				{"doctype": "User", "email": TEST_USER, "first_name": "Test Sales", "send_welcome_email": 0}
			).insert()
		frappe.get_doc("User", TEST_USER).add_roles("Sales User")
		frappe.db.delete("Access Review", {"period": "_TEST-Q1"})

		name = access_review.create_review("_TEST-Q1")
		self.assertIsNone(access_review.create_review("_TEST-Q1"))  # once a quarter
		review = frappe.get_doc("Access Review", name)
		mine = next(row for row in review.entries if row.user == TEST_USER)
		self.assertIn("Sales User", mine.roles)

		for row in review.entries:
			row.decision = "Remove" if row.user == TEST_USER else ""
		review.save()
		self.assertEqual(review.apply_decisions()["removed"], 1)
		self.assertNotIn("Sales User", frappe.get_roles(TEST_USER))
		self.assertEqual(frappe.db.get_value("Access Review", name, "status"), "Open")  # others undecided

		review.reload()
		for row in review.entries:
			row.decision = row.decision or "Keep"
		review.save()
		review.apply_decisions()
		self.assertEqual(frappe.db.get_value("Access Review", name, "status"), "Completed")

	def test_quarter_names(self):
		self.assertEqual(access_review.quarter("2027-02-10"), "2027-Q1")
		self.assertEqual(access_review.quarter("2027-10-01"), "2027-Q4")
