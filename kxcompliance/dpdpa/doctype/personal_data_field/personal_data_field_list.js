// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

// The personal-data map. Stewards confirm proposals in bulk with the list's Edit action
// (Status: Confirmed); the DPO can re-run the scan after customisations.

frappe.listview_settings["Personal Data Field"] = {
	add_fields: ["status", "field_missing", "sensitive"],

	get_indicator(doc) {
		if (doc.field_missing) {
			return [__("Field Removed"), "gray", "field_missing,=,1"];
		}
		const colours = { Proposed: "orange", Confirmed: "green", "Not Personal Data": "gray" };
		return [__(doc.status), colours[doc.status] || "gray", `status,=,${doc.status}`];
	},

	onload(listview) {
		listview.page.add_inner_button(__("Personal Data Inventory"), () =>
			frappe.set_route("query-report", "Personal Data Inventory")
		);
		if (frappe.user.has_role(["System Manager", "Data Protection Officer"])) {
			listview.page.add_inner_button(__("Scan for Personal Data"), () =>
				frappe
					.call("kxcompliance.dpdpa.data_map.start_scan")
					.then((r) => frappe.show_alert({ message: r.message, indicator: "blue" }, 10))
			);
		}
	},
};
