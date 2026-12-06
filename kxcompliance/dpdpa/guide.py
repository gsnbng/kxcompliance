# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The Dpdpa module's summary note and user manual, shown on the DPDP Guide page in Desk.

They are kept as Markdown beside the code (dpdpa/docs), so they change with the module."""

from pathlib import Path

import frappe
from frappe import _
from frappe.utils import md_to_html

from kxcompliance.dpdpa.setup import ROLES

DOCS = Path(__file__).parent / "docs"
GUIDES = {
	"summary": "summary_note.md",
	"manual": "user_manual.md",
	"training": "training.md",
	"audit": "mock_audit.md",
	"golive": "go_live.md",
}
# The page's own roles (page/dpdp_guide/dpdp_guide.json): an API call is not checked against them.
READERS = (*ROLES, "System Manager", "Compliance Manager", "Compliance Auditor")


@frappe.whitelist()
def get_guide(name: str) -> str:
	# Checked here rather than with frappe.only_for, which lets everyone through in tests.
	if set(READERS).isdisjoint(frappe.get_roles()):
		raise frappe.PermissionError(_("The DPDP guide is for the DPDP roles and compliance managers."))
	if name == "status":
		from kxcompliance.dpdpa.governance import status_html

		return status_html()
	if name == "readiness":
		from kxcompliance.dpdpa.readiness import readiness_html

		return readiness_html()
	if name not in GUIDES:
		frappe.throw(_("There is no DPDP guide called {0}.").format(name))
	return md_to_html((DOCS / GUIDES[name]).read_text(encoding="utf-8"))
