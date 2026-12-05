# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

REVIEWED = ("Confirmed", "Not Personal Data")
# What a confirmed field must say: (field, label)
CONFIRM_NEEDS = (
	("category", "Category"),
	("data_principal_type", "Whose Data"),
	("processing_purpose", "Purpose"),
)


class PersonalDataField(Document):
	"""One field of one DocType in the personal-data map, named DocType.fieldname."""

	def autoname(self):
		self.name = f"{self.reference_doctype}.{self.fieldname}"

	def validate(self):
		self.describe_field()
		self.check_review()

	def describe_field(self):
		meta = frappe.get_meta(self.reference_doctype)
		df = meta.get_field(self.fieldname)
		if not df:
			if self.is_new():
				frappe.throw(_("{0} has no field called {1}.").format(self.reference_doctype, self.fieldname))
			return  # removed since it was mapped: the scan has flagged it
		self.field_label = df.label or self.fieldname
		self.fieldtype = df.fieldtype
		self.module = meta.module
		self.in_child_table = meta.istable
		self.field_missing = 0

	def check_review(self):
		if self.status == "Confirmed":
			missing = [_(label) for field, label in CONFIRM_NEEDS if not self.get(field)]
			if missing:
				frappe.throw(
					_("Choose {0} before confirming {1}.").format(", ".join(missing), self.name),
					title=_("Not Yet Complete"),
				)
		if self.has_value_changed("status"):
			reviewed = self.status in REVIEWED
			self.confirmed_by = frappe.session.user if reviewed else None
			self.confirmed_on = now_datetime() if reviewed else None
