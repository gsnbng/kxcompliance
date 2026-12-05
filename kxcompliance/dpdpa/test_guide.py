# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe

from kxcompliance.dpdpa.guide import get_guide
from kxcompliance.testing import IntegrationTestCase, as_user


class TestDPDPGuide(IntegrationTestCase):
	def test_both_guides_render(self):
		summary = get_guide("summary")
		self.assertIn("Summary Note", summary)
		self.assertIn("<table", summary)
		self.assertIn("User Manual", get_guide("manual"))

	def test_only_known_guides(self):
		with self.assertRaises(frappe.ValidationError):
			get_guide("../hooks.py")

	def test_only_dpdp_readers(self):
		with as_user("Guest"), self.assertRaises(frappe.PermissionError):
			get_guide("manual")
