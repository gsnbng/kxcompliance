# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Withdrawing consent in one click, from the link in the consent confirmation email
(/privacy-withdraw?key=...). The key alone identifies the consent; nothing else is asked."""

import frappe
from frappe import _

from kxcompliance.dpdpa import consent

no_cache = 1
sitemap = 0


def get_context(context):
	context.key = frappe.form_dict.get("key") or ""
	context.consent = consent.describe_for_page(context.key)
	context.title = _("Withdraw consent")
	context.no_breadcrumbs = True
