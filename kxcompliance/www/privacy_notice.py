# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""A published privacy notice, open to anyone at /privacy-notice/<name>: the address in consent
confirmations and notice emails. Drafts are never shown."""

import frappe
from frappe import _
from frappe.utils import format_datetime

from kxcompliance.dpdpa import notice

no_cache = 1
sitemap = 0


def get_context(context):
	name = frappe.form_dict.get("name")
	shown = name and frappe.db.get_value(
		"Privacy Notice",
		name,
		("name", "status", "version", "language", "data_principal_type", "notice_text", "content_hash", "published_on"),
		as_dict=True,
	)
	if not shown or shown.status == "Draft":
		raise frappe.DoesNotExistError(_("There is no such privacy notice."))
	context.notice = shown
	context.published_on = format_datetime(shown.published_on)
	context.current = notice.current(shown.data_principal_type, shown.language) if shown.status == "Superseded" else None
	context.title = _("Privacy notice of {0}").format(notice.contact().fiduciary)
	context.no_breadcrumbs = True
