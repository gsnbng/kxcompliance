# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Consent for people who may have no login (section 6).

Each Consent Record is one person's consent to one purpose, given after reading one published
notice. It is submitted and cannot then be edited; withdrawing it cancels it, keeping when and how.
The person gets an email confirming what they agreed to, with a link that withdraws it in one
click, as easy as giving it (section 6(4)). The link carries a random key that is stored only as
a hash. On withdrawal the Data Protection Officer is given a task to stop the processing and to
tell the processors serving that purpose (section 6(6))."""

import hashlib

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import escape_html, format_datetime, get_url, now_datetime
from frappe.utils.user import get_users_with_role

from kxcompliance.dpdpa import notice
from kxcompliance.dpdpa.doctype.processing_purpose.processing_purpose import retention_text
from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

CONSENT_RECORD = "Consent Record"


def key_hash(key: str) -> str:
	return hashlib.sha256((key or "").encode("utf-8")).hexdigest()


def new_withdraw_key(doc) -> str:
	key = frappe.generate_hash(length=40)
	doc.db_set("withdraw_key_hash", key_hash(key), update_modified=False)
	return key


def withdraw_url(key: str) -> str:
	return get_url(f"/privacy-withdraw?key={key}")


def send_confirmation(doc):
	"""Tell the person what they agreed to, and how to undo it."""
	key = new_withdraw_key(doc)
	purpose = frappe.get_doc("Processing Purpose", doc.processing_purpose)
	c = notice.contact()
	e = escape_html
	lines = [
		_("Dear {0},").format(doc.principal_name),
		_("On {0} you agreed that {1} may use your personal data for this purpose:").format(
			format_datetime(doc.given_on), c.fiduciary
		),
	]
	body = "".join(f"<p>{e(x)}</p>" for x in lines)
	body += f"<p><strong>{e(purpose.purpose_name)}</strong>: {e(purpose.description or '')}</p>"
	body += "<p>" + e(
		_("Kept for: {0}.").format(
			retention_text(purpose.retention_period, purpose.retention_unit, purpose.retention_from)
		)
	)
	body += "</p><p>" + _("Read the notice you agreed to: {0}").format(
		f'<a href="{e(notice.notice_url(doc.privacy_notice))}">{e(doc.privacy_notice)}</a>'
	)
	body += "</p><p>" + _("You can withdraw this consent at any time, in one click: {0}").format(
		f'<a href="{e(withdraw_url(key))}">{e(_("Withdraw my consent"))}</a>'
	)
	body += "</p><p>" + e(_("Questions: {0}.").format(c.email or "")) + "</p>"
	frappe.sendmail(
		recipients=[doc.email],
		subject=_("Your consent to {0}: {1}").format(c.fiduciary, purpose.purpose_name),
		message=body,
		reference_doctype=CONSENT_RECORD,
		reference_name=doc.name,
	)


def record_withdrawal(doc):
	"""Called as a Consent Record is cancelled: fill in when and how, then hand out the work."""
	method, reason = doc.flags.withdrawal or ("Written request", None)
	doc.db_set(
		{
			"status": "Withdrawn",
			"withdrawn_on": now_datetime(),
			"withdrawal_method": method,
			"withdrawal_reason": reason,
			"withdraw_key_hash": None,
		}
	)
	raise_stop_tasks(doc)
	from kxcompliance.dpdpa import consent_manager

	consent_manager.on_withdrawal(doc)


def raise_stop_tasks(doc) -> list[str]:
	"""A task for each Data Protection Officer, naming the processors to tell; returns them."""
	Processor = frappe.qb.DocType("Data Processor")
	Link = frappe.qb.DocType("Data Processor Purpose")
	names = (
		frappe.qb.from_(Link)
		.join(Processor)
		.on(Processor.name == Link.parent)
		.select(Processor.name)
		.where((Link.processing_purpose == doc.processing_purpose) & (Processor.status == "Active"))
		.run(pluck=True)
	)
	description = _("{0} withdrew consent to {1}. Stop using their data for it within a reasonable time.").format(
		doc.principal_name, doc.processing_purpose
	)
	if names:
		description += " " + _("Tell these processors to stop too (section 6(6)): {0}.").format(", ".join(names))
	# Until a Data Protection Officer is appointed, the System Managers get the task.
	for user in get_users_with_role(DATA_PROTECTION_OFFICER) or get_users_with_role("System Manager"):
		frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": user,
				"description": description,
				"reference_type": CONSENT_RECORD,
				"reference_name": doc.name,
				"priority": "High",
				"assigned_by": "Administrator",
			}
		).insert(ignore_permissions=True)
	return names


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def purposes_needing_consent(doctype, txt, searchfield, start, page_len, filters):
	"""The purposes a notice tells people about that rest on consent: those a Consent Record can be for."""
	Row = frappe.qb.DocType("Privacy Notice Purpose")
	return (
		frappe.qb.from_(Row)
		.select(Row.processing_purpose)
		.where(
			(Row.parent == (filters or {}).get("privacy_notice"))
			& (Row.parenttype == "Privacy Notice")
			& (Row.consent_needed == 1)
			& Row.processing_purpose.like(f"%{txt}%")
		)
		.orderby(Row.idx)
		.limit(page_len)
		.offset(start)
		.run()
	)


def find_by_key(key: str) -> str | None:
	if not key or len(key) < 20:
		return None
	return frappe.db.get_value(CONSENT_RECORD, {"withdraw_key_hash": key_hash(key), "docstatus": 1}, "name")


def describe_for_page(key: str) -> dict | None:
	"""What the withdrawal page shows: only what the person already knows."""
	name = find_by_key(key)
	if not name:
		return None
	doc = frappe.get_doc(CONSENT_RECORD, name)
	return {
		"principal_name": doc.principal_name,
		"purpose": doc.processing_purpose,
		"given_on": format_datetime(doc.given_on),
		"notice": doc.privacy_notice,
		"notice_url": notice.notice_url(doc.privacy_notice),
		"fiduciary": notice.contact().fiduciary,
	}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def withdraw_by_key(key: str) -> str:
	name = find_by_key(key)
	if not name:
		frappe.throw(_("This link is not valid, or the consent has already been withdrawn."))
	doc = frappe.get_doc(CONSENT_RECORD, name)
	doc.flags.ignore_permissions = True
	doc.flags.withdrawal = ("Email link", None)
	doc.cancel()
	return _("Your consent to {0} has been withdrawn. We will stop using your data for it.").format(
		doc.processing_purpose
	)
