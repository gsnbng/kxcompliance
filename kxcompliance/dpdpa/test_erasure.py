# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.utils import add_days, add_to_date, now_datetime

from kxcompliance.dpdpa import catalogue, erasure
from kxcompliance.testing import IntegrationTestCase, as_user

PURPOSE = "_Test Lead Follow-up"
COMPANY = "_Test Erasure Co"  # the rule looks only at leads of this company, never at real ones
EMAIL = "_test.erasure@example.com"
SETTINGS = "DPDP Settings"


def map_field(fieldname, action, category=catalogue.CONTACT):
	values = {
		"status": "Confirmed",
		"category": category,
		"processing_purpose": PURPOSE,
		"data_principal_type": catalogue.LEAD,
		"erasure_action": action,
		"field_missing": 0,
	}
	name = f"Lead.{fieldname}"
	if frappe.db.exists("Personal Data Field", name):
		frappe.db.set_value("Personal Data Field", name, values)
	else:
		frappe.get_doc(
			{"doctype": "Personal Data Field", "reference_doctype": "Lead", "fieldname": fieldname, **values}
		).insert()


def make_lead(last_changed_days_ago=0, email=EMAIL):
	lead = frappe.get_doc(
		{
			"doctype": "Lead",
			"first_name": "Old",
			"last_name": "Lead",
			"company_name": COMPANY,
			"email_id": email,
			"mobile_no": "9845012345",
		}
	).insert(ignore_permissions=True)
	lead.last_name = "Lead Again"  # a change, so there is history to erase
	lead.save(ignore_permissions=True)
	if last_changed_days_ago:
		frappe.db.set_value(
			"Lead", lead.name, "modified", add_days(now_datetime(), -last_changed_days_ago), update_modified=False
		)
	return lead.name


class ErasureTestCase(IntegrationTestCase):
	def setUp(self):
		# Never send real mail from a test, and leave DPDP Settings and its cache as found.
		sending = patch("frappe.sendmail")
		self.sent = sending.start()
		self.addCleanup(sending.stop)
		saved = frappe.db.get_singles_dict(SETTINGS, cast=False)

		def restore():
			frappe.db.set_single_value(SETTINGS, {k: v for k, v in saved.items() if k not in ("name", "doctype")})
			frappe.clear_document_cache(SETTINGS, SETTINGS)

		self.addCleanup(restore)

		# Frappe 15 rolls back after the whole class, not after each test.
		for name in frappe.get_all("Lead", {"company_name": COMPANY}, pluck="name"):
			frappe.delete_doc("Lead", name, force=True, ignore_permissions=True)
		frappe.db.delete("Erasure Item", {"reference_doctype": "Lead"})
		frappe.db.delete("Erasure Batch", {"retention_rule": "Lead"})
		frappe.db.delete("Erasure Batch", {"source": "Person asked"})
		frappe.delete_doc_if_exists("Data Processor", "_Test CRM Vendor", force=True)
		frappe.delete_doc_if_exists("Processing Purpose", PURPOSE, force=True)
		purpose = frappe.get_doc(
			{
				"doctype": "Processing Purpose",
				"purpose_name": PURPOSE,
				"lawful_ground": "Consent (s.6)",
				"description": "Following up enquiries.",
				"data_principals": [{"data_principal_type": catalogue.LEAD}],
				"retention_period": 1,
				"retention_unit": "Years",
				"retention_from": "Last activity",
			}
		).insert()
		purpose.status = "Approved"
		purpose.save()
		map_field("email_id", "Anonymise")
		map_field("mobile_no", "Blank")
		map_field("first_name", "Keep (required by law)", catalogue.IDENTITY)

		erasure.seed_rules()
		rule = frappe.get_doc("Retention Rule", "Lead")
		rule.update(
			{
				"enabled": 1,
				"starts_from": "modified",
				"only_when_field": "company_name",
				"only_when_value": COMPANY,
				"batch_size": 50,
			}
		)
		rule.save()


