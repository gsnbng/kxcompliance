# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime, now_datetime

from kxcompliance.dpdpa import consent, family, notice

NEEDS_EVIDENCE = ("Signed paper form", "Email confirmation")


class ConsentRecord(Document):
	"""One person's consent to one purpose, after one published notice. Submitted, it cannot be
	edited; cancelled, it is withdrawn."""

	def validate(self):
		if self.amended_from:
			frappe.throw(
				_("A withdrawn consent stays withdrawn. If the person agrees again, record a new consent."),
				title=_("Cannot Amend"),
			)
		self.status = "Draft"
		self.check_notice()
		self.check_how_given()
		family.check_consent(self)
		if not self.ip_address and self.method == "Online form" and getattr(frappe.local, "request_ip", None):
			self.ip_address = frappe.local.request_ip

	def check_notice(self):
		shown = frappe.db.get_value(
			"Privacy Notice", self.privacy_notice, ("status", "data_principal_type"), as_dict=True
		)
		if shown.status != "Published":
			frappe.throw(
				_("{0} is {1}. Consent must follow the notice in force.").format(
					self.privacy_notice, _(shown.status).lower()
				)
			)
		if shown.data_principal_type != self.data_principal_type:
			frappe.throw(
				_("{0} is the notice for {1}, not {2}.").format(
					self.privacy_notice, shown.data_principal_type, self.data_principal_type
				)
			)
		listed = frappe.db.exists(
			"Privacy Notice Purpose",
			{
				"parent": self.privacy_notice,
				"parenttype": "Privacy Notice",
				"processing_purpose": self.processing_purpose,
			},
		)
		if not listed:
			frappe.throw(_("{0} does not tell people about {1}.").format(self.privacy_notice, self.processing_purpose))
		ground = frappe.db.get_value("Processing Purpose", self.processing_purpose, "lawful_ground")
		if not notice.needs_consent(ground):
			frappe.throw(
				_("{0} rests on {1}, not consent, so no consent is recorded for it.").format(
					self.processing_purpose, _(ground)
				)
			)

	def check_how_given(self):
		if get_datetime(self.given_on) > now_datetime():
			frappe.throw(_("Given On cannot be in the future."))
		if self.method in NEEDS_EVIDENCE and not self.evidence:
			frappe.throw(_("Attach the evidence of consent given by {0}.").format(_(self.method).lower()))
		if self.given_by == "Parent or guardian" and not self.guardian_name:
			frappe.throw(_("Enter the parent or guardian who gave consent."))

	def on_submit(self):
		self.db_set("status", "Given")
		if self.send_confirmation and self.email:
			consent.send_confirmation(self)
		family.on_consent_change(self)

	def on_cancel(self):
		consent.record_withdrawal(self)
		family.on_consent_change(self)

	@frappe.whitelist()
	def withdraw(self, method: str = "Written request", reason: str | None = None):
		"""Withdraw on the person's behalf, as they asked in writing or in the app."""
		self.check_permission("cancel")
		if self.docstatus != 1:
			frappe.throw(_("Only consent in force can be withdrawn."))
		self.flags.withdrawal = (method, reason)
		self.cancel()
