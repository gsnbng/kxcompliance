// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

// The Dpdpa module's breach response (dpdpa/breach.py): notices to the people affected, and the
// Board's first intimation and detailed report drafted from this record.

frappe.ui.form.on("Personal Data Breach", {
	refresh(frm) {
		if (frm.is_new()) return;
		const call = (method, then) =>
			frappe.call(`kxcompliance.dpdpa.breach.${method}`, { name: frm.doc.name }).then((r) => {
				if (then) then(r.message);
				frm.reload_doc();
			});
		const officer = frappe.user.has_role(["System Manager", "Data Protection Officer"]);

		frm.add_custom_button(__("Write Board Intimation"), () => call("write_intimation"), __("Board"));
		frm.add_custom_button(__("Write Board Report"), () => call("write_report"), __("Board"));
		if (officer && (frm.doc.affected_records || []).length) {
			frm.add_custom_button(
				__("Prepare Notices"),
				() => call("prepare_notices", (n) => frappe.show_alert(__("{0} people listed.", [n]))),
				__("People")
			);
		}
		if (officer && frm.doc.notices_prepared) {
			frm.add_custom_button(
				__("Send Notices"),
				() =>
					frappe.confirm(__("Email each person listed that their data was affected?"), () =>
						call("send_notices", (n) => frappe.show_alert(__("{0} notices sent.", [n])))
					),
				__("People")
			);
			frm.add_custom_button(
				__("Notices"),
				() => frappe.set_route("List", "Breach Notice", { personal_data_breach: frm.doc.name }),
				__("People")
			);
		}
	},
});
