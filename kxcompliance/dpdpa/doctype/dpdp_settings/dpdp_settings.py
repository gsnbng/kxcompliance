# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from kxcompliance.dpdpa import contact, rules

# (field, lowest allowed, highest allowed, where the limit comes from)
LIMITS = (
	("response_days", 1, rules.MAX_RESPONSE_DAYS, "Rule 14 of the DPDP Rules"),
	("board_report_hours", 1, rules.MAX_BOARD_REPORT_HOURS, "Rule 7 of the DPDP Rules"),
	("cert_in_hours", 1, rules.MAX_CERT_IN_HOURS, "the CERT-In directions of 28 April 2022"),
	("erasure_notice_hours", rules.MIN_ERASURE_NOTICE_HOURS, None, "Rule 8 of the DPDP Rules"),
	("log_retention_days", rules.MIN_LOG_RETENTION_DAYS, None, "Rules 6 and 8 of the DPDP Rules"),
	("code_valid_minutes", 1, 60, None),
)


class DPDPSettings(Document):
	def validate(self):
		self.check_limits()
		self.check_reminders()
		if self.company and not self.fiduciary_name:
			self.fiduciary_name = self.company

	def on_update(self):
		contact.to_compliance_settings(self)

	def check_limits(self):
		for field, lowest, highest, source in LIMITS:
			value = cint(self.get(field))
			label = _(self.meta.get_label(field))
			if value < lowest:
				if source:
					frappe.throw(
						_("{0} must be at least {1}, as {2} requires.").format(label, lowest, _(source)),
						title=_("Below the legal limit"),
					)
				frappe.throw(_("{0} must be at least {1}.").format(label, lowest))
			if highest is not None and value > highest:
				if source:
					frappe.throw(
						_("{0} can be at most {1}, as {2} requires.").format(label, highest, _(source)),
						title=_("Beyond the legal limit"),
					)
				frappe.throw(_("{0} can be at most {1}.").format(label, highest))

	def check_reminders(self):
		"""Both come before the request is due, and the reminder before the escalation."""
		due = cint(self.response_days)
		remind = cint(self.first_reminder_days)
		escalate = cint(self.escalate_after_days)
		for field, days in (("first_reminder_days", remind), ("escalate_after_days", escalate)):
			if days and days >= due:
				frappe.throw(
					_("{0} ({1}) must be fewer than the {2} days a request has to be answered in.").format(
						_(self.meta.get_label(field)), days, due
					)
				)
		if remind and escalate and remind >= escalate:
			frappe.throw(
				_("The reminder ({0} days) must come before the escalation ({1} days).").format(
					remind, escalate
				)
			)
