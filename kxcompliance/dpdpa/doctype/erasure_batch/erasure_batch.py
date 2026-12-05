# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from kxcompliance.dpdpa import erasure


class ErasureBatch(Document):
	"""Records whose personal data is to be erased, made by the retention run or a request to erase.
	Only the Data Protection Officer acts on it (dpdpa/erasure.py)."""

	@frappe.whitelist()
	def send_notices(self) -> int:
		self.check_permission("write")
		return erasure.send_notices(self.name)

	@frappe.whitelist()
	def erase(self) -> dict:
		self.check_permission("write")
		return erasure.erase(self.name)

	@frappe.whitelist()
	def cancel_batch(self):
		self.check_permission("write")
		erasure.cancel(self.name)
