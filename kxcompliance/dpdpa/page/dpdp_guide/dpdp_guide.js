// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

// The Dpdpa module's summary note and user manual: /app/dpdp-guide/summary and
// /app/dpdp-guide/manual, linked from the DPDP workspace. The text comes from the app's own
// Markdown files (dpdpa/docs), rendered on the server.

const DPDP_GUIDES = {
	summary: __("Summary Note"),
	manual: __("User Manual"),
	status: __("This Month"),
	readiness: __("Go-Live Readiness"),
	training: __("Training"),
	audit: __("Mock Audit"),
	golive: __("Going Live"),
};

frappe.pages["dpdp-guide"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("DPDP Guide"),
		single_column: true,
	});
	for (const [view, label] of Object.entries(DPDP_GUIDES)) {
		page.add_inner_button(label, () => frappe.set_route("dpdp-guide", view));
	}
	page.set_secondary_action(__("Print"), () => window.print());

	const body = $('<div class="frappe-card dpdp-guide"></div>').appendTo(page.main);
	body.css({ padding: "var(--padding-xl)", maxWidth: "960px", margin: "0 auto", lineHeight: 1.6 });

	wrapper.show_guide = (view) => {
		if (!DPDP_GUIDES[view]) view = "summary";
		page.set_title(DPDP_GUIDES[view]);
		body.html(`<p class="text-muted">${__("Loading…")}</p>`);
		frappe
			.call("kxcompliance.dpdpa.guide.get_guide", { name: view })
			.then((r) => {
				// Trusted HTML: rendered on the server from the app's own Markdown files.
				body.html(r.message);
				body.find("table").addClass("table table-bordered");
			});
	};
};

frappe.pages["dpdp-guide"].on_page_show = function (wrapper) {
	wrapper.show_guide(frappe.get_route()[1]);
};
