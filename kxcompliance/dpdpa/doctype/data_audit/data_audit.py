# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

from kxcompliance.dpdpa import sdf

DONE = ("Completed", "Reported to Board")


class DataAudit(Document):
	"""A Significant Data Fiduciary's yearly audit by an independent data auditor (section 10(2)(b),
	Rule 13; dpdpa/sdf.py)."""

	def validate(self):
		if getdate(self.period_to) < getdate(self.period_from):
			frappe.throw(_("Covers To cannot be before Covers From."))
		self.due_by = sdf.next_due(self.period_to)
		for row in self.findings:
			if row.finding_status == "Closed" and not row.closed_on:
				row.closed_on = today()
		self.open_findings = sum(1 for row in self.findings if row.finding_status == "Open")
		if self.board_reported_on and self.status == "Completed":
			self.status = "Reported to Board"
		if self.status in DONE:
			missing = [
				label
				for ok, label in (
					(self.independence_declared, _("the auditor's declaration of independence")),
					(self.report or self.findings, _("the audit report or its findings")),
					(self.completed_on, _("when it was completed")),
				)
				if not ok
			]
			if missing:
				frappe.throw(_("Before completing the audit, record {0}.").format(", ".join(missing)))
		if self.status == "Reported to Board" and not self.board_reported_on:
			frappe.throw(_("Enter when the observations were sent to the Board."))
