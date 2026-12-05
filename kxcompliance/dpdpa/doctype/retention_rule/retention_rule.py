# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from kxcompliance.dpdpa import erasure

DATE_TYPES = ("Date", "Datetime")


class RetentionRule(Document):
	"""Which records of a type the retention run looks at, and from which date their retention
	period counts. What is erased, and after how long, comes from the data map and the purposes."""

	def validate(self):
		meta = frappe.get_meta(self.reference_doctype)
		if meta.issingle or meta.istable:
			frappe.throw(_("{0} is not a record type the retention run can look at.").format(self.reference_doctype))
		if self.starts_from not in erasure.STANDARD_DATES:
			df = meta.get_field(self.starts_from)
			if not df or df.fieldtype not in DATE_TYPES:
				frappe.throw(_("{0} has no date field called {1}.").format(self.reference_doctype, self.starts_from))
		named = (
			(_("Only When Field"), self.only_when_field),
			(_("Email Field"), self.email_field),
			(_("Name Field"), self.name_field),
		)
		for label, field in named:
			if field and not meta.get_field(field):
				frappe.throw(_("{0}: {1} has no field called {2}.").format(label, self.reference_doctype, field))
		if self.only_when_field and not self.only_when_value:
			frappe.throw(_("Give the value that {0} must have.").format(self.only_when_field))
		if self.enabled and not erasure.erasable_fields(self.reference_doctype):
			frappe.msgprint(
				_(
					"Nothing in {0} will be erased yet: no confirmed field of it has an approved purpose with a "
					"retention period and an erasure action of Blank or Anonymise."
				).format(self.reference_doctype),
				indicator="orange",
				alert=True,
			)
