// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("Safeguard Check", {
	refresh(frm) {
		const colours = { Pass: "green", Warnings: "orange", Failures: "red" };
		frm.page.set_indicator(__(frm.doc.result), colours[frm.doc.result]);
	},
});

