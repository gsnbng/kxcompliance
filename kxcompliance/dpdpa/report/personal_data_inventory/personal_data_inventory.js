// Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
// For license information, please see license.txt

frappe.query_reports["Personal Data Inventory"] = {
	filters: [
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: ["In use", "Confirmed", "Proposed", "Not Personal Data", "All"],
			default: "In use",
		},
		{
			fieldname: "processing_purpose",
			label: __("Purpose"),
			fieldtype: "Link",
			options: "Processing Purpose",
		},
		{
			fieldname: "data_principal_type",
			label: __("Whose Data"),
			fieldtype: "Link",
			options: "Data Principal Type",
		},
		{
			fieldname: "category",
			label: __("Category"),
			fieldtype: "Link",
			options: "Personal Data Category",
		},
		{
			fieldname: "reference_doctype",
			label: __("DocType"),
			fieldtype: "Link",
			options: "DocType",
		},
		{ fieldname: "sensitive_only", label: __("Sensitive Only"), fieldtype: "Check" },
		{ fieldname: "include_removed", label: __("Include Removed Fields"), fieldtype: "Check" },
	],
};