class TestRetentionRun(ErasureTestCase):
	def test_notice_then_erase(self):
		old = make_lead(last_changed_days_ago=400)
		make_lead(email="_test.recent@example.com")  # changed today: not due
		frappe.get_doc(
			{
				"doctype": "Data Processor",
				"processor_name": "_Test CRM Vendor",
				"services": "Hosts the CRM",
				"purposes": [{"processing_purpose": PURPOSE}],
				"categories": [{"category": catalogue.CONTACT}],
			}
		).insert()

		batch = erasure.propose("Lead")
		items = frappe.get_all(
			"Erasure Item", {"erasure_batch": batch}, ["reference_name", "fields_to_erase", "email"]
		)
		self.assertEqual([i.reference_name for i in items], [old])
		self.assertEqual(sorted(items[0].fields_to_erase.splitlines()), ["email_id: Anonymise", "mobile_no: Blank"])
		self.assertEqual(items[0].email, EMAIL)
		self.assertIsNone(erasure.propose("Lead"))  # already waiting

		with self.assertRaises(frappe.ValidationError):  # people are told first
			erasure.erase(batch)
		self.assertEqual(erasure.send_notices(batch), 1)
		self.assertEqual(self.sent.call_args.kwargs["recipients"], [EMAIL])
		with self.assertRaises(frappe.ValidationError):  # not before the notice period ends
			erasure.erase(batch)

		frappe.db.set_value("Erasure Batch", batch, "erase_after", add_to_date(now_datetime(), hours=-1))
		self.assertEqual(erasure.erase(batch)["erased"], 1)
		lead = frappe.db.get_value("Lead", old, ["email_id", "mobile_no", "first_name"], as_dict=True)
		self.assertTrue(lead.email_id.startswith("erased-") and lead.email_id.endswith("@erased.invalid"))
		self.assertFalse(lead.mobile_no)
		self.assertEqual(lead.first_name, "Old")  # kept: required by law
		self.assertFalse(frappe.db.exists("Version", {"ref_doctype": "Lead", "docname": old}))
		task = frappe.db.get_value(
			"ToDo", {"reference_type": "Erasure Batch", "reference_name": batch}, "description"
		)
		self.assertIn("_Test CRM Vendor", task)

	def test_a_person_who_comes_back_is_kept(self):
		old = make_lead(last_changed_days_ago=400)
		batch = erasure.propose("Lead")
		erasure.send_notices(batch)
		frappe.db.set_value("Lead", old, "modified", add_to_date(now_datetime(), minutes=5), update_modified=False)
		frappe.db.set_value("Erasure Batch", batch, "erase_after", add_to_date(now_datetime(), hours=-1))
		self.assertEqual(erasure.erase(batch)["kept"], 1)
		self.assertEqual(frappe.db.get_value("Lead", old, "email_id"), EMAIL)

	def test_unapproved_purposes_are_never_erased(self):
		make_lead(last_changed_days_ago=400)
		frappe.db.set_value("Processing Purpose", PURPOSE, "status", "Draft")
		self.assertIsNone(erasure.propose("Lead"))

	def test_cancelled_batch_keeps_everyone(self):
		old = make_lead(last_changed_days_ago=400)
		batch = erasure.propose("Lead")
		erasure.cancel(batch)
		self.assertEqual(frappe.db.get_value("Erasure Batch", batch, ["status", "kept"]), ("Cancelled", 1))
		self.assertEqual(frappe.db.get_value("Lead", old, "email_id"), EMAIL)

	def test_only_the_dpo_erases(self):
		make_lead(last_changed_days_ago=400)
		batch = erasure.propose("Lead")
		with as_user("Guest"), self.assertRaises(frappe.PermissionError):
			erasure.send_notices(batch)


class TestErasureOnRequest(ErasureTestCase):
	def test_erased_at_once_when_asked(self):
		lead = make_lead()  # recent: the person asked, so retention does not matter
		frappe.db.delete("Data Principal", {"email": EMAIL})
		request = frappe.get_doc(
			{
				"doctype": "Privacy Request",
				"source": "Recorded by staff",
				"requester_email": EMAIL,
				"requester_name": "Old Lead",
				"request_type": "Erase my data",
				"details": "Please erase my data",
			}
		).insert()
		batch = erasure.prepare_for_request(request.name)
		self.assertEqual(frappe.db.get_value("Erasure Batch", batch, "source"), "Person asked")
		self.assertEqual(erasure.erase(batch)["erased"], 1)
		self.assertFalse(frappe.db.get_value("Lead", lead, "mobile_no"))
		self.assertEqual(frappe.db.get_value("Lead", lead, "first_name"), "Old")


class TestReplacement(IntegrationTestCase):
	def test_values(self):
		df = frappe._dict
		self.assertEqual(erasure.replacement(df(fieldtype="Int", fieldname="age"), "Blank", "k"), 0)
		self.assertIsNone(erasure.replacement(df(fieldtype="Data", fieldname="city"), "Blank", "k"))
		self.assertIs(
			erasure.replacement(df(fieldtype="Date", fieldname="dob", reqd=1), "Blank", "k"), erasure.CANNOT_ERASE
		)
		email = erasure.replacement(
			df(fieldtype="Data", fieldname="email_id", options="Email", reqd=1), "Anonymise", "k"
		)
		self.assertTrue(email.endswith("@erased.invalid"))
		anonymous = erasure.replacement(df(fieldtype="Data", fieldname="lead_name"), "Anonymise", "k")
		self.assertTrue(anonymous.startswith("Erased "))

	def test_rule_needs_a_date_field(self):
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{"doctype": "Retention Rule", "reference_doctype": "Supplier", "starts_from": "supplier_name"}
			).insert()
