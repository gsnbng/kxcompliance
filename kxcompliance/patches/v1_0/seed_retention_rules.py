# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Phase 5 of the Dpdpa module: the starting retention rules, switched off for the DPO to review."""

from kxcompliance.dpdpa.erasure import seed_rules


def execute():
	seed_rules()
