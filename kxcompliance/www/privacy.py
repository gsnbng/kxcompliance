# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The public privacy page at /privacy: anyone verifies their email with a code and then asks to see,
correct or erase their data, raises a grievance or nominates someone (dpdpa/privacy_page.py)."""

import frappe
from frappe import _
from frappe.utils import cint

from kxcompliance.dpdpa import notice
from kxcompliance.dpdpa.privacy_page import REQUEST_TYPES

no_cache = 1
sitemap = 0


def get_context(context):
	c = notice.contact()
	context.enabled = cint(frappe.db.get_single_value("DPDP Settings", "privacy_page_enabled"))
	context.fiduciary = c.fiduciary
	context.contact_email = c.email
	context.response_days = c.response_days or 90
	context.request_types = [(t, _(t)) for t in REQUEST_TYPES]
	context.title = _("Your personal data")
	context.no_breadcrumbs = True
