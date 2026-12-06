# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Phase 8 of the Dpdpa module: Family Member in the data map, and marketing marked as targeted
advertising, which may never cover a child."""

from kxcompliance.dpdpa import data_map, family


def execute():
	family.mark_tracking_purposes()
	data_map.scan(["Family Member"])
