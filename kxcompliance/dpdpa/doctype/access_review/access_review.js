// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("Access Review", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.status === "Completed") return;
		if (!frappe.user.has_role(["System Manager", "Data Protection Officer"])) return;
		frm.add_custom_button(__("Apply Decisions"), () =>
			frappe.confirm(__("Take the listed roles from every user marked Remove?"), () =>
				frm.call("apply_decisions").then((r) => {
					frappe.show_alert(__("{0} users' access removed; {1} still to decide.", [r.message.removed, r.message.undecided]));
					frm.reload_doc();
				})
			)
		).addClass("btn-primary");
	},
});
