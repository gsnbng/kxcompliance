// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("Consent Record", {
	setup(frm) {
		frm.set_query("privacy_notice", () => ({
			filters: {
				status: "Published",
				...(frm.doc.data_principal_type ? { data_principal_type: frm.doc.data_principal_type } : {}),
			},
		}));
		frm.set_query("processing_purpose", () => ({
			query: "kxcompliance.dpdpa.consent.purposes_needing_consent",
			filters: { privacy_notice: frm.doc.privacy_notice },
		}));
	},

	privacy_notice(frm) {
		frm.set_value("processing_purpose", null);
	},

	refresh(frm) {
		if (frm.doc.docstatus === 1) {
			frm.page.clear_secondary_action();
			frm.add_custom_button(__("Withdraw"), () =>
				frappe.prompt(
					[
						{
							fieldname: "method",
							label: __("How It Was Withdrawn"),
							fieldtype: "Select",
							options: ["Written request", "In the app", "Consent Manager"],
							default: "Written request",
							reqd: 1,
						},
						{ fieldname: "reason", label: __("Reason Given"), fieldtype: "Small Text" },
					],
					(values) => frm.call("withdraw", values).then(() => frm.reload_doc()),
					__("Withdraw Consent"),
					__("Withdraw")
				)
			);
		}
	},
});
