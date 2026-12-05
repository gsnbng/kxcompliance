# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import add_to_date, now_datetime

from kxcompliance.dpdpa import catalogue, consent, notice
from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER
from kxcompliance.testing import IntegrationTestCase, as_user

PURPOSE = "_Test Newsletter"
LEAD = catalogue.LEAD


def make_purpose(status="Approved", ground="Consent (s.6)"):
	frappe.delete_doc_if_exists("Processing Purpose", PURPOSE, force=True)
	doc = frappe.get_doc(
		{
			"doctype": "Processing Purpose",
			"purpose_name": PURPOSE,
			"lawful_ground": ground,
			"description": "Sending product news.",
			"data_principals": [{"data_principal_type": LEAD}],
			"retention_period": 2,
			"retention_from": "Last activity",
		}
	).insert()
	if status == "Approved":
		doc.status = "Approved"
		doc.save()
	# The data map says what the purpose uses.
	frappe.db.set_value(
		"Personal Data Field",
		"Lead.email_id",
		{"status": "Confirmed", "processing_purpose": PURPOSE, "data_principal_type": LEAD, "field_missing": 0},
	)
	return doc


def make_notice(publish=True):
	doc = frappe.get_doc(
		{
			"doctype": "Privacy Notice",
			"data_principal_type": LEAD,
			"language": "en",
			"purposes": [{"processing_purpose": PURPOSE}],
		}
	).insert()
	doc.write_notice()
	if publish:
		doc.publish()
	return doc


def make_consent(privacy_notice, **values):
	return frappe.get_doc(
		{
			"doctype": "Consent Record",
			"principal_name": "Asha Rao",
			"email": "asha@example.com",
			"data_principal_type": LEAD,
			"privacy_notice": privacy_notice,
			"processing_purpose": PURPOSE,
			"method": "Online form",
			**values,
		}
	)


SETTINGS = "DPDP Settings"


def keep_settings(case):
	"""Put DPDP Settings back after each test, and drop the cached copy: the cache is not rolled back."""
	saved = frappe.db.get_singles_dict(SETTINGS, cast=False)

	def restore():
		frappe.db.set_single_value(SETTINGS, {k: v for k, v in saved.items() if k not in ("name", "doctype")})
		frappe.clear_document_cache(SETTINGS, SETTINGS)

	case.addCleanup(restore)


class ConsentTestCase(IntegrationTestCase):
	def setUp(self):
		keep_settings(self)
		# Frappe 15 rolls back after the whole class, not after each test.
		frappe.db.set_single_value("DPDP Settings", "contact_email", "privacy@example.com")
		frappe.clear_document_cache("DPDP Settings", "DPDP Settings")
		for name in frappe.get_all("Privacy Notice", {"data_principal_type": LEAD}, pluck="name"):
			frappe.db.delete("Consent Record", {"privacy_notice": name})
			frappe.db.delete("Notice Campaign", {"privacy_notice": name})
			frappe.delete_doc("Privacy Notice", name, force=True, ignore_permissions=True)
		make_purpose()


class TestPrivacyNotice(ConsentTestCase):
	def test_written_from_the_map(self):
		doc = make_notice(publish=False)
		self.assertEqual(doc.purposes[0].data_items, "Contact Details: Email")
		self.assertTrue(doc.purposes[0].consent_needed)
		for words in (PURPOSE, "Contact Details: Email", "2 years", "privacy@example.com", "Data Protection Board"):
			self.assertIn(words, doc.notice_text)

	def test_published_words_are_fixed(self):
		doc = make_notice()
		self.assertEqual((doc.status, doc.version), ("Published", 1))
		self.assertEqual(doc.content_hash, notice.fingerprint(doc.notice_text))
		doc.notice_text += "<p>Changed</p>"
		with self.assertRaises(frappe.ValidationError):
			doc.save()

	def test_a_new_version_supersedes(self):
		first = make_notice()
		second = frappe.get_doc("Privacy Notice", first.new_version())
		self.assertEqual((second.status, second.version, second.previous_version), ("Draft", 2, first.name))
		second.publish()
		self.assertEqual(frappe.db.get_value("Privacy Notice", first.name, "status"), "Superseded")
		self.assertEqual(notice.current(LEAD), second.name)

	def test_unapproved_purpose_blocks_publishing(self):
		make_purpose(status="Draft")
		doc = make_notice(publish=False)
		with self.assertRaises(frappe.ValidationError) as caught:
			doc.publish()
		self.assertIn("not approved", str(caught.exception))

	def test_purpose_must_cover_the_audience(self):
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{
					"doctype": "Privacy Notice",
					"data_principal_type": catalogue.EMPLOYEE,
					"purposes": [{"processing_purpose": PURPOSE}],
				}
			).insert()

	def test_public_page_shows_only_published(self):
		from kxcompliance.www import privacy_notice

		draft = make_notice(publish=False)
		frappe.form_dict.name = draft.name
		with self.assertRaises(frappe.DoesNotExistError):
			privacy_notice.get_context(frappe._dict())
		draft.publish()
		context = frappe._dict()
		privacy_notice.get_context(context)
		self.assertEqual(context.notice.content_hash, draft.content_hash)


