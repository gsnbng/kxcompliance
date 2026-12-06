# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import time
from unittest.mock import MagicMock, patch

import frappe
from frappe.utils import add_days, add_months, today

from kxcompliance.dpdpa import consent_manager as cm
from kxcompliance.dpdpa import sdf
from kxcompliance.dpdpa.test_consent import LEAD, PURPOSE, make_notice, make_purpose
from kxcompliance.testing import IntegrationTestCase

SETTINGS = "DPDP Settings"
MANAGER = "_Test Consent Manager"
SECRET = "s" * 40


class SettingsKept(IntegrationTestCase):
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

	def set(self, **values):
		frappe.db.set_single_value(SETTINGS, values)
		frappe.clear_document_cache(SETTINGS, SETTINGS)


class TestConsentManager(SettingsKept):
	def setUp(self):
		super().setUp()
		self.set(consent_manager_enabled=1, contact_email="privacy@example.com")
		frappe.db.delete("Consent Record", {"consent_manager": MANAGER})
		frappe.db.delete("Consent Manager Log", {"consent_manager": MANAGER})
		frappe.delete_doc_if_exists("Consent Manager", MANAGER, force=True)
		frappe.get_doc(
			{
				"doctype": "Consent Manager",
				"consent_manager_name": MANAGER,
				"registration_number": "CM-TEST-1",
				"api_url": "https://cm.example.com/api",
				"api_secret": SECRET,
			}
		).insert()
		for name in frappe.get_all("Privacy Notice", {"data_principal_type": LEAD}, pluck="name"):
			frappe.db.delete("Consent Record", {"privacy_notice": name})
			frappe.delete_doc("Privacy Notice", name, force=True, ignore_permissions=True)
		make_purpose()
		self.notice = make_notice()

	def signed(self, body=b"{}", timestamp=None, secret=SECRET):
		timestamp = timestamp or str(int(time.time()))
		return MANAGER, timestamp, cm.sign(secret, timestamp, body), body

	def give(self, artefact="ART-1"):
		return cm.record_consent(
			MANAGER,
			{"artefact_id": artefact, "principal_name": "Ravi", "principal_type": LEAD, "purpose": PURPOSE},
		)

	def test_signatures(self):
		self.assertEqual(cm.verify(*self.signed()), MANAGER)
		with self.assertRaises(frappe.PermissionError):
			cm.verify(*self.signed(secret="x" * 40))
		with self.assertRaises(frappe.PermissionError):
			cm.verify(*self.signed(timestamp=str(int(time.time()) - 3600)))
		with self.assertRaises(frappe.PermissionError):
			cm.verify(MANAGER, None, None, b"{}")
		frappe.db.set_value("Consent Manager", MANAGER, "status", "Suspended")
		with self.assertRaises(frappe.PermissionError):
			cm.verify(*self.signed())
		frappe.db.set_value("Consent Manager", MANAGER, "status", "Active")
		self.set(consent_manager_enabled=0)
		with self.assertRaises(frappe.PermissionError):
			cm.verify(*self.signed())

	def test_notices_for_the_consent_manager(self):
		shown = next(n for n in cm.notices_in_force() if n["notice"] == self.notice.name)
		self.assertEqual([p["purpose"] for p in shown["purposes"]], [PURPOSE])
		self.assertEqual(shown["fingerprint"], self.notice.content_hash)

	def test_consent_once_per_artefact(self):
		first = self.give()
		self.assertFalse(first["repeated"])
		record = frappe.get_doc("Consent Record", first["consent_record"])
		self.assertEqual(
			(record.docstatus, record.method, record.consent_manager, record.privacy_notice),
			(1, "Consent Manager", MANAGER, self.notice.name),
		)
		self.assertEqual(self.give(), {**first, "repeated": True})

	def test_withdrawn_through_the_consent_manager_is_not_echoed(self):
		self.give()
		with patch.object(cm.frappe, "enqueue") as enqueue:
			outcome = cm.withdraw(MANAGER, {"artefact_id": "ART-1", "reason": "Changed my mind"})
		self.assertEqual(outcome["status"], "Withdrawn")
		self.assertFalse(enqueue.called)

	def test_withdrawn_here_is_reported(self):
		name = self.give()["consent_record"]
		with patch.object(cm.frappe, "enqueue") as enqueue:
			frappe.get_doc("Consent Record", name).withdraw("Written request")
		self.assertEqual(enqueue.call_args.kwargs["consent"], name)

		with patch("requests.post", return_value=MagicMock(ok=True, status_code=200)) as post:
			cm.send_withdrawal(name)
		sent = post.call_args.kwargs
		headers = sent["headers"]
		self.assertEqual(
			headers["X-Data-Fiduciary-Signature"],
			cm.sign(SECRET, headers["X-Data-Fiduciary-Timestamp"], sent["data"]),
		)
		self.assertEqual(frappe.db.get_value("Consent Manager Log", {"consent_record": name}, "outcome"), "Done")

	def test_settings_of_a_consent_manager(self):
		doc = frappe.get_doc("Consent Manager", MANAGER)
		doc.api_url = "http://insecure.example.com"
		with self.assertRaises(frappe.ValidationError):
			doc.save()
		doc.reload()
		doc.api_secret = "short"
		with self.assertRaises(frappe.ValidationError):
			doc.save()


