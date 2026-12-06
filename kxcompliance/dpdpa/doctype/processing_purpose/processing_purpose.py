# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, now_datetime

from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

APPROVERS = ("System Manager", DATA_PROTECTION_OFFICER)
PARENTAL_CONSENT = "Consent of parent or guardian (s.9)"


class ProcessingPurpose(Document):
	def validate(self):
		self.check_retention()
		self.check_approval()
		self.warn_about_children()

	def check_retention(self):
		if cint(self.retention_period) < 0:
			frappe.throw(_("Keep For cannot be negative."))
		if self.retention_period and not self.retention_unit:
			self.retention_unit = "Years"

	def check_approval(self):
		if not self.has_value_changed("status"):
			return
		if self.status == "Approved":
			# Checked here, not with frappe.only_for, which lets everyone through in tests.
			if set(APPROVERS).isdisjoint(frappe.get_roles()):
				raise frappe.PermissionError(_("Only the Data Protection Officer can approve a processing purpose."))
			self.approved_by = frappe.session.user
			self.approved_on = now_datetime()
		elif self.status == "Draft":
			self.approved_by = self.approved_on = None

	def warn_about_children(self):
		types = [row.data_principal_type for row in self.data_principals]
		children = [t for t in types if frappe.db.get_value("Data Principal Type", t, "may_include_children")]
		if children and self.is_tracking:
			frappe.throw(
				_(
					"{0} may include children, and tracking, behavioural monitoring and targeted advertising "
					"directed at children are not allowed (section 9(3))."
				).format(", ".join(children))
			)
		if self.lawful_ground == PARENTAL_CONSENT:
			return
		if children:
			frappe.msgprint(
				_(
					"{0} may include children. Processing a child's data needs a parent's verifiable consent "
					"(section 9), unless the DPDP Rules exempt this purpose."
				).format(", ".join(children)),
				indicator="orange",
				alert=True,
			)


def retention_text(period, unit, counted_from) -> str:
	"""How long data is kept, in words, for reports and notices."""
	if not cint(period):
		return _("Not decided")
	unit = (unit or "Years").lower()
	if cint(period) == 1:
		unit = unit.rstrip("s")
	return _("{0} {1}, counted from {2}").format(period, _(unit), _((counted_from or "").lower()))
