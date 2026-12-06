# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.utils import today

from kxcompliance.dpdpa import readiness
from kxcompliance.dpdpa.guide import get_guide
from kxcompliance.testing import IntegrationTestCase

SETTINGS = "DPDP Settings"


class TestReadiness(IntegrationTestCase):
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

	def status(self, requirement):
		return next(r["status"] for r in readiness.items() if r["requirement"].startswith(requirement))

	def test_every_item_is_judged(self):
		rows = readiness.items()
		self.assertGreaterEqual(len(rows), 20)
		self.assertTrue(all(r["status"] in (readiness.READY, readiness.GAP, readiness.NOT_APPLICABLE) for r in rows))
		self.assertTrue(all(r["where"] and r["basis"] for r in rows))
		self.assertEqual(readiness.gaps(), sum(r["status"] == readiness.GAP for r in rows))

	def test_placeholder_emails_are_a_gap(self):
		self.set(contact_email="privacy@example.com", grievance_officer_email="admin@example.com")
		self.assertEqual(self.status("The published contact"), readiness.GAP)
		self.set(contact_email="privacy@company.in", grievance_officer_email="grievance@company.in")
		self.assertEqual(self.status("The published contact"), readiness.READY)

	def test_switched_off_parts_do_not_apply(self):
		self.set(consent_manager_enabled=0, is_sdf=0)
		self.assertEqual(self.status("An active Consent Manager"), readiness.NOT_APPLICABLE)
		self.assertEqual(self.status("Impact assessment, independent audit"), readiness.NOT_APPLICABLE)
		self.set(consent_manager_enabled=1)
		if not frappe.db.count("Consent Manager", {"status": "Active"}):
			self.assertEqual(self.status("An active Consent Manager"), readiness.GAP)

	def test_going_live_dates(self):
		self.set(training_completed_on=None, mock_audit_on=None, go_live_on=None)
		self.assertEqual(self.status("Officers, stewards and HR are trained"), readiness.GAP)
		self.set(training_completed_on=today(), mock_audit_on=today(), go_live_on=today())
		self.assertEqual(self.status("Officers, stewards and HR are trained"), readiness.READY)
		self.assertEqual(self.status("A mock audit has been held"), readiness.READY)
		self.assertEqual(self.status("The DPDP processes are live"), readiness.READY)
		self.set(go_live_on="2027-06-01")
		self.assertEqual(self.status("The DPDP processes are live"), readiness.GAP)

	def test_guide_pages(self):
		self.assertIn("Go-Live Readiness", get_guide("readiness"))
		self.assertIn("Data Protection Officer", get_guide("training"))
		self.assertIn("The inspector asks", get_guide("audit"))
		self.assertIn("Going back", get_guide("golive"))
		self.assertIn("Go-live gaps", get_guide("status"))
