// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("Data Protection Impact Assessment", {
	refresh(frm) {
		const colours = { Draft: "orange", Approved: "green", "Reported to Board": "blue" };
		frm.page.set_indicator(__(frm.doc.status), colours[frm.doc.status]);
		if (frm.is_new() || frm.doc.status !== "Draft") return;
		frm.add_custom_button(__("Fill From the Data Map"), () =>
			frappe.call("kxcompliance.dpdpa.sdf.fill_from_map", { name: frm.doc.name }).then((r) => {
				frappe.show_alert(__("{0} risks added.", [r.message]));
				frm.reload_doc();
			})
		);
		if (frappe.user.has_role(["System Manager", "Data Protection Officer"])) {
			frm.add_custom_button(__("Approve"), () =>
				frappe.confirm(__("Once approved, this assessment cannot change. Approve it?"), () =>
					frappe.call("kxcompliance.dpdpa.sdf.approve", { name: frm.doc.name }).then(() => frm.reload_doc())
				)
			).addClass("btn-primary");
		}
	},
});
