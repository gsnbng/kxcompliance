# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.utils import add_days, add_to_date, now_datetime, today

from kxcompliance.dpdpa import catalogue, governance, registers
from kxcompliance.dpdpa.guide import get_guide
from kxcompliance.testing import IntegrationTestCase

REGISTERS = (
	registers.consent_register,
	registers.rights_request_register,
	registers.breach_register,
	registers.processor_register,
	registers.erasure_register,
)


class TestRegisters(IntegrationTestCase):
	def setUp(self):
		sending = patch("frappe.sendmail")
		self.sent = sending.start()
		self.addCleanup(sending.stop)

	def test_each_register_runs(self):
		for register in REGISTERS:
			with self.subTest(register=register.__name__):
				columns, rows, _message, _chart, summary = register({})
				self.assertTrue(columns)
				self.assertIsInstance(rows, list)
				self.assertIsInstance(summary, list)

	def test_a_wrong_range_is_a_message(self):
		for register in REGISTERS:
			with self.subTest(register=register.__name__):
				result = register({"from_date": today(), "to_date": add_days(today(), -1)})
				self.assertEqual(result[1], [])
				self.assertIn("From must be on or before To", result[2])

	def test_requests_answered_on_time(self):
		request = frappe.get_doc(
			{
				"doctype": "Privacy Request",
				"source": "Recorded by staff",
				"requester_email": "_test.register@example.com",
				"requester_name": "Register Test",
				"request_type": "Grievance",
				"details": "A grievance",
			}
		).insert()
		request.update({"status": "Done", "response": "Answered."})
		request.save()
		_columns, rows, _m, _c, summary = registers.rights_request_register({"from_date": today()})
		row = next(r for r in rows if r.name == request.name)
		self.assertEqual((row.on_time, row.days_taken), (1, 0))
		self.assertIn("Answered on Time", [tile["label"] for tile in summary])

	def test_breaches_within_their_clocks(self):
		breach = frappe.get_doc(
			{
				"doctype": "Personal Data Breach",
				"title": "_Test register breach",
				"discovered_on": add_to_date(now_datetime(), hours=-10),
				"description": "Test",
				"cert_in_reported_on": add_to_date(now_datetime(), hours=-8),  # 2 hours after discovery
			}
		).insert()
		_columns, rows, _m, _c, _s = registers.breach_register({})
		row = next(r for r in rows if r.name == breach.name)
		self.assertEqual((row.cert_in_on_time, row.board_on_time), (1, 0))

	def test_processors_with_their_purposes(self):
		frappe.delete_doc_if_exists("Data Processor", "_Test Register Vendor", force=True)
		frappe.get_doc(
			{
				"doctype": "Data Processor",
				"processor_name": "_Test Register Vendor",
				"services": "Payroll",
				"purposes": [{"processing_purpose": catalogue.PAYROLL}],
				"categories": [{"category": catalogue.FINANCIAL}],
			}
		).insert()
		_columns, rows, _m, _c, _s = registers.processor_register({})
		row = next(r for r in rows if r.name == "_Test Register Vendor")
		self.assertEqual((row.purposes, row.categories), (catalogue.PAYROLL, catalogue.FINANCIAL))
		self.assertEqual(row.gaps, "No signed contract")


class TestSummary(IntegrationTestCase):
	def setUp(self):
		sending = patch("frappe.sendmail")
		self.sent = sending.start()
		self.addCleanup(sending.stop)

	def test_this_month_page(self):
		html = get_guide("status")
		self.assertIn("Needs attention now", html)
		self.assertIn("Last month", html)
		self.assertIn("Purposes not yet approved", html)  # the starting purposes are drafts

	def test_monthly_email(self):
		if not governance.recipients():
			self.skipTest("No one to send it to on this site")
		governance.run_monthly()
		self.assertEqual(self.sent.call_count, 1)
		self.assertIn("DPDP monthly summary", self.sent.call_args.kwargs["subject"])


class TestCalendarAndDashboard(IntegrationTestCase):
	def test_dpdp_obligations_are_in_the_library_switched_off(self):
		names = (
			"DPDP Quarterly Access Review",
			"DPDP Quarterly Breach Drill",
			"DPDP Annual Privacy Notice Review",
			"DPDP Annual Impact Assessment and Audit (Significant Data Fiduciary)",
		)
		for name in names:
			with self.subTest(template=name):
				values = frappe.db.get_value(
					"Compliance Obligation Template", name, ["law", "add_by_default", "is_standard"], as_dict=True
				)
				self.assertEqual((values.law, values.add_by_default, values.is_standard), ("DPDP Act", 0, 1))

	def test_number_cards_are_installed(self):
		for card in ("Open Privacy Requests", "Children Without Consent", "Erasures Waiting"):
			with self.subTest(card=card):
				self.assertTrue(frappe.db.exists("Number Card", card))
		workspace = frappe.get_doc("Workspace", "DPDP")
		self.assertEqual(len(workspace.number_cards), 7)
