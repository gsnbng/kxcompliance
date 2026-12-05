# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

# The clauses a processor's contract needs: (field, what is missing without it)
CLAUSES = (
	("clause_security", "No clause on security safeguards"),
	("clause_breach", "No clause on telling us of a breach"),
	("clause_erasure", "No clause on erasing the data when the work ends"),
	("clause_subprocessors", "No clause on sub-processors"),
)


class DataProcessor(Document):
	"""A company that processes personal data on the company's behalf (section 8(2))."""

	def validate(self):
		self.cross_border = int(bool(self.data_location) and self.data_location != "India")
		self.check_dates()
		self.gaps = "\n".join(self.find_gaps())

	def check_dates(self):
		if self.status == "Ended" and not self.ended_on:
			frappe.throw(_("Enter when the work with {0} ended.").format(self.processor_name))
		if self.contract_signed and not self.contract_date:
			frappe.throw(_("Enter when the contract with {0} was signed.").format(self.processor_name))
		if self.contract_date and self.contract_end_date and getdate(self.contract_end_date) < getdate(self.contract_date):
			frappe.throw(_("The contract cannot end before it was signed."))

	def find_gaps(self) -> list[str]:
		if self.status == "Ended":
			return []
		if not self.contract_signed:
			return [_("No signed contract")]
		gaps = [_(gap) for field, gap in CLAUSES if not self.get(field)]
		if not self.contract_file:
			gaps.append(_("Contract not attached"))
		if self.contract_end_date and getdate(self.contract_end_date) < getdate(today()):
			gaps.append(_("Contract expired on {0}").format(frappe.format(self.contract_end_date, "Date")))
		return gaps