class TestSignificantDataFiduciary(SettingsKept):
	def setUp(self):
		super().setUp()
		frappe.db.delete("Data Protection Impact Assessment")
		frappe.db.delete("Data Audit")

	def test_risk_ratings(self):
		self.assertEqual(sdf.rating("Low", "Low"), "Low")
		self.assertEqual(sdf.rating("Low", "High"), "Medium")
		self.assertEqual(sdf.rating("Medium", "Medium"), "Medium")
		self.assertEqual(sdf.rating("Medium", "High"), "High")
		self.assertIsNone(sdf.rating(None, "High"))

	def test_nothing_for_other_companies(self):
		self.set(is_sdf=0)
		self.assertEqual((sdf.checks(), sdf.attention()), ([], []))
		sdf.run_monthly()
		self.assertFalse(frappe.db.count("Data Protection Impact Assessment"))

	def test_yearly_drafts(self):
		self.set(is_sdf=1)
		sdf.run_monthly()
		self.assertEqual(frappe.db.count("Data Protection Impact Assessment", {"status": "Draft"}), 1)
		self.assertEqual(frappe.db.count("Data Audit", {"status": "Planned"}), 1)
		sdf.run_monthly()  # not twice
		self.assertEqual(frappe.db.count("Data Protection Impact Assessment"), 1)
		self.assertEqual(frappe.db.count("Data Audit"), 1)
		self.assertIn("Impact assessment within twelve months", [r["check"] for r in sdf.checks()])
		self.assertTrue(all(r["status"] == "Fail" for r in sdf.checks()))

	def test_approving_an_assessment(self):
		self.set(is_sdf=1)
		doc = frappe.get_doc(
			{
				"doctype": "Data Protection Impact Assessment",
				"title": "_Test assessment",
				"period_from": add_months(today(), -12),
				"period_to": today(),
				"risks": [{"risk": "Payroll data leaks", "likelihood": "Medium", "impact": "High"}],
			}
		).insert()
		self.assertEqual(doc.risks[0].rating, "High")
		with self.assertRaises(frappe.ValidationError):
			sdf.approve(doc.name)

		doc.risks[0].update({"measures": "Encrypted", "residual_likelihood": "Low", "residual_impact": "High"})
		doc.update(
			{
				"algorithmic_due_diligence": "No automated decisions.",
				"significant_observations": "None.",
				"conclusion": "Acceptable.",
			}
		)
		doc.save()
		sdf.approve(doc.name)
		doc.reload()
		self.assertEqual((doc.status, doc.risks[0].residual_rating), ("Approved", "Medium"))

		doc.conclusion = "Changed"
		with self.assertRaises(frappe.ValidationError):
			doc.save()
		doc.reload()
		doc.board_reported_on = today()
		doc.save()
		self.assertEqual(doc.status, "Reported to Board")
		passing = [r["status"] for r in sdf.checks() if r["check"] == "Impact assessment within twelve months"]
		self.assertEqual(passing, ["Pass"])

	def test_completing_an_audit(self):
		doc = frappe.get_doc(
			{
				"doctype": "Data Audit",
				"title": "_Test audit",
				"period_from": add_months(today(), -12),
				"period_to": add_days(today(), -1),
				"auditor_name": "Independent Auditor",
				"findings": [{"finding": "Logs kept 90 days", "severity": "High"}],
			}
		).insert()
		self.assertEqual(doc.open_findings, 1)
		doc.update({"status": "Completed", "completed_on": today()})
		with self.assertRaises(frappe.ValidationError):  # no declaration of independence
			doc.save()
		doc.reload()
		doc.update({"status": "Completed", "completed_on": today(), "independence_declared": 1})
		doc.save()
		self.assertEqual(doc.status, "Completed")
