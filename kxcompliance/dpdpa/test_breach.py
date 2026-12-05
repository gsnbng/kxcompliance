# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.utils import add_to_date, get_datetime, now_datetime

from kxcompliance.dpdpa import breach
from kxcompliance.testing import IntegrationTestCase, as_user

BREACH = "Personal Data Breach"
COMPANY = "_Test Breach Co"
SETTINGS = "DPDP Settings"


def make_breach(hours_ago=1, **values):
	return frappe.get_doc(
		{
			"doctype": BREACH,
			"title": "_Test laptop stolen",
			"discovered_on": add_to_date(now_datetime(), hours=-hours_ago),
			"description": "A laptop with a customer list was stolen from a car.",
			**values,
		}
	).insert()


def make_lead(email):
	lead = frappe.get_doc({"doctype": "Lead", "first_name": "Affected", "company_name": COMPANY, "email_id": email})
	return lead.insert(ignore_permissions=True).name


class BreachTestCase(IntegrationTestCase):
	def setUp(self):
		# Never send mail from a test, and leave DPDP Settings and its cache as found.
		sending = patch("frappe.sendmail")
		self.sent = sending.start()
		self.addCleanup(sending.stop)
		saved = frappe.db.get_singles_dict(SETTINGS, cast=False)

		def restore():
			frappe.db.set_single_value(SETTINGS, {k: v for k, v in saved.items() if k not in ("name", "doctype")})
			frappe.clear_document_cache(SETTINGS, SETTINGS)

		self.addCleanup(restore)
		# Frappe 15 rolls back after the whole class, not after each test.
		for name in frappe.get_all(BREACH, {"title": ("like", "_Test%")}, pluck="name"):
			frappe.db.delete("Breach Notice", {"personal_data_breach": name})
			frappe.delete_doc(BREACH, name, force=True, ignore_permissions=True)
		for name in frappe.get_all("Lead", {"company_name": COMPANY}, pluck="name"):
			frappe.delete_doc("Lead", name, force=True, ignore_permissions=True)


class TestClocks(BreachTestCase):
	def test_three_clocks(self):
		doc = make_breach()
		discovered = get_datetime(doc.discovered_on)
		self.assertEqual(get_datetime(doc.cert_in_due_by), add_to_date(discovered, hours=6))
		self.assertEqual(get_datetime(doc.board_due_by), add_to_date(discovered, hours=72))
		self.assertEqual(doc.status, "Board not told")
		self.assertFalse(make_breach(is_cyber_incident=0).cert_in_due_by)

	def test_dates_follow_discovery(self):
		doc = make_breach(hours_ago=3)
		doc.board_intimated_on = add_to_date(now_datetime(), hours=-5)
		with self.assertRaises(frappe.ValidationError):
			doc.save()

	def test_alerts_as_deadlines_near(self):
		near_cert_in = make_breach(hours_ago=5).name  # CERT-In due within the hour
		near_board = make_breach(hours_ago=50, is_cyber_incident=0).name  # Board due within a day
		fresh = make_breach(hours_ago=1, is_cyber_incident=0).name
		breach.run_hourly()
		self.assertTrue(frappe.db.get_value(BREACH, near_cert_in, "cert_in_alerted_on"))
		self.assertFalse(frappe.db.get_value(BREACH, near_cert_in, "board_alerted_on"))
		self.assertTrue(frappe.db.get_value(BREACH, near_board, "board_alerted_on"))
		self.assertFalse(frappe.db.get_value(BREACH, fresh, "board_alerted_on"))


class TestTellingPeople(BreachTestCase):
	def test_prepare_and_send(self):
		first = make_lead("_test.affected1@example.com")
		second = make_lead("_test.affected2@example.com")
		third = make_lead(None)
		doc = make_breach(
			affected_records=[
				{"reference_doctype": "Lead", "scope": "One record", "reference_name": name}
				for name in (first, second, third)
			]
		)
		self.assertEqual(breach.prepare_notices(doc.name), 3)
		self.assertEqual(
			frappe.db.count("Breach Notice", {"personal_data_breach": doc.name, "status": "No Email"}), 1
		)
		self.assertEqual(frappe.db.get_value(BREACH, doc.name, "people_affected"), 3)

		with self.assertRaises(frappe.ValidationError):  # the notice needs Rule 7(1)'s content
			breach.send_notices(doc.name)
		frappe.db.set_value(
			BREACH,
			doc.name,
			{
				"likely_consequences": "Someone may call you pretending to be us.",
				"measures_taken": "We reported the theft and locked the laptop remotely.",
				"what_people_can_do": "Do not share any code with callers claiming to be us.",
			},
		)
		self.assertEqual(breach.send_notices(doc.name), 2)
		recipients = sorted(c.kwargs["recipients"][0] for c in self.sent.call_args_list)
		self.assertEqual(recipients, ["_test.affected1@example.com", "_test.affected2@example.com"])
		self.assertIn("What you can do", self.sent.call_args.kwargs["message"])
		doc.reload()
		self.assertTrue(doc.people_informed_on)
		self.assertEqual(doc.notices_sent, 2)

	def test_only_the_dpo_tells_people(self):
		doc = make_breach()
		with as_user("Guest"), self.assertRaises(frappe.PermissionError):
			breach.prepare_notices(doc.name)

	def test_record_types_need_an_email(self):
		doc = make_breach(affected_records=[{"reference_doctype": "Item", "scope": "All records"}])
		with self.assertRaises(frappe.ValidationError):
			breach.prepare_notices(doc.name)


class TestBoard(BreachTestCase):
	def test_drafts(self):
		doc = make_breach(breach_location="Bengaluru office", cause="The laptop was left in a parked car.")
		intimation = breach.write_intimation(doc.name)
		self.assertIn("Bengaluru office", intimation)
		self.assertIn("Rule 7(2)(a)", intimation)
		report = breach.write_report(doc.name)
		self.assertIn("left in a parked car", report)
		self.assertIn("have not yet been told", report)

	def test_quarterly_drill(self):
		frappe.db.delete("Breach Drill", {"quarter": "_TEST-Q9"})
		self.assertTrue(breach.plan_drill("_TEST-Q9"))
		self.assertIsNone(breach.plan_drill("_TEST-Q9"))
