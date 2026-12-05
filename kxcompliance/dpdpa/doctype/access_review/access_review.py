# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER


class AccessReview(Document):
	"""One quarter's review of who can open sensitive personal data (dpdpa/access_review.py)."""

	def validate(self):
		before = self.get_doc_before_save()
		if before and before.status == "Completed" and not self.flags.completing:
			frappe.throw(_("{0} is completed.").format(self.name))

	@frappe.whitelist()
	def apply_decisions(self) -> dict:
		"""Take the listed roles from each user marked Remove; complete the review once every user
		has a decision."""
		self.check_permission("write")
		# Checked here, not with frappe.only_for, which lets everyone through in tests.
		if {"System Manager", DATA_PROTECTION_OFFICER}.isdisjoint(frappe.get_roles()):
			raise frappe.PermissionError(_("Only the Data Protection Officer applies an access review."))
		if self.status == "Completed":
			frappe.throw(_("{0} is completed.").format(self.name))
		removed = 0
		for row in self.entries:
			if row.decision != "Remove" or row.removed_on:
				continue
			if row.user == frappe.session.user:
				frappe.throw(_("You cannot remove your own access; ask another System Manager."))
			user = frappe.get_doc("User", row.user)
			user.remove_roles(*[r.strip() for r in (row.roles or "").split(",") if r.strip()])
			row.removed_on = now_datetime()
			removed += 1
		undecided = sum(1 for row in self.entries if not row.decision)
		if not undecided:
			self.status = "Completed"
			self.completed_on = now_datetime()
			self.completed_by = frappe.session.user
			self.flags.completing = True
		self.save()
		return {"removed": removed, "undecided": undecided}
