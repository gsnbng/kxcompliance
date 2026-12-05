// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

frappe.listview_settings["Safeguard Check"] = {
	get_indicator(doc) {
		const colours = { Pass: "green", Warnings: "orange", Failures: "red" };
		return [__(doc.result), colours[doc.result], `result,=,${doc.result}`];
	},
	onload(listview) {
		if (frappe.user.has_role(["System Manager", "Data Protection Officer", "DPDP Auditor"])) {
			listview.page.add_inner_button(__("Run Check Now"), () =>
				frappe.call("kxcompliance.dpdpa.safeguards.run_now").then((r) =>
					frappe.set_route("Form", "Safeguard Check", r.message)
				)
			);
		}
	},
};
