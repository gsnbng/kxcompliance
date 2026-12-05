// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

frappe.listview_settings["Access Review"] = {
	onload(listview) {
		if (frappe.user.has_role(["System Manager", "Data Protection Officer"])) {
			listview.page.add_inner_button(__("Start This Quarter's Review"), () =>
				frappe.call("kxcompliance.dpdpa.access_review.start_review").then((r) =>
					frappe.set_route("Form", "Access Review", r.message)
				)
			);
		}
	},
};
