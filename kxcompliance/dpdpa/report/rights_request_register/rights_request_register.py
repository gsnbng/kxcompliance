# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

from kxcompliance.dpdpa import registers


def execute(filters: dict | None = None):
	return registers.rights_request_register(filters)
