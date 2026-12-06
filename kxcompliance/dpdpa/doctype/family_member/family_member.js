// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

// A child's consent is the parent's: Record Consent opens a Consent Record already filled in with
// the employee as parent and their identity as already held (dpdpa/family.py).

frappe.ui.form.on("Family Member", {
	refresh(frm) {
		const colours = { Given: "green", Withdrawn: "gray", "Needed from parent": "red", "Needed from them": "orange" };
		if (frm.doc.consent_status) frm.page.set_indicator(__(frm.doc.consent_status), colours[frm.doc.consent_status]);
		if (frm.is_new() || frm.doc.consent_status === "Given") return;
		frm.add_custom_button(__("Record Consent"), () =>
			frappe.call("kxcompliance.dpdpa.family.consent_defaults", { name: frm.doc.name }).then((r) =>
				frappe.new_doc("Consent Record", r.message)
			)
		).addClass("btn-primary");
	},
});
