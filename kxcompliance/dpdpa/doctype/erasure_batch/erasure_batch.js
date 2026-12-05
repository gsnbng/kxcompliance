// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

// Erasing is the Data Protection Officer's decision, in two steps for the retention run: send the
// notices, then erase once the notice period has passed (dpdpa/erasure.py).

frappe.ui.form.on("Erasure Batch", {
	refresh(frm) {
		const colours = { Proposed: "orange", "Notices Sent": "blue", Erased: "green", Cancelled: "gray" };
		frm.page.set_indicator(__(frm.doc.status), colours[frm.doc.status]);
		frm.add_custom_button(__("Records"), () =>
			frappe.set_route("List", "Erasure Item", { erasure_batch: frm.doc.name })
		);
		if (!frappe.user.has_role(["System Manager", "Data Protection Officer"])) return;

		if (frm.doc.status === "Proposed" && frm.doc.source === "Retention ended") {
			frm.add_custom_button(__("Send Notices"), () =>
				frappe.confirm(
					__("Email each person with an address that their data will be erased after the notice period?"),
					() =>
						frm.call("send_notices").then((r) => {
							frappe.show_alert(__("{0} notices sent.", [r.message]));
							frm.reload_doc();
						})
				)
			).addClass("btn-primary");
		}
		const ready =
			(frm.doc.status === "Notices Sent" || (frm.doc.status === "Proposed" && frm.doc.source === "Person asked")) &&
			(!frm.doc.erase_after || frappe.datetime.now_datetime() >= frm.doc.erase_after);
		if (ready) {
			frm.add_custom_button(__("Erase"), () =>
				frappe.confirm(
					__("Erase the listed fields of {0} records now? This cannot be undone.", [frm.doc.records]),
					() =>
						frm.call("erase").then((r) => {
							frappe.show_alert(
								__("{0} erased, {1} kept, {2} failed.", [r.message.erased, r.message.kept, r.message.failed])
							);
							frm.reload_doc();
						})
				)
			).addClass("btn-danger");
		}
		if (["Proposed", "Notices Sent"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Cancel Batch"), () =>
				frappe.confirm(__("Keep every record of this batch?"), () =>
					frm.call("cancel_batch").then(() => frm.reload_doc())
				)
			);
		}
	},
});
