// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("Field Protection", {
	refresh(frm) {
		const applied = frm.doc.status === "Applied";
		frm.page.set_indicator(__(frm.doc.status), applied ? "green" : "orange");
		["reference_doctype", "hide_fields", "log_views", "allowed_roles"].forEach((f) =>
			frm.set_df_property(f, "read_only", applied ? 1 : 0)
		);
		if (frm.is_new() || !frappe.user.has_role(["System Manager", "Data Protection Officer"])) return;
		if (applied) {
			frm.add_custom_button(__("Undo"), () =>
				frappe.confirm(__("Show the sensitive fields of {0} to everyone who can open it again?", [frm.doc.reference_doctype]), () =>
					frm.call("undo").then(() => frm.reload_doc())
				)
			);
		} else {
			frm.add_custom_button(__("Apply"), () =>
				frappe.confirm(
					__("Hide {0} from every role but those listed, and log who opens {1} records?", [
						frm.doc.sensitive_fields,
						frm.doc.reference_doctype,
					]),
					() => frm.call("apply").then(() => frm.reload_doc())
				)
			).addClass("btn-primary");
		}
	},
});
