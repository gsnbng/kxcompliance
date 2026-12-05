# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Phase 6 of the Dpdpa module: the DPO and auditors may read who opened protected records."""

from kxcompliance.dpdpa.setup import let_officers_read_view_log


def execute():
	let_officers_read_view_log()
