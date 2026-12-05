# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Sending a published notice to people whose data the company already holds, such as data
collected before the Act (section 5(2)). Each person gets one Notice Delivery, which records the
version sent and when: the evidence that they were told."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.query_builder.functions import Coalesce, Count, NullIf
from frappe.utils import escape_html, now_datetime

from kxcompliance.dpdpa import notice
from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

DELIVERY = "Notice Delivery"
SENDERS = ("System Manager", DATA_PROTECTION_OFFICER)

# Record type: (email fields, the first filled one wins; name field)
SOURCES = {
	"Employee": (("prefered_email", "personal_email", "company_email"), "employee_name"),
	"Contact": (("email_id",), "full_name"),
	"Lead": (("email_id",), "lead_name"),
	"Customer": (("email_id",), "customer_name"),
	"Supplier": (("email_id",), "supplier_name"),
	"Job Applicant": (("email_id",), "applicant_name"),
	"User": (("email",), "full_name"),
}
NOT_PEOPLE = {"User": ("Administrator", "Guest")}
DELIVERY_FIELDS = (
	"name",
	"creation",
	"modified",
	"owner",
	"modified_by",
	"notice_campaign",
	"privacy_notice",
	"notice_version",
	"status",
	"reference_doctype",
	"reference_name",
	"recipient_name",
	"email",
)


class NoticeCampaign(Document):
	def validate(self):
		status = frappe.db.get_value("Privacy Notice", self.privacy_notice, "status")
		if status != "Published":
			frappe.throw(_("{0} is not published. Only the notice in force can be sent.").format(self.privacy_notice))
		self.email_fields()  # refuses an unknown record type or field
		if not self.is_new() and self.status != "Draft" and self.has_value_changed("privacy_notice"):
			frappe.throw(_("The campaign has been prepared. Make a new campaign to send another notice."))

	def email_fields(self) -> tuple[tuple[str, ...], str]:
		meta = frappe.get_meta(self.source_doctype)
		if self.email_field:
			if not meta.get_field(self.email_field):
				frappe.throw(_("{0} has no field called {1}.").format(self.source_doctype, self.email_field))
			emails = (self.email_field,)
		elif self.source_doctype in SOURCES:
			emails = SOURCES[self.source_doctype][0]
		else:
			frappe.throw(_("Enter the Email Field of {0}.").format(self.source_doctype))
		name_field = SOURCES.get(self.source_doctype, ((), "name"))[1]
		return emails, name_field if meta.get_field(name_field) else "name"

	def check_sender(self):
		self.check_permission("write")
		# Checked here, not with frappe.only_for, which lets everyone through in tests.
		if set(SENDERS).isdisjoint(frappe.get_roles()):
			raise frappe.PermissionError(_("Only the Data Protection Officer can send a notice campaign."))

	@frappe.whitelist()
	def prepare(self) -> int:
		"""List the people to tell: one delivery per email address."""
		self.check_sender()
		if self.status not in ("Draft", "Ready"):
			frappe.throw(_("{0} is already {1}.").format(self.name, _(self.status).lower()))
		frappe.db.delete(DELIVERY, {"notice_campaign": self.name})

		emails, name_field = self.email_fields()
		source = frappe.qb.DocType(self.source_doctype)
		if len(emails) > 1:
			email = Coalesce(*(NullIf(source[f], "") for f in emails))
		else:
			email = source[emails[0]]
		query = frappe.qb.from_(source).select(source.name, source[name_field], email).orderby(source.creation)
		if self.created_before:
			query = query.where(source.creation < self.created_before)
		if self.source_doctype in NOT_PEOPLE:
			query = query.where(source.name.notin(NOT_PEOPLE[self.source_doctype]))

		version = frappe.db.get_value("Privacy Notice", self.privacy_notice, "version")
		now, user, seen, rows = now_datetime(), frappe.session.user, set(), []
		for name, person, address in query.run():
			address = (address or "").strip().lower()
			if address and address in seen:
				continue
			seen.add(address)
			rows.append(
				(
					frappe.generate_hash(length=12),
					now,
					now,
					user,
					user,
					self.name,
					self.privacy_notice,
					version,
					"Pending" if address else "No Email",
					self.source_doctype,
					name,
					person or name,
					address or None,
				)
			)
		frappe.db.bulk_insert(DELIVERY, DELIVERY_FIELDS, rows)
		self.status = "Ready"
		self.count_deliveries()
		self.save()
		return self.recipients

	@frappe.whitelist()
	def send(self):
		self.check_sender()
		if self.status != "Ready":
			frappe.throw(_("Prepare the campaign before sending it."))
		self.db_set("status", "Sending")
		frappe.enqueue(
			"kxcompliance.dpdpa.doctype.notice_campaign.notice_campaign.send_deliveries",
			queue="long",
			timeout=3600,
			campaign=self.name,
			job_id=f"dpdpa-campaign-{frappe.local.site}-{self.name}",
			deduplicate=True,
		)

	def count_deliveries(self):
		Delivery = frappe.qb.DocType(DELIVERY)
		counts = dict(
			frappe.qb.from_(Delivery)
			.select(Delivery.status, Count("*"))
			.where(Delivery.notice_campaign == self.name)
			.groupby(Delivery.status)
			.run()
		)
		self.recipients = sum(counts.values())
		self.sent = counts.get("Sent", 0)
		self.no_email = counts.get("No Email", 0)
		self.failed = counts.get("Failed", 0)


def message(notice_name: str) -> tuple[str, str]:
	"""The email: a line of introduction, the notice itself, and its address online."""
	c = notice.contact()
	text = frappe.db.get_value("Privacy Notice", notice_name, "notice_text")
	link = escape_html(notice.notice_url(notice_name))
	intro = _("{0} holds personal data about you. Please read how we use it and what you can do.").format(c.fiduciary)
	body = (
		f"<p>{escape_html(intro)}</p>{text}"
		f'<p>{escape_html(_("This notice is also online:"))} <a href="{link}">{link}</a></p>'
	)
	return _("How {0} uses your personal data").format(c.fiduciary), body


def send_deliveries(campaign: str):
	doc = frappe.get_doc("Notice Campaign", campaign)
	subject, body = message(doc.privacy_notice)
	pending = frappe.get_all(DELIVERY, {"notice_campaign": campaign, "status": "Pending"}, ["name", "email"])
	for i, row in enumerate(pending, 1):
		try:
			frappe.sendmail(
				recipients=[row.email],
				subject=subject,
				message=body,
				reference_doctype=DELIVERY,
				reference_name=row.name,
			)
			frappe.db.set_value(DELIVERY, row.name, {"status": "Sent", "sent_on": now_datetime()})
		except Exception as e:
			frappe.db.set_value(DELIVERY, row.name, {"status": "Failed", "error": str(e)[:500]})
		if i % 100 == 0:
			frappe.db.commit()
	doc.reload()
	doc.count_deliveries()
	doc.status = "Sent"
	doc.save(ignore_permissions=True)
