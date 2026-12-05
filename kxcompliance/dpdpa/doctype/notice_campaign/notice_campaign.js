// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("Notice Campaign", {
	setup(frm) {
		frm.set_query("privacy_notice", () => ({ filters: { status: "Published" } }));
	},

	refresh(frm) {
		if (frm.is_new()) return;
		if (["Draft", "Ready"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Prepare"), () =>
				frm.call("prepare").then((r) => {
					frappe.show_alert(__("{0} people listed.", [r.message]));
					frm.reload_doc();
				})
			);
		}
		if (frm.doc.status === "Ready") {
			frm.add_custom_button(__("Send"), () =>
				frappe.confirm(
					__("Email the notice to {0} people now?", [frm.doc.recipients - frm.doc.no_email]),
					() => frm.call("send").then(() => frm.reload_doc())
				)
			).addClass("btn-primary");
		}
		if (frm.doc.recipients) {
			frm.add_custom_button(__("Deliveries"), () =>
				frappe.set_route("List", "Notice Delivery", { notice_campaign: frm.doc.name })
			);
		}
	},
});