class TestConsentRecord(ConsentTestCase):
	def test_given_confirmed_and_withdrawn_by_link(self):
		shown = make_notice()
		doc = make_consent(shown.name).insert()
		doc.submit()
		self.assertEqual((doc.status, doc.notice_hash), ("Given", shown.content_hash))
		self.assertTrue(
			frappe.db.exists("Email Queue", {"reference_doctype": "Consent Record", "reference_name": doc.name})
		)
		self.assertTrue(frappe.db.get_value("Consent Record", doc.name, "withdraw_key_hash"))

		key = consent.new_withdraw_key(doc)  # the key itself is only ever in the email
		from kxcompliance.www import privacy_withdraw

		frappe.form_dict.key = key
		context = frappe._dict()
		privacy_withdraw.get_context(context)
		self.assertEqual(context.consent["purpose"], PURPOSE)

		with as_user("Guest"):
			consent.withdraw_by_key(key)
		doc.reload()
		self.assertEqual((doc.docstatus, doc.status, doc.withdrawal_method), (2, "Withdrawn", "Email link"))
		self.assertTrue(doc.withdrawn_on)
		self.assertFalse(doc.withdraw_key_hash)
		with as_user("Guest"), self.assertRaises(frappe.ValidationError):
			consent.withdraw_by_key(key)

	def test_withdrawal_tells_the_dpo(self):
		dpo = "_test_dpo@example.com"
		if not frappe.db.exists("User", dpo):
			frappe.get_doc({"doctype": "User", "email": dpo, "first_name": "Test DPO", "send_welcome_email": 0}).insert()
		frappe.get_doc("User", dpo).add_roles(DATA_PROTECTION_OFFICER)
		frappe.delete_doc_if_exists("Data Processor", "_Test Mailer", force=True)
		frappe.get_doc(
			{
				"doctype": "Data Processor",
				"processor_name": "_Test Mailer",
				"services": "Sends newsletters",
				"purposes": [{"processing_purpose": PURPOSE}],
				"categories": [{"category": catalogue.CONTACT}],
			}
		).insert()
		doc = make_consent(make_notice().name, send_confirmation=0).insert()
		doc.submit()
		doc.withdraw("Written request", "No longer interested")
		self.assertEqual(frappe.db.get_value("Consent Record", doc.name, "withdrawal_reason"), "No longer interested")
		task = frappe.db.get_value(
			"ToDo",
			{"reference_type": "Consent Record", "reference_name": doc.name, "allocated_to": dpo},
			"description",
		)
		self.assertIn("_Test Mailer", task)

	def test_only_against_the_notice_in_force(self):
		draft = make_notice(publish=False)
		with self.assertRaises(frappe.ValidationError):
			make_consent(draft.name).insert()

	def test_only_for_consent_purposes(self):
		shown = make_notice()
		frappe.db.set_value("Processing Purpose", PURPOSE, "lawful_ground", "Employment (s.7(i))")
		with self.assertRaises(frappe.ValidationError):
			make_consent(shown.name).insert()

	def test_how_it_was_given(self):
		shown = make_notice()
		with self.assertRaises(frappe.ValidationError):
			make_consent(shown.name, method="Signed paper form").insert()
		with self.assertRaises(frappe.ValidationError):
			make_consent(shown.name, given_on=add_to_date(now_datetime(), days=1)).insert()
		with self.assertRaises(frappe.ValidationError):
			make_consent(shown.name, given_by="Parent or guardian").insert()


class TestNoticeCampaign(ConsentTestCase):
	def test_prepare_lists_each_address_once(self):
		shown = make_notice()
		campaign = frappe.get_doc(
			{
				"doctype": "Notice Campaign",
				"campaign_name": "_Test Leads",
				"privacy_notice": shown.name,
				"source_doctype": "Lead",
			}
		).insert()
		with self.assertRaises(frappe.ValidationError):
			campaign.send()  # not prepared

		people = campaign.prepare()
		Lead = frappe.qb.DocType("Lead")
		addresses = {(e or "").strip().lower() for e in frappe.qb.from_(Lead).select(Lead.email_id).run(pluck=True)}
		self.assertEqual(campaign.recipients - campaign.no_email, len(addresses - {""}))
		self.assertEqual((people, campaign.status), (campaign.recipients, "Ready"))
		version = frappe.db.get_value("Notice Delivery", {"notice_campaign": campaign.name}, "notice_version")
		self.assertEqual(version, shown.version)

		campaign.created_before = "2000-01-01"
		campaign.save()
		self.assertEqual(campaign.prepare(), 0)

	def test_needs_a_published_notice(self):
		draft = make_notice(publish=False)
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{
					"doctype": "Notice Campaign",
					"campaign_name": "_Test Draft",
					"privacy_notice": draft.name,
					"source_doctype": "Lead",
				}
			).insert()
