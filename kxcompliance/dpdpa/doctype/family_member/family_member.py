# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

from kxcompliance.dpdpa import family


class FamilyMember(Document):
	"""An employee's child, spouse or parent, whose data needs their own consent, or a parent's
	verifiable consent while they are under 18 (dpdpa/family.py)."""

	def validate(self):
		if getdate(self.date_of_birth) > getdate(today()):
			frappe.throw(_("The date of birth cannot be in the future."))
		family.describe(self)
