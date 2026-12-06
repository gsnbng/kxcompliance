# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

MIN_SECRET = 32


class ConsentManager(Document):
	"""A Consent Manager registered with the Board that the company works with (dpdpa/consent_manager.py)."""

	def validate(self):
		if self.api_url and not self.api_url.startswith("https://"):
			frappe.throw(_("The Consent Manager's address must start with https://."))
		secret = self.api_secret or ""
		# An unchanged password arrives masked; only a new one can be checked.
		if secret and set(secret) != {"*"} and len(secret) < MIN_SECRET:
			frappe.throw(_("The shared secret must be at least {0} characters.").format(MIN_SECRET))
