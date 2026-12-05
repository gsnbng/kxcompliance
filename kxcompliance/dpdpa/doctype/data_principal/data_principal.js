// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("Data Principal", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Find Records"), () =>
			frm.call("find_records").then((r) => {
				frappe.show_alert(__("{0} more records found.", [r.message]));
				frm.reload_doc();
			})
		);
		frm.add_custom_button(__("Requests"), () =>
			frappe.set_route("List", "Privacy Request", { data_principal: frm.doc.name })
		);
	},
});
