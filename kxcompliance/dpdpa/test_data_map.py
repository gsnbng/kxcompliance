# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe

from kxcompliance.dpdpa import catalogue
from kxcompliance.dpdpa.data_map import PERSONAL_DATA_FIELD, classify, scan
from kxcompliance.dpdpa.doctype.processing_purpose.processing_purpose import retention_text
from kxcompliance.dpdpa.report.personal_data_inventory.personal_data_inventory import execute
from kxcompliance.testing import IntegrationTestCase, as_user


def field(fieldname, fieldtype="Data", options=None):
	return frappe._dict(fieldname=fieldname, fieldtype=fieldtype, options=options)


def clear_map(doctype):
	Field = frappe.qb.DocType(PERSONAL_DATA_FIELD)
	frappe.qb.from_(Field).delete().where(Field.reference_doctype == doctype).run()


class TestClassify(IntegrationTestCase):
	def test_names_that_hold_personal_data(self):
		cases = {
			"pan_number": catalogue.GOVERNMENT_ID,
			"aadhar_card_": catalogue.GOVERNMENT_ID,
			"passport_number": catalogue.GOVERNMENT_ID,
			"provident_fund_account": catalogue.GOVERNMENT_ID,
			"bank_ac_no": catalogue.FINANCIAL,
			"ifsc_code": catalogue.FINANCIAL,
			"latitude": catalogue.LOCATION,
			"blood_group": catalogue.HEALTH,
			"custom_no_of_dependents": catalogue.FAMILY,
			"family_background": catalogue.FAMILY,
			"father_name": catalogue.FAMILY,
			"personal_email": catalogue.CONTACT,
			"cell_number": catalogue.CONTACT,
			"permanent_address": catalogue.CONTACT,
			"ip_address": catalogue.ONLINE,
			"employee_name": catalogue.IDENTITY,
			"date_of_birth": catalogue.IDENTITY,
		}
		for fieldname, category in cases.items():
			with self.subTest(fieldname=fieldname):
				self.assertEqual(classify("Employee", field(fieldname))[0], category)

	def test_names_that_do_not(self):
		for fieldname in ("company", "child_doctype", "span", "item_name", "posting_date", "panel_size"):
			with self.subTest(fieldname=fieldname):
				self.assertIsNone(classify("Item", field(fieldname))[0])

	def test_types_that_hold_personal_data(self):
		self.assertEqual(classify("X", field("where", "Geolocation"))[0], catalogue.LOCATION)
		self.assertEqual(classify("X", field("reach", "Data", "Email"))[0], catalogue.CONTACT)
		self.assertEqual(classify("X", field("reach", "Phone"))[0], catalogue.CONTACT)

	def test_links_and_layout_are_skipped(self):
		self.assertIsNone(classify("X", field("employee_name", "Link", "Employee"))[0])
		self.assertEqual(classify("X", field("gender", "Link", "Gender"))[0], catalogue.IDENTITY)
		self.assertIsNone(classify("X", field("pan_section", "Section Break"))[0])
		self.assertIsNone(classify("X", frappe._dict(fieldname="email", fieldtype="Data", is_virtual=1))[0])

	def test_purpose_follows_the_doctype(self):
		self.assertEqual(
			catalogue.suggest("Job Applicant", "HR", catalogue.CONTACT), (catalogue.RECRUITMENT, catalogue.APPLICANT)
		)
		self.assertEqual(
			catalogue.suggest("Employee Checkin", "HR", catalogue.LOCATION), (catalogue.OUTSTATION, catalogue.EMPLOYEE)
		)
		self.assertEqual(
			catalogue.suggest("Employee", "Setup", catalogue.FAMILY),
			(catalogue.FAMILY_BENEFITS, catalogue.FAMILY_MEMBER),
		)
		self.assertEqual(catalogue.suggest("Item", "Stock", catalogue.CONTACT), (None, None))


class TestScan(IntegrationTestCase):
	def test_proposes_once_and_keeps_reviews(self):
		clear_map("Contact")
		self.assertGreater(scan(["Contact"])["proposed"], 0)
		email = frappe.get_doc(PERSONAL_DATA_FIELD, "Contact.email_id")
		self.assertEqual((email.status, email.category, email.found_by), ("Proposed", catalogue.CONTACT, "Scan"))

		email.status = "Not Personal Data"
		email.save()
		self.assertEqual(scan(["Contact"]), {"proposed": 0, "flagged": 0})
		self.assertEqual(frappe.db.get_value(PERSONAL_DATA_FIELD, "Contact.email_id", "status"), "Not Personal Data")

	def test_flags_fields_that_are_gone(self):
		clear_map("Contact")
		scan(["Contact"])
		# As if a customisation had removed the field after it was mapped.
		Field = frappe.qb.DocType(PERSONAL_DATA_FIELD)
		frappe.qb.update(Field).set(Field.name, "Contact.no_such_field").set(Field.fieldname, "no_such_field").where(
			Field.name == "Contact.email_id"
		).run()
		frappe.db.delete(PERSONAL_DATA_FIELD, {"name": "Contact.email_id"})
		self.assertEqual(scan(["Contact"])["flagged"], 1)
		self.assertEqual(frappe.db.get_value(PERSONAL_DATA_FIELD, "Contact.no_such_field", "field_missing"), 1)


