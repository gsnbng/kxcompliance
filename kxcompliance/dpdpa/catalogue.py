# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The starting entries of the data map: categories of personal data, the kinds of people the
company holds data about, and its processing purposes.

They are proposals. The Data Protection Officer reviews and approves each purpose, and may change
any of them; seed adds only what is missing, so later runs never undo those changes."""

import frappe

IDENTITY = "Name and Identity"
CONTACT = "Contact Details"
GOVERNMENT_ID = "Government Identifier"
FINANCIAL = "Financial"
LOCATION = "Location"
HEALTH = "Health"
FAMILY = "Family and Dependents"
ONLINE = "Online Identifier"

# (category, sensitive, on erasure by default, what it covers)
CATEGORIES = (
	(IDENTITY, 0, "Anonymise", "Names, photo, date of birth, gender, marital status, nationality"),
	(CONTACT, 0, "Blank", "Email, phone, postal address"),
	(GOVERNMENT_ID, 1, "Blank", "PAN, Aadhaar, passport, voter ID, driving licence, UAN, PF and ESI numbers"),
	(FINANCIAL, 1, "Blank", "Bank account, IFSC, UPI, salary and pay"),
	(LOCATION, 1, "Blank", "GPS coordinates captured at check-in"),
	(HEALTH, 1, "Blank", "Blood group, medical details, health insurance, disability"),
	(FAMILY, 1, "Blank", "Spouse, children, dependents, parents, emergency contacts"),
	(ONLINE, 0, "Blank", "IP address, device and attendance-machine IDs"),
)

EMPLOYEE = "Employee"
FAMILY_MEMBER = "Employee's Family Member"
APPLICANT = "Job Applicant"
CUSTOMER = "Customer"
SUPPLIER_CONTACT = "Supplier Contact"
LEAD = "Lead"
APP_USER = "App User"

# (data principal type, may include children, who they are)
PRINCIPAL_TYPES = (
	(EMPLOYEE, 0, "Current and former employees"),
	(FAMILY_MEMBER, 1, "Employees' spouses, children, parents and emergency contacts"),
	(APPLICANT, 0, "People who applied for a job"),
	(CUSTOMER, 0, "Customers who are individuals, and customers' contact persons"),
	(SUPPLIER_CONTACT, 0, "Suppliers who are individuals, and suppliers' contact persons"),
	(LEAD, 0, "Enquiries and prospects not yet customers"),
	(APP_USER, 0, "Anyone with a login to the ERP or the compliance app"),
)

HR = "Employment and HR administration"
PAYROLL = "Payroll and statutory deductions"
OUTSTATION = "Location on outstation duty"
FAMILY_BENEFITS = "Employee family and benefits"
RECRUITMENT = "Recruitment"
SALES = "Sales, delivery and invoicing"
MARKETING = "Sales enquiries and marketing"
PURCHASE = "Purchasing and supplier payments"
ACCOUNTS = "Accounting and statutory filings"
SIGN_IN = "App sign-in and security"
SUPPORT = "Customer support and warranty"

BOOKS = "Companies Act 2013 s.128(5): books of account and vouchers for 8 years"
GST = "CGST Act 2017 s.36: GST records for 72 months after the annual return is due"

# (purpose, lawful ground, whose data, what it is for, years kept or None, counted from, why)
PURPOSES = (
	(
		HR,
		"Employment (s.7(i))",
		(EMPLOYEE,),
		"Managing employment: joining, attendance, leave, appraisal, transfers and exit.",
		8,
		"When the relationship ends",
		BOOKS + "; labour law registers",
	),
	(
		PAYROLL,
		"Employment (s.7(i))",
		(EMPLOYEE,),
		"Paying salaries and making the deductions and filings the law requires: income tax, PF, ESI.",
		8,
		"When the relationship ends",
		BOOKS + "; Income Tax Act, EPF and ESI records",
	),
	(
		OUTSTATION,
		"Employment (s.7(i))",
		(EMPLOYEE,),
		"Recording where an employee is when they check in while on outstation duty. Location is "
		"taken only at check-in, not tracked continuously.",
		None,
		"When collected",
		"Not yet decided by management",
	),
	(
		FAMILY_BENEFITS,
		"Consent of parent or guardian (s.9)",
		(FAMILY_MEMBER,),
		"Recording employees' family members, including children's names and ages, for benefits, "
		"insurance and emergencies.",
		1,
		"When the relationship ends",
		"No law requires it to be kept once the benefit ends",
	),
	(
		RECRUITMENT,
		"Consent (s.6)",
		(APPLICANT,),
		"Assessing job applications and keeping in touch about openings.",
		1,
		"Last activity",
		"Business need; no law requires it",
	),
	(
		SALES,
		"Voluntarily provided for a specified purpose (s.7(a))",
		(CUSTOMER,),
		"Quoting, selling, delivering and invoicing products to customers.",
		8,
		"When collected",
		BOOKS + "; " + GST,
	),
	(
		MARKETING,
		"Consent (s.6)",
		(LEAD,),
		"Answering enquiries and telling prospects about products.",
		2,
		"Last activity",
		"Business need; no law requires it",
	),
	(
		PURCHASE,
		"Voluntarily provided for a specified purpose (s.7(a))",
		(SUPPLIER_CONTACT,),
		"Buying from suppliers and paying them.",
		8,
		"When collected",
		BOOKS + "; " + GST,
	),
	(
		ACCOUNTS,
		"Legal obligation to disclose to the State (s.7(d))",
		(CUSTOMER, SUPPLIER_CONTACT, EMPLOYEE),
		"Keeping accounts and filing GST, TDS and other returns that report PAN and payments to the government.",
		8,
		"When collected",
		BOOKS + "; Income Tax Act s.44AA",
	),
	(
		SIGN_IN,
		"Voluntarily provided for a specified purpose (s.7(a))",
		(APP_USER,),
		"Giving people a login, keeping their sessions secure and logging access.",
		1,
		"Last activity",
		"DPDP Rules 2025, Rule 6: logs kept for at least one year",
	),
	(
		SUPPORT,
		"Voluntarily provided for a specified purpose (s.7(a))",
		(CUSTOMER,),
		"Handling customers' service requests, warranty claims and maintenance visits.",
		3,
		"Last activity",
		"Business need; warranty period",
	),
)

# What a DocType's module suggests about its personal data: (purpose, whose data).
MODULE_PURPOSES = {
	"HR": (HR, EMPLOYEE),
	"Employee Career": (HR, EMPLOYEE),
	"Employee Org Chart": (HR, EMPLOYEE),
	"Balance Score Card": (HR, EMPLOYEE),
	"Personnel": (HR, EMPLOYEE),
	"Canteen Deduction": (PAYROLL, EMPLOYEE),
	"Payroll": (PAYROLL, EMPLOYEE),
	"Selling": (SALES, CUSTOMER),
	"CRM": (MARKETING, LEAD),
	"Buying": (PURCHASE, SUPPLIER_CONTACT),
	"Accounts": (ACCOUNTS, None),
	"Regional": (ACCOUNTS, None),
	"Core": (SIGN_IN, APP_USER),
	"Support": (SUPPORT, CUSTOMER),
	"Maintenance": (SUPPORT, CUSTOMER),
}

# DocTypes whose purpose differs from their module's. Employee and its tables sit in Setup on v15.
DOCTYPE_PURPOSES = {
	"Employee": (HR, EMPLOYEE),
	"Employee Education": (HR, EMPLOYEE),
	"Employee External Work History": (HR, EMPLOYEE),
	"Employee Internal Work History": (HR, EMPLOYEE),
	"Job Applicant": (RECRUITMENT, APPLICANT),
	"Job Offer": (RECRUITMENT, APPLICANT),
	"Interview": (RECRUITMENT, APPLICANT),
	"Interview Feedback": (RECRUITMENT, APPLICANT),
	"Appointment Letter": (RECRUITMENT, APPLICANT),
	"Employee Referral": (RECRUITMENT, APPLICANT),
	"Family Member": (FAMILY_BENEFITS, FAMILY_MEMBER),
	"Customer": (SALES, CUSTOMER),
	"Supplier": (PURCHASE, SUPPLIER_CONTACT),
	"Lead": (MARKETING, LEAD),
	"Prospect": (MARKETING, LEAD),
}


def suggest(doctype: str, module: str, category: str | None) -> tuple[str | None, str | None]:
	"""The purpose and data principal a field probably serves, judged from where it is."""
	purpose, principal = DOCTYPE_PURPOSES.get(doctype) or MODULE_PURPOSES.get(module) or (None, None)
	if principal == EMPLOYEE and category == LOCATION:
		return OUTSTATION, EMPLOYEE
	if principal == EMPLOYEE and category == FAMILY:
		return FAMILY_BENEFITS, FAMILY_MEMBER
	return purpose, principal


def seed():
	"""Add the entries above that a site does not have yet."""
	for name, sensitive, erasure, description in CATEGORIES:
		_insert(
			"Personal Data Category",
			name,
			category_name=name,
			sensitive=sensitive,
			default_erasure_action=erasure,
			description=description,
		)
	for name, children, description in PRINCIPAL_TYPES:
		_insert(
			"Data Principal Type",
			name,
			principal_type=name,
			may_include_children=children,
			description=description,
		)
	for name, ground, principals, description, years, counted_from, basis in PURPOSES:
		_insert(
			"Processing Purpose",
			name,
			purpose_name=name,
			lawful_ground=ground,
			description=description,
			data_principals=[{"data_principal_type": p} for p in principals],
			retention_period=years,
			retention_unit="Years",
			retention_from=counted_from,
			retention_basis=basis,
		)


def _insert(doctype: str, name: str, **values):
	if not frappe.db.exists(doctype, name):
		frappe.get_doc({"doctype": doctype, **values}).insert(ignore_permissions=True)
