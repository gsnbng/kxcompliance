# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.utils import add_days, getdate, now_datetime

from kxcompliance.dpdpa import catalogue, principal, privacy_page, requests
from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER
from kxcompliance.testing import IntegrationTestCase, as_user

EMAIL = "_test.person@example.com"
REQUEST = "Privacy Request"


def make_lead(**values):
	return frappe.get_doc(
		{
			"doctype": "Lead",
			"first_name": "Test",
			"last_name": "Person",
			"email_id": EMAIL,
			"mobile_no": "+91 98450 12345",
			**values,
		}
	).insert(ignore_permissions=True)


def make_request(request_type, details, **values):
	return frappe.get_doc(
		{
			"doctype": REQUEST,
			"source": "Recorded by staff",
			"requester_email": EMAIL,
			"requester_name": "Test Person",
			"request_type": request_type,
			"details": details,
			**values,
		}
	).insert()


def confirm(doctype, fieldname, category=catalogue.CONTACT):
	values = {
		"status": "Confirmed",
		"category": category,
		"sensitive": frappe.db.get_value("Personal Data Category", category, "sensitive"),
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


SETTINGS = "DPDP Settings"


def keep_settings(case):
	"""Put DPDP Settings back after each test, and drop the cached copy: the cache is not rolled back."""
	saved = frappe.db.get_singles_dict(SETTINGS, cast=False)

	def restore():
		frappe.db.set_single_value(SETTINGS, {k: v for k, v in saved.items() if k not in ("name", "doctype")})
		frappe.clear_document_cache(SETTINGS, SETTINGS)

	case.addCleanup(restore)


class RequestTestCase(IntegrationTestCase):
	def setUp(self):
		keep_settings(self)
		# Frappe 15 rolls back after the whole class, not after each test; and the page's rate
		# limits count for an hour across runs.
		frappe.cache.delete_keys("rl:")
		# The code email is sent at once, which commits: never send it from a test.
		sending = patch.object(privacy_page.frappe, "sendmail")
		self.sent = sending.start()
		self.addCleanup(sending.stop)
		frappe.db.set_single_value(
			"DPDP Settings",
			{"privacy_page_enabled": 1, "response_days": 30, "first_reminder_days": 10, "escalate_after_days": 20},
		)
		frappe.clear_document_cache("DPDP Settings", "DPDP Settings")
		frappe.db.delete(REQUEST, {"requester_email": EMAIL})
		frappe.db.delete("Data Principal", {"email": EMAIL})
		for name in frappe.get_all("Lead", {"email_id": EMAIL}, pluck="name"):
			frappe.delete_doc("Lead", name, force=True, ignore_permissions=True)

	def verified_token(self):
		with patch.object(privacy_page, "_new_code", return_value="123456"), as_user("Guest"):
			privacy_page.request_code(EMAIL)
			return privacy_page.verify_code(EMAIL, "123456")


class TestPrivacyPage(RequestTestCase):
	def test_code_then_request(self):
		make_lead()
		with patch.object(privacy_page, "_new_code", return_value="123456"), as_user("Guest"):
			self.assertIn("code", privacy_page.request_code(EMAIL.upper()))
			with self.assertRaises(frappe.ValidationError):
				privacy_page.verify_code(EMAIL, "000000")
			token = privacy_page.verify_code(EMAIL, "123456")
			with self.assertRaises(frappe.ValidationError):  # a code works once
				privacy_page.verify_code(EMAIL, "123456")
			made = privacy_page.submit_request(token, "See my data", "What do you hold?", "Test Person")
			self.assertEqual([r.name for r in privacy_page.my_requests(token)], [made["name"]])

		request = frappe.get_doc(REQUEST, made["name"])
		self.assertEqual(
			(request.source, request.requester_email, request.requested_by), ("Privacy page", EMAIL, None)
		)
		self.assertTrue(request.verified_on)
		self.assertEqual(getdate(request.due_by), add_days(getdate(request.received_on), 30))
		person = frappe.get_doc("Data Principal", request.data_principal)
		self.assertEqual(person.email, EMAIL)
		self.assertIn("Lead", [row.reference_doctype for row in person.records])

	def test_five_wrong_codes_end_it(self):
		with patch.object(privacy_page, "_new_code", return_value="123456"), as_user("Guest"):
			privacy_page.request_code(EMAIL)
			for _ in range(privacy_page.MAX_TRIES):
				with self.assertRaises(frappe.ValidationError):
					privacy_page.verify_code(EMAIL, "999999")
			with self.assertRaises(frappe.ValidationError):
				privacy_page.verify_code(EMAIL, "123456")

	def test_needs_a_session(self):
		with as_user("Guest"), self.assertRaises(frappe.PermissionError):
			privacy_page.submit_request("not-a-token", "Grievance", "x", "Someone")

	def test_closed_page(self):
		frappe.db.set_single_value("DPDP Settings", "privacy_page_enabled", 0)
		with as_user("Guest"), self.assertRaises(frappe.PermissionError):
			privacy_page.request_code(EMAIL)

	def test_nomination_is_recorded_when_done(self):
		token = self.verified_token()
		with as_user("Guest"):
			made = privacy_page.submit_request(
				token, "Nominate someone", "My sister", "Test Person", "Mira", "mira@example.com", "Sister"
			)
		request = frappe.get_doc(REQUEST, made["name"])
		request.update({"status": "Done", "response": "Recorded."})
		request.save()
		person = frappe.get_doc("Data Principal", request.data_principal)
		self.assertEqual(
			(person.nominee_name, person.nominee_email, person.nominee_verified), ("Mira", "mira@example.com", 1)
		)
		# The answer goes to the verified email, since there is no login.
		closing = [c.kwargs for c in self.sent.call_args_list if c.kwargs.get("reference_name") == request.name]
		self.assertEqual(closing[-1]["recipients"], [EMAIL])


class TestAnswering(RequestTestCase):
	def test_records_found_by_email_and_mobile(self):
		lead = make_lead()
		self.assertIn(("Lead", lead.name), [(d, n) for d, n, _how in principal.find_records(EMAIL)])
		self.assertIn(("Lead", lead.name), [(d, n) for d, n, _how in principal.find_records(None, "098450-12345")])
		self.assertEqual(principal.find_records("", ""), [])

	def test_access_summary_from_the_map(self):
		lead = make_lead()
		confirm("Lead", "email_id")
		confirm("Lead", "mobile_no", catalogue.GOVERNMENT_ID)  # a sensitive category, to see it masked
		request = make_request("See my data", "Send me my data")
		summary = requests.write_access_summary(request.name)
		self.assertIn(lead.name, summary)
		self.assertIn(EMAIL, summary)
		self.assertNotIn("98450 12345", summary)
		self.assertIn("2345", summary)
		self.assertIn(catalogue.MARKETING, summary)

	def test_corrections_need_a_steward(self):
		lead = make_lead()
		request = make_request(
			"Correct my data",
			"My surname is spelt wrong",
			corrections=[
				{"reference_doctype": "Lead", "reference_name": lead.name, "fieldname": "last_name", "new_value": "Persson"}
			],
		)
		self.assertEqual(request.corrections[0].current_value, "Person")
		with as_user("Guest"), self.assertRaises(frappe.PermissionError):
			requests.apply_corrections(request.name)
		self.assertEqual(requests.apply_corrections(request.name), {"applied": 1, "failed": 0})
		self.assertEqual(frappe.db.get_value("Lead", lead.name, "last_name"), "Persson")
		request.reload()
		self.assertTrue(request.corrections[0].applied_on)

	def test_reminded_then_escalated(self):
		dpo = "_test_dpo@example.com"
		if not frappe.db.exists("User", dpo):
			frappe.get_doc({"doctype": "User", "email": dpo, "first_name": "Test DPO", "send_welcome_email": 0}).insert()
		frappe.get_doc("User", dpo).add_roles(DATA_PROTECTION_OFFICER)
		request = make_request("Grievance", "No answer")
		frappe.db.set_value(REQUEST, request.name, "received_on", add_days(now_datetime(), -12))
		requests.run_daily()
		self.assertTrue(frappe.db.get_value(REQUEST, request.name, "reminded_on"))
		self.assertFalse(frappe.db.get_value(REQUEST, request.name, "escalated_on"))
		frappe.db.set_value(REQUEST, request.name, "received_on", add_days(now_datetime(), -21))
		requests.run_daily()
		self.assertTrue(frappe.db.get_value(REQUEST, request.name, "escalated_on"))

	def test_someone_must_be_asking(self):
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({"doctype": REQUEST, "request_type": "Grievance", "details": "x"}).insert()
