# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Hiding a record type's sensitive personal data from roles that do not need it (Rule 6), and
logging who opens its records.

Frappe 15 cannot mask a field, so a sensitive field is moved to its own permission level, which
only the allowed roles can read (and write, where they can write the record). Views are logged
with Frappe's own view log. Apply records everything it creates, and Undo removes exactly that.

Not hidden: mandatory fields (others could no longer create the record), fields already at a
higher level, and fields in child tables; the form lists them under Not Hidden."""

import json

import frappe
from frappe import _
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.model.document import Document
from frappe.permissions import add_permission, update_permission_property
from frappe.utils import now_datetime

from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

LEVEL = 7  # the app's own signatory masking uses level 1 (compat.py)
APPLIERS = ("System Manager", DATA_PROTECTION_OFFICER)


def level0(doctype: str, role: str) -> frappe._dict | None:
	"""A role's own rule for opening a record type: its custom rule if the type has custom rules."""
	source = "Custom DocPerm" if frappe.db.exists("Custom DocPerm", {"parent": doctype}) else "DocPerm"
	return frappe.db.get_value(
		source, {"parent": doctype, "role": role, "permlevel": 0, "if_owner": 0}, ["read", "write"], as_dict=True
	)


class FieldProtection(Document):
	def validate(self):
		meta = frappe.get_meta(self.reference_doctype)
		if meta.istable or meta.issingle:
			frappe.throw(_("Protect the record type that holds {0}, not the table itself.").format(self.reference_doctype))
		before = self.get_doc_before_save()
		if before and before.status == "Applied" and not self.flags.applying:
			changed = (
				self.reference_doctype != before.reference_doctype
				or self.role_names() != before.role_names()
				or self.hide_fields != before.hide_fields
				or self.log_views != before.log_views
			)
			if changed:
				frappe.throw(_("Undo the protection before changing it, then apply it again."))
		hidden, not_hidden = self.plan()
		self.sensitive_fields = ", ".join(hidden) or _("None confirmed in the data map yet")
		self.not_hidden = "\n".join(not_hidden) or None

	def role_names(self) -> list[str]:
		return sorted(row.role for row in self.allowed_roles)

	def plan(self) -> tuple[list[str], list[str]]:
		"""(fields to hide, notes on the sensitive fields that will not be)."""
		meta = frappe.get_meta(self.reference_doctype)
		tables = [t.options for t in meta.get_table_fields()]
		Field = frappe.qb.DocType("Personal Data Field")
		mapped = (
			frappe.qb.from_(Field)
			.select(Field.reference_doctype, Field.fieldname)
			.where(
				(Field.status == "Confirmed")
				& (Field.sensitive == 1)
				& (Field.field_missing == 0)
				& Field.reference_doctype.isin([self.reference_doctype, *tables])
			)
			.orderby(Field.fieldname)
			.run()
		)
		ours = set(json.loads(self.applied_records or "{}").get("fields", []))
		hide, notes = [], []
		for doctype, fieldname in mapped:
			if doctype != self.reference_doctype:
				notes.append(_("{0}.{1}: in a child table").format(doctype, fieldname))
				continue
			df = meta.get_field(fieldname)
			if not df:
				continue
			if df.reqd:
				notes.append(_("{0}: mandatory, so others could not create the record").format(fieldname))
			elif df.permlevel and not (df.permlevel == LEVEL and fieldname in ours):
				notes.append(_("{0}: already at permission level {1}").format(fieldname, df.permlevel))
			else:
				hide.append(fieldname)
		return hide, notes

	def check_applier(self):
		self.check_permission("write")
		# Checked here, not with frappe.only_for, which lets everyone through in tests.
		if set(APPLIERS).isdisjoint(frappe.get_roles()):
			raise frappe.PermissionError(_("Only the Data Protection Officer or a System Manager applies a protection."))

	@frappe.whitelist()
	def apply(self):
		self.check_applier()
		if self.status == "Applied":
			frappe.throw(_("{0} is already protected.").format(self.reference_doctype))
		doctype = self.reference_doctype
		meta = frappe.get_meta(doctype)
		hide, _notes = self.plan()
		roles = self.role_names()
		if self.hide_fields and hide:
			if not roles:
				frappe.throw(_("Choose the roles that may still see the sensitive fields."))
			if any(df.permlevel == LEVEL for df in meta.fields):
				frappe.throw(_("{0} already uses permission level {1}.").format(doctype, LEVEL))
			if frappe.db.exists("Custom DocPerm", {"parent": doctype, "permlevel": LEVEL}):
				frappe.throw(_("{0} already has permission rules at level {1}.").format(doctype, LEVEL))
			rules = {role: level0(doctype, role) for role in roles}
			for role, rule in rules.items():
				if not (rule and rule.read):
					frappe.throw(
						_("{0} cannot open {1} records, so it cannot be allowed to see their sensitive fields.").format(
							role, doctype
						)
					)

		records = {"fields": [], "property_setters": [], "custom_perms": []}
		if self.hide_fields and hide:
			for fieldname in hide:
				setter = make_property_setter(
					doctype, fieldname, "permlevel", LEVEL, "Int", validate_fields_for_doctype=False
				)
				records["property_setters"].append(setter.name)
				records["fields"].append(fieldname)
			for role in roles:
				# Checked above that no rule exists at this level, so each one made here is ours.
				add_permission(doctype, role, LEVEL)
				if rules[role].write:
					update_permission_property(doctype, role, LEVEL, "write", 1, validate=False)
				records["custom_perms"].append(
					frappe.db.get_value("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": LEVEL})
				)
		if self.log_views and not meta.track_views:
			setter = make_property_setter(
				doctype, None, "track_views", 1, "Check", for_doctype=True, validate_fields_for_doctype=False
			)
			records["property_setters"].append(setter.name)
		frappe.clear_cache(doctype=doctype)
		self.update(
			{
				"status": "Applied",
				"permlevel": LEVEL if records["fields"] else 0,
				"applied_on": now_datetime(),
				"applied_by": frappe.session.user,
				"applied_records": json.dumps(records),
			}
		)
		self.flags.applying = True
		self.save()

	@frappe.whitelist()
	def undo(self):
		self.check_applier()
		if self.status != "Applied":
			frappe.throw(_("{0} is not protected.").format(self.reference_doctype))
		records = json.loads(self.applied_records or "{}")
		for name in records.get("property_setters", []):
			frappe.delete_doc_if_exists("Property Setter", name)
		for name in filter(None, records.get("custom_perms", [])):
			frappe.delete_doc_if_exists("Custom DocPerm", name)
		frappe.clear_cache(doctype=self.reference_doctype)
		self.db_set(
			{"status": "Not Applied", "permlevel": 0, "applied_on": None, "applied_by": None, "applied_records": None}
		)
