# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.query_builder.functions import Max
from frappe.utils import now_datetime

from kxcompliance.dpdpa import notice
from kxcompliance.dpdpa.doctype.processing_purpose.processing_purpose import retention_text
from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

PUBLISHERS = ("System Manager", DATA_PROTECTION_OFFICER)


class PrivacyNotice(Document):
	"""One version of the notice for one kind of person in one language, named
	"Customer - en - v2". Published versions cannot change; a change is a new version."""

	def autoname(self):
		Notice = frappe.qb.DocType("Privacy Notice")
		latest = (
			frappe.qb.from_(Notice)
			.select(Max(Notice.version))
			.where((Notice.data_principal_type == self.data_principal_type) & (Notice.language == self.language))
			.run()[0][0]
		)
		self.version = (latest or 0) + 1
		self.name = f"{self.data_principal_type} - {self.language} - v{self.version}"

	def validate(self):
		before = self.get_doc_before_save()
		if before and before.status != "Draft":
			self.keep_published_words(before)
			return
		if not self.flags.publishing:
			self.status = "Draft"
		self.describe_purposes()

	def keep_published_words(self, before):
		changed = (
			self.notice_text != before.notice_text
			or self.purpose_names() != before.purpose_names()
			or self.data_principal_type != before.data_principal_type
			or self.language != before.language
			or self.status != before.status
		)
		if changed:
			frappe.throw(
				_("{0} has been published and cannot change. Click New Version to change the notice.").format(self.name),
				title=_("Published Notice"),
			)

	def purpose_names(self) -> list[str]:
		return [row.processing_purpose for row in self.purposes]

	def describe_purposes(self):
		seen = set()
		for row in self.purposes:
			if row.processing_purpose in seen:
				frappe.throw(_("{0} is listed twice.").format(row.processing_purpose))
			seen.add(row.processing_purpose)
			covers = frappe.db.exists(
				"Processing Purpose Principal",
				{
					"parent": row.processing_purpose,
					"parenttype": "Processing Purpose",
					"data_principal_type": self.data_principal_type,
				},
			)
			if not covers:
				frappe.throw(
					_("The purpose {0} does not cover {1}. Add them under Whose Data in the purpose first.").format(
						row.processing_purpose, self.data_principal_type
					)
				)
			purpose = frappe.get_doc("Processing Purpose", row.processing_purpose)
			row.consent_needed = int(notice.needs_consent(purpose.lawful_ground))
			row.data_items = notice.data_items(purpose.name, self.data_principal_type)
			row.retention = retention_text(purpose.retention_period, purpose.retention_unit, purpose.retention_from)

	@frappe.whitelist()
	def write_notice(self):
		self.check_permission("write")
		if self.status != "Draft":
			frappe.throw(_("Only a draft notice can be rewritten."))
		self.describe_purposes()
		self.notice_text = notice.write_text(self)
		self.save()

	@frappe.whitelist()
	def publish(self):
		self.check_permission("write")
		# Checked here, not with frappe.only_for, which lets everyone through in tests.
		if set(PUBLISHERS).isdisjoint(frappe.get_roles()):
			raise frappe.PermissionError(_("Only the Data Protection Officer can publish a privacy notice."))
		if self.status != "Draft":
			frappe.throw(_("{0} is already {1}.").format(self.name, _(self.status).lower()))
		self.describe_purposes()
		problems = notice.publish_problems(self)
		if problems:
			frappe.throw("<br>".join(problems), title=_("Not Ready to Publish"))

		self.update(
			{
				"status": "Published",
				"content_hash": notice.fingerprint(self.notice_text),
				"published_on": now_datetime(),
				"published_by": frappe.session.user,
			}
		)
		self.flags.publishing = True
		self.save()

		Notice = frappe.qb.DocType("Privacy Notice")
		(
			frappe.qb.update(Notice)
			.set(Notice.status, "Superseded")
			.where(
				(Notice.data_principal_type == self.data_principal_type)
				& (Notice.language == self.language)
				& (Notice.status == "Published")
				& (Notice.name != self.name)
			)
			.run()
		)

	@frappe.whitelist()
	def new_version(self) -> str:
		self.check_permission("write")
		if self.status == "Draft":
			frappe.throw(_("{0} is still a draft: edit it instead.").format(self.name))
		draft = frappe.copy_doc(self)
		draft.update(
			{
				"status": "Draft",
				"content_hash": None,
				"published_on": None,
				"published_by": None,
				"previous_version": self.name,
			}
		)
		draft.insert()
		return draft.name
