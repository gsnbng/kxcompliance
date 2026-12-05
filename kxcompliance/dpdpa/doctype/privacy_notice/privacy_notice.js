// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("Privacy Notice", {
	setup(frm) {
		frm.set_query("processing_purpose", "purposes", () => ({ filters: { status: ["!=", "Retired"] } }));
	},

	refresh(frm) {
		const draft = frm.doc.status === "Draft";
		frm.set_df_property("notice_text", "read_only", draft ? 0 : 1);
		frm.set_df_property("purposes", "read_only", draft ? 0 : 1);
		if (frm.is_new()) return;

		if (draft) {
			frm.add_custom_button(__("Write the Notice"), () => {
				const run = () => frm.call("write_notice").then(() => frm.reload_doc());
				if (frm.doc.notice_text) {
					frappe.confirm(__("Replace the notice text with a fresh draft?"), run);
				} else {
					run();
				}
			});
			if (frappe.user.has_role(["System Manager", "Data Protection Officer"])) {
				frm.add_custom_button(__("Publish"), () =>
					frappe.confirm(
						__("Once published, the words of this notice can never change. Publish it?"),
						() => frm.call("publish").then(() => frm.reload_doc())
					)
				).addClass("btn-primary");
			}
		} else {
			frm.add_custom_button(__("New Version"), () =>
				frm.call("new_version").then((r) => frappe.set_route("Form", "Privacy Notice", r.message))
			);
			frm.add_custom_button(__("View Public Page"), () =>
				window.open("/privacy-notice/" + encodeURIComponent(frm.doc.name))
			);
		}
		const colours = { Draft: "orange", Published: "green", Superseded: "gray" };
		frm.page.set_indicator(__(frm.doc.status), colours[frm.doc.status]);
	},
});
