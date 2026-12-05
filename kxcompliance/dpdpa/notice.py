# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Privacy notices for each kind of person (section 5, Rule 3).

A notice is written from the approved processing purposes and the confirmed data map: for each
purpose, the personal data held, why, on what ground, for how long, and with whom it is shared;
then how to withdraw consent, use one's rights and complain to the Board. Once published, its
words are fixed and fingerprinted, so a consent can show exactly which notice the person read."""

import hashlib
from urllib.parse import quote

import frappe
from frappe import _
from frappe.utils import escape_html, get_url, strip_html

from kxcompliance.dpdpa.doctype.processing_purpose.processing_purpose import retention_text

DPDP_SETTINGS = "DPDP Settings"
CONSENT_GROUNDS = ("Consent (s.6)", "Consent of parent or guardian (s.9)")


def needs_consent(lawful_ground: str | None) -> bool:
	return lawful_ground in CONSENT_GROUNDS


def fingerprint(text: str) -> str:
	return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def notice_url(name: str) -> str:
	return get_url(f"/privacy-notice/{quote(name)}")


def data_items(purpose: str, principal_type: str) -> str:
	"""The confirmed personal data held for a purpose about a kind of person, by category:
	"Contact Details: Email, Mobile No; Financial: Bank A/C No"."""
	Field = frappe.qb.DocType("Personal Data Field")
	rows = (
		frappe.qb.from_(Field)
		.select(Field.category, Field.field_label)
		.where(
			(Field.processing_purpose == purpose)
			& (Field.data_principal_type == principal_type)
			& (Field.status == "Confirmed")
			& (Field.field_missing == 0)
		)
		.orderby(Field.category)
		.orderby(Field.field_label)
		.run()
	)
	by_category: dict[str, list[str]] = {}
	for category, label in rows:
		labels = by_category.setdefault(category, [])
		if label and label.lower() not in (x.lower() for x in labels):
			labels.append(label)
	return "; ".join(f"{category}: {', '.join(labels)}" for category, labels in by_category.items())


def processors_for(purpose: str) -> list[str]:
	"""What the active processors serving a purpose do, in their own words."""
	Processor = frappe.qb.DocType("Data Processor")
	Link = frappe.qb.DocType("Data Processor Purpose")
	return (
		frappe.qb.from_(Link)
		.join(Processor)
		.on(Processor.name == Link.parent)
		.select(Processor.services)
		.where((Link.processing_purpose == purpose) & (Processor.status == "Active"))
		.run(pluck=True)
	)


def contact() -> frappe._dict:
	settings = frappe.get_cached_doc(DPDP_SETTINGS)
	return frappe._dict(
		fiduciary=settings.fiduciary_name or settings.company or "",
		name=settings.contact_name or settings.grievance_officer_name,
		email=settings.contact_email or settings.grievance_officer_email,
		phone=settings.contact_phone,
		role=settings.contact_role,
		grievance_name=settings.grievance_officer_name,
		grievance_email=settings.grievance_officer_email,
		response_days=settings.response_days,
	)


def write_text(doc) -> str:
	"""A first draft of the notice, in English, for the DPO to edit or translate."""
	c = contact()
	e = escape_html
	parts = [
		f"<h3>{e(_('Privacy notice of {0} for {1}').format(c.fiduciary, doc.data_principal_type))}</h3>",
		"<p>"
		+ e(
			_(
				"{0} holds personal data about you. This notice tells you what we hold, why, on what basis, "
				"for how long and with whom we share it, and how you can withdraw consent, use your rights "
				"under the Digital Personal Data Protection Act, 2023, and complain."
			).format(c.fiduciary)
		)
		+ "</p>",
		f"<h4>{e(_('What we hold and why'))}</h4>",
	]
	for row in doc.purposes:
		purpose = frappe.get_cached_doc("Processing Purpose", row.processing_purpose)
		shared = processors_for(purpose.name)
		basis = (
			_("Your consent. You may withdraw it at any time.")
			if needs_consent(purpose.lawful_ground)
			else _("Not consent: {0}.").format(_(purpose.lawful_ground))
		)
		items = (
			(_("Personal data"), row.data_items or data_items(purpose.name, doc.data_principal_type)),
			(_("Basis"), basis),
			(
				_("Kept for"),
				retention_text(purpose.retention_period, purpose.retention_unit, purpose.retention_from),
			),
			(_("Shared with"), "; ".join(shared) if shared else _("Nobody outside the company")),
		)
		parts.append(f"<p><strong>{e(_(purpose.purpose_name))}</strong>: {e(purpose.description or '')}</p>")
		parts.append("<ul>" + "".join(f"<li><strong>{e(k)}:</strong> {e(v or '')}</li>" for k, v in items) + "</ul>")

	reach = c.email or ""
	if c.phone:
		reach = _("{0} or {1}").format(reach, c.phone)
	rights = (
		_("To get a summary of your personal data we process, and with whom it is shared (section 11)."),
		_("To have it corrected, completed, updated or erased (section 12)."),
		_("To have a grievance answered (section 13)."),
		_("To nominate someone to act for you in case of death or incapacity (section 14)."),
	)
	parts += [
		f"<h4>{e(_('Withdrawing consent'))}</h4>",
		"<p>"
		+ e(
			_(
				"Where we rely on your consent, withdrawing it is as easy as giving it: use the link in the "
				"email confirming your consent, or write to {0}. We then stop using your data for that "
				"purpose, and tell those we share it with to stop. Withdrawal does not affect what was done "
				"before it."
			).format(c.email or "")
		)
		+ "</p>",
		f"<h4>{e(_('Your rights'))}</h4>",
		"<ul>" + "".join(f"<li>{e(x)}</li>" for x in rights) + "</ul>",
		"<p>"
		+ e(_("To use any of them, write to {0}. We answer within {1} days.").format(reach, c.response_days or 90))
		+ "</p>",
		f"<h4>{e(_('Contact and complaints'))}</h4>",
		"<p>"
		+ e(
			_("{0}: {1}, {2}. Grievance officer: {3}, {4}.").format(
				_(c.role or "Contact"), c.name or "", reach, c.grievance_name or "", c.grievance_email or ""
			)
		)
		+ "</p>",
		"<p>"
		+ e(
			_(
				"If you are not satisfied with our answer to a grievance, you may complain to the Data "
				"Protection Board of India (section 13(3))."
			)
		)
		+ "</p>",
	]
	return "\n".join(parts)


def publish_problems(doc) -> list[str]:
	"""What stops a notice from being published; empty when it is ready."""
	problems = []
	if not strip_html(doc.notice_text or "").strip():
		problems.append(_("Write the notice first."))
	for row in doc.purposes:
		status = frappe.db.get_value("Processing Purpose", row.processing_purpose, "status")
		if status != "Approved":
			problems.append(_("The purpose {0} is not approved.").format(row.processing_purpose))
		if not row.data_items:
			problems.append(
				_("No personal data of {0} is confirmed for {1} in the data map.").format(
					doc.data_principal_type, row.processing_purpose
				)
			)
	if not contact().email:
		problems.append(_("Enter the published contact email in DPDP Settings (section 8(9))."))
	return problems


def current(principal_type: str, language: str = "en") -> str | None:
	"""The published notice for a kind of person in a language."""
	return frappe.db.get_value(
		"Privacy Notice",
		{"data_principal_type": principal_type, "language": language, "status": "Published"},
		"name",
	)
