# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Employees' family members, and children's data (section 9, Rule 10).

A Family Member records an employee's child, spouse or parent with their date of birth. Their age
is worked out each day: a child's data needs the verifiable consent of a parent, recorded as a
Consent Record given by the employee as parent, with how the parent's identity was checked. When
a child turns 18 the parent's consent no longer covers them, and the DPO is asked to get their
own. Purposes that track, monitor or target advertising may never cover children (section 9(3))."""

from dateutil.relativedelta import relativedelta

import frappe
from frappe import _
from frappe.utils import getdate, today
from frappe.utils.user import get_users_with_role

from kxcompliance.dpdpa import catalogue, notice, rules
from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

FAMILY_MEMBER = "Family Member"
PARENT = "Parent or guardian"
HELD = "Identity already held (employee record)"
TRACKING_PURPOSES = (catalogue.MARKETING,)


def age_on(date_of_birth, on=None) -> int:
	return relativedelta(getdate(on or today()), getdate(date_of_birth)).years


def is_minor(date_of_birth) -> bool:
	return bool(date_of_birth) and age_on(date_of_birth) < rules.CHILD_AGE


def describe(doc):
	"""Fill a Family Member's age, child flag and consent status."""
	doc.age = age_on(doc.date_of_birth)
	doc.is_minor = int(doc.age < rules.CHILD_AGE)
	consent = (
		frappe.db.get_value(
			"Consent Record", doc.consent_record, ["docstatus", "given_by", "guardian_name"], as_dict=True
		)
		if doc.consent_record
		else None
	)
	if consent and consent.docstatus == 2:
		doc.consent_status = "Withdrawn"
	elif consent and consent.docstatus == 1 and not (consent.given_by == PARENT and not doc.is_minor):
		doc.consent_status = "Given"
	else:
		# No consent yet; or a parent's consent for someone now an adult, which no longer covers them.
		doc.consent_status = "Needed from parent" if doc.is_minor else "Needed from them"
	if consent and consent.docstatus == 1:
		doc.consent_given_by = (
			_("{0} (parent)").format(consent.guardian_name) if consent.given_by == PARENT else _("Themselves")
		)
	else:
		doc.consent_given_by = None


def on_consent_change(consent):
	"""A Consent Record about a Family Member was submitted or withdrawn."""
	if consent.reference_doctype != FAMILY_MEMBER or not consent.reference_name:
		return
	member = frappe.get_doc(FAMILY_MEMBER, consent.reference_name)
	if consent.docstatus == 1 or member.consent_record == consent.name:
		member.consent_record = consent.name
		member.flags.ignore_permissions = True
		member.save()


def check_consent(consent):
	"""Refuse consent that the Act does not allow for a child (section 9, Rule 10)."""
	child = consent.given_by == PARENT
	if consent.reference_doctype == FAMILY_MEMBER and consent.reference_name:
		minor = is_minor(frappe.db.get_value(FAMILY_MEMBER, consent.reference_name, "date_of_birth"))
		if minor and consent.given_by != PARENT:
			frappe.throw(
				_("{0} is under 18: their parent must give the consent (section 9).").format(consent.principal_name)
			)
		child = child or minor
	if child and frappe.db.get_value("Processing Purpose", consent.processing_purpose, "is_tracking"):
		frappe.throw(
			_("{0} tracks, monitors or targets advertising, which is never allowed for a child (section 9(3)).").format(
				consent.processing_purpose
			)
		)
	if consent.given_by == PARENT and not consent.guardian_verification:
		frappe.throw(_("Say how the parent's identity was checked (Rule 10)."))


@frappe.whitelist()
def consent_defaults(name: str) -> dict:
	"""What a new Consent Record for this family member starts with."""
	member = frappe.get_doc(FAMILY_MEMBER, name)
	member.check_permission("read")
	email = None
	if member.employee:
		values = (
			frappe.db.get_value(
				"Employee", member.employee, ["prefered_email", "personal_email", "company_email"], as_dict=True
			)
			or {}
		)
		email = values.get("prefered_email") or values.get("personal_email") or values.get("company_email")
	shown = notice.current(catalogue.FAMILY_MEMBER)
	if not shown:
		frappe.throw(_("Publish the privacy notice for {0} first.").format(catalogue.FAMILY_MEMBER))
	defaults = {
		"principal_name": member.full_name,
		"data_principal_type": catalogue.FAMILY_MEMBER,
		"reference_doctype": FAMILY_MEMBER,
		"reference_name": member.name,
		"privacy_notice": shown,
		"processing_purpose": member.processing_purpose,
		"email": email,
	}
	if member.is_minor:
		defaults.update({"given_by": PARENT, "guardian_name": member.employee_name, "guardian_verification": HELD})
	return defaults


def run_daily():
	"""Ages move on: a child who turns 18 needs their own consent."""
	officers = get_users_with_role(DATA_PROTECTION_OFFICER) or get_users_with_role("System Manager")
	for name in frappe.get_all(FAMILY_MEMBER, pluck="name"):
		member = frappe.get_doc(FAMILY_MEMBER, name)
		was_minor, old = member.is_minor, (member.age, member.is_minor, member.consent_status)
		describe(member)
		if (member.age, member.is_minor, member.consent_status) == old:
			continue
		member.db_set(
			{"age": member.age, "is_minor": member.is_minor, "consent_status": member.consent_status},
			update_modified=False,
		)
		if was_minor and not member.is_minor:
			for user in officers:
				frappe.get_doc(
					{
						"doctype": "ToDo",
						"allocated_to": user,
						"description": _(
							"{0}, child of {1}, has turned 18: their parent's consent no longer covers them. "
							"Ask them for their own."
						).format(member.full_name, member.employee_name),
						"reference_type": FAMILY_MEMBER,
						"reference_name": member.name,
						"assigned_by": "Administrator",
					}
				).insert(ignore_permissions=True)


def mark_tracking_purposes():
	"""Marketing is targeted advertising: flag the starting purpose so it can never cover a child."""
	for purpose in TRACKING_PURPOSES:
		if frappe.db.exists("Processing Purpose", purpose):
			frappe.db.set_value("Processing Purpose", purpose, "is_tracking", 1, update_modified=False)
