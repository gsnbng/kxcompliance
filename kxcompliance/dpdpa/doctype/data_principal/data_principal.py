# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from kxcompliance.dpdpa import principal


class DataPrincipal(Document):
	"""One person, with every record about them in the ERP and their nominee."""

	def validate(self):
		self.email = (self.email or "").strip().lower() or None
		if not (self.email or self.mobile):
			frappe.throw(_("Enter an email or a mobile number, so their records can be found."))
		if self.has_value_changed("nominee_verified"):
			self.nominee_verified_by = frappe.session.user if self.nominee_verified else None
		if self.has_value_changed("nominee_name") and self.nominee_name:
			self.nominated_on = now_datetime()

	@frappe.whitelist()
	def find_records(self) -> int:
		self.check_permission("write")
		added = principal.add_records(self)
		self.save()
		return added
