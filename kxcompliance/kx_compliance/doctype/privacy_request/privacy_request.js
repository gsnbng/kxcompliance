// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

// The Dpdpa module's tools for answering a request (dpdpa/requests.py): a summary of the person's
// data drafted from the data map (section 11), and corrections applied to their records (section 12).

frappe.ui.form.on("Privacy Request", {
	refresh(frm) {
		if (frm.is_new() || ["Done", "Declined"].includes(frm.doc.status)) return;
		if (frm.doc.request_type === "See my data") {
			frm.add_custom_button(__("Write Access Summary"), () => {
				const run = () =>
					frappe
						.call("kxcompliance.dpdpa.requests.write_access_summary", { name: frm.doc.name })
						.then(() => frm.reload_doc());
				if (frm.doc.access_summary) {
					frappe.confirm(__("Replace the access summary with a fresh draft?"), run);
				} else {
					run();
				}
			});
		}
		if (
			frm.doc.request_type === "Correct my data" &&
			(frm.doc.corrections || []).some((row) => !row.applied_on) &&
			frappe.user.has_role(["System Manager", "Data Protection Officer", "Data Steward"])
		) {
			frm.add_custom_button(__("Apply Corrections"), () =>
				frappe.confirm(__("Change the records as listed under Corrections?"), () =>
					frappe
						.call("kxcompliance.dpdpa.requests.apply_corrections", { name: frm.doc.name })
						.then((r) => {
							frappe.show_alert(
								__("{0} applied, {1} could not be applied.", [r.message.applied, r.message.failed])
							);
							frm.reload_doc();
						})
				)
			);
		}
		if (
			frm.doc.request_type === "Erase my data" &&
			frm.doc.data_principal &&
			frappe.user.has_role(["System Manager", "Data Protection Officer"])
		) {
			frm.add_custom_button(__("Prepare Erasure"), () =>
				frappe
					.call("kxcompliance.dpdpa.erasure.prepare_for_request", { name: frm.doc.name })
					.then((r) => frappe.set_route("Form", "Erasure Batch", r.message))
			);
		}
		if (frm.doc.data_principal) {
			frm.add_custom_button(__("Person"), () =>
				frappe.set_route("Form", "Data Principal", frm.doc.data_principal)
			);
		}
	},
});
