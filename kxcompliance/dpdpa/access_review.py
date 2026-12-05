# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The quarterly Access Review (Rule 6: access control and oversight).

At the start of each quarter, every enabled user whose roles let them open a record type holding
sensitive personal data is listed, with those roles and when they were last active. The Data
Protection Officer decides Keep or Remove for each; Apply Decisions takes the listed roles from
those marked Remove. Nothing changes until then."""

import frappe
from frappe import _
from frappe.utils import add_days, getdate, today
from frappe.utils.user import get_users_with_role

from kxcompliance.dpdpa.safeguards import sensitive_doctypes
from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

REVIEW = "Access Review"
QUARTER_MONTHS = (1, 4, 7, 10)
EVERYONE = ("All", "Guest", "Administrator", "Desk User")
DUE_DAYS = 30


def roles_with_access(doctypes: list[str]) -> set[str]:
	"""Roles that can open records of these types for everyone, not only their own."""
	roles = set()
	for doctype in doctypes:
		source = "Custom DocPerm" if frappe.db.exists("Custom DocPerm", {"parent": doctype}) else "DocPerm"
		roles.update(
			frappe.get_all(
				source, filters={"parent": doctype, "permlevel": 0, "read": 1, "if_owner": 0}, pluck="role"
			)
		)
	return roles - set(EVERYONE)


def users_with(roles: set[str]) -> dict[str, list[str]]:
	if not roles:
		return {}
	User = frappe.qb.DocType("User")
	HasRole = frappe.qb.DocType("Has Role")
	rows = (
		frappe.qb.from_(HasRole)
		.join(User)
		.on(User.name == HasRole.parent)
		.select(User.name, HasRole.role)
		.where(
			(HasRole.parenttype == "User")
			& HasRole.role.isin(sorted(roles))
			& (User.enabled == 1)
			& (User.user_type == "System User")
			& User.name.notin(("Administrator", "Guest"))
		)
		.run()
	)
	found: dict[str, list[str]] = {}
	for user, role in rows:
		found.setdefault(user, []).append(role)
	return found


def quarter(date=None) -> str:
	date = getdate(date or today())
	return f"{date.year}-Q{(date.month - 1) // 3 + 1}"


def create_review(period: str | None = None) -> str | None:
	"""This quarter's review; None if it exists or nobody can open sensitive records."""
	period = period or quarter()
	if frappe.db.exists(REVIEW, {"period": period}):
		return None
	people = users_with(roles_with_access(sensitive_doctypes()))
	if not people:
		return None
	review = frappe.get_doc(
		{
			"doctype": REVIEW,
			"period": period,
			"due_by": add_days(today(), DUE_DAYS),
			"entries": [
				{
					"user": user,
					"full_name": frappe.db.get_value("User", user, "full_name"),
					"roles": ", ".join(sorted(roles)),
					"last_active": frappe.db.get_value("User", user, "last_active"),
				}
				for user, roles in sorted(people.items())
			],
		}
	).insert(ignore_permissions=True)
	for user in get_users_with_role(DATA_PROTECTION_OFFICER) or get_users_with_role("System Manager"):
		frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": user,
				"description": _("Review who can open sensitive personal data this quarter ({0}).").format(period),
				"reference_type": REVIEW,
				"reference_name": review.name,
				"date": review.due_by,
				"assigned_by": "Administrator",
			}
		).insert(ignore_permissions=True)
	return review.name


def run_monthly():
	if getdate(today()).month in QUARTER_MONTHS:
		create_review()


@frappe.whitelist()
def start_review() -> str:
	if {"System Manager", DATA_PROTECTION_OFFICER}.isdisjoint(frappe.get_roles()):
		raise frappe.PermissionError(_("Only the Data Protection Officer starts an access review."))
	name = create_review()
	if not name:
		frappe.throw(
			_("This quarter's review already exists, or no one can open records holding confirmed sensitive data.")
		)
	return name