class TestPersonalDataField(IntegrationTestCase):
	def make(self, **values):
		clear_map("Contact")
		return frappe.get_doc(
			{"doctype": PERSONAL_DATA_FIELD, "reference_doctype": "Contact", "fieldname": "mobile_no", **values}
		).insert()

	def test_describes_the_field(self):
		doc = self.make()
		self.assertEqual(doc.name, "Contact.mobile_no")
		self.assertEqual((doc.field_label, doc.module, doc.found_by), ("Mobile No", "Contacts", "Added by hand"))

	def test_refuses_a_field_that_does_not_exist(self):
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{"doctype": PERSONAL_DATA_FIELD, "reference_doctype": "Contact", "fieldname": "no_such_field"}
			).insert()

	def test_confirming_needs_the_whole_entry(self):
		doc = self.make(category=catalogue.CONTACT)
		doc.status = "Confirmed"
		with self.assertRaises(frappe.ValidationError):
			doc.save()

		doc.reload()
		doc.update(
			{"status": "Confirmed", "data_principal_type": catalogue.CUSTOMER, "processing_purpose": catalogue.SALES}
		)
		doc.save()
		self.assertEqual(doc.confirmed_by, frappe.session.user)
		self.assertTrue(doc.confirmed_on)
		self.assertEqual((doc.sensitive, doc.erasure_action), (0, "Blank"))

		doc.status = "Proposed"
		doc.save()
		self.assertFalse(doc.confirmed_by or doc.confirmed_on)


class TestProcessingPurpose(IntegrationTestCase):
	def setUp(self):
		frappe.delete_doc_if_exists("Processing Purpose", "_Test Purpose", force=True)

	def make(self, **values):
		return frappe.get_doc(
			{
				"doctype": "Processing Purpose",
				"purpose_name": "_Test Purpose",
				"lawful_ground": "Consent (s.6)",
				"description": "Testing",
				"data_principals": [{"data_principal_type": catalogue.CUSTOMER}],
				**values,
			}
		)

	def test_seeded_purposes(self):
		self.assertEqual(frappe.db.get_value("Processing Purpose", catalogue.HR, "retention_period"), 8)
		self.assertFalse(frappe.db.get_value("Processing Purpose", catalogue.OUTSTATION, "retention_period"))

	def test_negative_retention_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			self.make(retention_period=-1).insert()

	def test_only_the_dpo_approves(self):
		doc = self.make().insert()
		doc.status = "Approved"
		with as_user("Guest"), self.assertRaises(frappe.PermissionError):
			doc.save(ignore_permissions=True)

		doc.reload()
		doc.status = "Approved"
		doc.save()
		self.assertEqual(doc.approved_by, frappe.session.user)
		doc.status = "Draft"
		doc.save()
		self.assertFalse(doc.approved_by)

	def test_retention_in_words(self):
		self.assertEqual(retention_text(8, "Years", "When collected"), "8 years, counted from when collected")
		self.assertEqual(retention_text(1, "Years", "Last activity"), "1 year, counted from last activity")
		self.assertEqual(retention_text(None, "Years", "Last activity"), "Not decided")


class TestDataProcessor(IntegrationTestCase):
	def setUp(self):
		# Frappe 15 rolls back after the whole class, not after each test.
		for name in frappe.get_all("Data Processor", {"name": ("like", "_Test%")}, pluck="name"):
			frappe.delete_doc("Data Processor", name, force=True)

	def make(self, **values):
		return frappe.get_doc(
			{
				"doctype": "Data Processor",
				"processor_name": "_Test Payroll Bureau",
				"services": "Runs payroll",
				"purposes": [{"processing_purpose": catalogue.PAYROLL}],
				"categories": [{"category": catalogue.FINANCIAL}],
				**values,
			}
		)

	def test_gaps(self):
		doc = self.make().insert()
		self.assertEqual(doc.gaps, "No signed contract")
		self.assertFalse(doc.cross_border)

		doc.update({"contract_signed": 1, "contract_date": "2026-01-01", "clause_security": 1, "clause_breach": 1})
		doc.save()
		self.assertIn("No clause on erasing the data when the work ends", doc.gaps)
		self.assertIn("Contract not attached", doc.gaps)
		self.assertNotIn("security", doc.gaps)

	def test_dates(self):
		with self.assertRaises(frappe.ValidationError):
			self.make(contract_signed=1, contract_date="2026-06-01", contract_end_date="2026-01-01").insert()
		with self.assertRaises(frappe.ValidationError):
			self.make(status="Ended").insert()

	def test_outside_india(self):
		if not frappe.db.exists("Country", "Singapore"):
			self.skipTest("No Singapore in Country")
		self.assertTrue(self.make(data_location="Singapore").insert().cross_border)

	def test_inventory_lists_processors_and_retention(self):
		self.make().insert()
		clear_map("Salary Slip")
		frappe.get_doc(
			{
				"doctype": PERSONAL_DATA_FIELD,
				"reference_doctype": "Salary Slip",
				"fieldname": "net_pay",
				"category": catalogue.FINANCIAL,
				"data_principal_type": catalogue.EMPLOYEE,
				"processing_purpose": catalogue.PAYROLL,
				"status": "Confirmed",
			}
		).insert()
		_columns, rows, message, _chart, summary = execute({"status": "Confirmed", "reference_doctype": "Salary Slip"})
		self.assertIsNone(message)
		row = next(r for r in rows if r.name == "Salary Slip.net_pay")
		self.assertIn("_Test Payroll Bureau", row.processors)
		self.assertEqual(row.retention, "8 years, counted from when the relationship ends")
		self.assertTrue(row.sensitive)
		self.assertEqual(len(summary), 5)

		self.assertTrue(execute({"reference_doctype": "_No Such DocType"})[2])  # a message, not an error
