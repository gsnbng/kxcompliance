# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Consent given, reviewed and withdrawn through a registered Consent Manager (section 6(7) to (9),
Rule 4).

Switched on in DPDP Settings. A Consent Manager the company works with is listed under Consent
Manager, with a shared secret. Every call it makes carries three headers:

	X-Consent-Manager            its name as listed here
	X-Consent-Manager-Timestamp  the Unix time of the call
	X-Consent-Manager-Signature  hex HMAC-SHA256, keyed with the secret, of "<timestamp>.<body>"

A call more than five minutes old, or wrongly signed, is refused. The endpoints, each a POST with
a JSON body, under /api/method/kxcompliance.dpdpa.consent_manager.:

	published_notices  the notices in force and their purposes that need consent
	give_consent       {artefact_id, principal_name, principal_type, purpose, email?, given_on?,
	                    language?, given_by?, guardian_name?, guardian_verification?,
	                    guardian_verification_ref?}
	withdraw_consent   {artefact_id, reason?}
	consent_status     {artefact_id}

Each consent becomes a Consent Record (how given: Consent Manager) against the notice in force,
keeping the Consent Manager's artefact id; giving the same artefact twice returns the first. A
withdrawal made here some other way (the email link, or staff) is reported to the Consent Manager
at its address, signed the same way with X-Data-Fiduciary headers. Every call either way is
logged in Consent Manager Log."""

import hashlib
import hmac
import json
import time

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, get_datetime, now_datetime

from kxcompliance.dpdpa import notice

MANAGER = "Consent Manager"
LOG = "Consent Manager Log"
RECORD = "Consent Record"
MAX_SKEW_SECONDS = 300


def sign(secret: str, timestamp: str, body: bytes) -> str:
	return hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()


def log(manager, direction, action, outcome, artefact=None, record=None, detail=None):
	frappe.get_doc(
		{
			"doctype": LOG,
			"consent_manager": manager,
			"direction": direction,
			"action": action,
			"outcome": outcome,
			"artefact_id": artefact,
			"consent_record": record,
			"detail": (detail or "")[:1000] or None,
		}
	).insert(ignore_permissions=True)


def verify(manager_name: str | None, timestamp: str | None, signature: str | None, body: bytes) -> str:
	"""The Consent Manager a call comes from, or a PermissionError."""
	if not cint(frappe.db.get_single_value("DPDP Settings", "consent_manager_enabled")):
		raise frappe.PermissionError(_("This company does not accept consent through Consent Managers."))
	if not (manager_name and timestamp and signature):
		raise frappe.PermissionError(_("The call is not signed."))
	if frappe.db.get_value(MANAGER, manager_name, "status") != "Active":
		raise frappe.PermissionError(_("{0} is not an active Consent Manager here.").format(manager_name))
	if not timestamp.isdigit() or abs(time.time() - int(timestamp)) > MAX_SKEW_SECONDS:
		raise frappe.PermissionError(_("The call is too old or its time is wrong."))
	secret = frappe.get_doc(MANAGER, manager_name).get_password("api_secret")
	if not hmac.compare_digest(sign(secret, timestamp, body), signature.strip().lower()):
		raise frappe.PermissionError(_("The signature does not match."))
	return manager_name


def caller() -> tuple[str, dict]:
	"""Verify the current request; (Consent Manager, its JSON body)."""
	body = frappe.request.get_data() if frappe.request else b""
	headers = frappe.request.headers if frappe.request else {}
	manager = verify(
		headers.get("X-Consent-Manager"),
		headers.get("X-Consent-Manager-Timestamp"),
		headers.get("X-Consent-Manager-Signature"),
		body,
	)
	try:
		payload = json.loads(body or b"{}")
	except ValueError:
		frappe.throw(_("The body must be JSON."))
	return manager, payload if isinstance(payload, dict) else {}


# What each call does, apart from the request, so it can be tested and reused -------------------


def notices_in_force() -> list[dict]:
	Notice = frappe.qb.DocType("Privacy Notice")
	shown = (
		frappe.qb.from_(Notice)
		.select(Notice.name, Notice.data_principal_type, Notice.language, Notice.version, Notice.content_hash)
		.where(Notice.status == "Published")
		.run(as_dict=True)
	)
	result = []
	for n in shown:
		purposes = frappe.get_all(
			"Privacy Notice Purpose",
			filters={"parent": n.name, "parenttype": "Privacy Notice", "consent_needed": 1},
			fields=["processing_purpose", "data_items", "retention"],
			order_by="idx",
		)
		if not purposes:
			continue
		result.append(
			{
				"notice": n.name,
				"principal_type": n.data_principal_type,
				"language": n.language,
				"version": n.version,
				"fingerprint": n.content_hash,
				"url": notice.notice_url(n.name),
				"purposes": [
					{
						"purpose": p.processing_purpose,
						"description": frappe.db.get_value("Processing Purpose", p.processing_purpose, "description"),
						"personal_data": p.data_items,
						"kept_for": p.retention,
					}
					for p in purposes
				],
			}
		)
	return result


def existing(manager: str, artefact: str) -> str | None:
	return frappe.db.get_value(
		RECORD, {"consent_manager": manager, "consent_artefact_id": artefact, "docstatus": ("!=", 0)}
	)


def record_consent(manager: str, payload: dict) -> dict:
	artefact = (payload.get("artefact_id") or "").strip()
	if not artefact:
		frappe.throw(_("Give the consent artefact id."))
	found = existing(manager, artefact)
	if found:
		return {"consent_record": found, "status": frappe.db.get_value(RECORD, found, "status"), "repeated": True}
	principal_type = payload.get("principal_type")
	shown = payload.get("notice") or notice.current(principal_type, payload.get("language") or "en")
	if not shown:
		frappe.throw(_("No notice is in force for {0}.").format(principal_type))
	values = {
		"doctype": RECORD,
		"principal_name": (payload.get("principal_name") or "").strip()[:140],
		"email": payload.get("email"),
		"data_principal_type": principal_type,
		"privacy_notice": shown,
		"processing_purpose": payload.get("purpose"),
		"given_on": get_datetime(payload["given_on"]) if payload.get("given_on") else now_datetime(),
		"method": "Consent Manager",
		"consent_manager": manager,
		"consent_artefact_id": artefact[:140],
		"send_confirmation": 0,  # the Consent Manager confirms to the person
	}
	if payload.get("given_by") == "Parent or guardian":
		values.update(
			{
				"given_by": "Parent or guardian",
				"guardian_name": payload.get("guardian_name"),
				"guardian_verification": payload.get("guardian_verification") or "DigiLocker or other virtual token",
				"guardian_verification_ref": payload.get("guardian_verification_ref"),
			}
		)
	doc = frappe.get_doc(values)
	doc.flags.ignore_permissions = True
	doc.insert()
	doc.submit()
	return {"consent_record": doc.name, "status": "Given", "repeated": False}


def withdraw(manager: str, payload: dict) -> dict:
	artefact = (payload.get("artefact_id") or "").strip()
	name = existing(manager, artefact)
	if not name:
		frappe.throw(_("No consent with artefact {0} came from {1}.").format(artefact, manager))
	doc = frappe.get_doc(RECORD, name)
	if doc.docstatus == 1:
		doc.flags.ignore_permissions = True
		doc.flags.withdrawal = ("Consent Manager", (payload.get("reason") or "")[:500] or None)
		doc.cancel()
	return status_of(name)


def status_of(name: str) -> dict:
	values = frappe.db.get_value(RECORD, name, ["name", "status", "given_on", "withdrawn_on"], as_dict=True)
	return {
		"consent_record": values.name,
		"status": values.status,
		"given_on": str(values.given_on) if values.given_on else None,
		"withdrawn_on": str(values.withdrawn_on) if values.withdrawn_on else None,
	}


def lookup(manager: str, payload: dict) -> dict:
	name = existing(manager, (payload.get("artefact_id") or "").strip())
	if not name:
		frappe.throw(_("No consent with this artefact came from {0}.").format(manager))
	return status_of(name)


def _handle(action: str, work):
	manager, payload = caller()
	artefact = payload.get("artefact_id")
	try:
		result = work(manager, payload)
	except Exception as e:
		frappe.db.rollback()
		log(manager, "Received", action, "Refused", artefact, detail=str(e))
		frappe.db.commit()
		raise
	record = result.get("consent_record") if isinstance(result, dict) else None
	log(manager, "Received", action, "Done", artefact, record)
	return result


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=600, seconds=60 * 60)
def published_notices():
	return _handle("published_notices", lambda manager, payload: {"notices": notices_in_force()})


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=600, seconds=60 * 60)
def give_consent():
	return _handle("give_consent", record_consent)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=600, seconds=60 * 60)
def withdraw_consent():
	return _handle("withdraw_consent", withdraw)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=600, seconds=60 * 60)
def consent_status():
	return _handle("consent_status", lookup)


# Telling the Consent Manager -------------------------------------------------------------------


def on_withdrawal(consent):
	"""A consent given through a Consent Manager was withdrawn here: tell it, once this commits."""
	method = (consent.flags.withdrawal or (None,))[0]
	if consent.consent_manager and method != "Consent Manager":
		frappe.enqueue(
			"kxcompliance.dpdpa.consent_manager.send_withdrawal",
			queue="short",
			enqueue_after_commit=True,
			consent=consent.name,
		)


def send_withdrawal(consent: str):
	import requests

	doc = frappe.get_doc(RECORD, consent)
	manager = frappe.get_doc(MANAGER, doc.consent_manager)
	if not manager.api_url:
		log(manager.name, "Sent", "consent_withdrawn", "Failed", doc.consent_artefact_id, doc.name, "No address to send to.")
		return
	fiduciary = notice.contact().fiduciary
	body = json.dumps(
		{
			"artefact_id": doc.consent_artefact_id,
			"withdrawn_on": str(doc.withdrawn_on),
			"how": doc.withdrawal_method,
			"fiduciary": fiduciary,
		}
	).encode()
	timestamp = str(int(time.time()))
	headers = {
		"Content-Type": "application/json",
		"X-Data-Fiduciary": fiduciary,
		"X-Data-Fiduciary-Timestamp": timestamp,
		"X-Data-Fiduciary-Signature": sign(manager.get_password("api_secret"), timestamp, body),
	}
	try:
		response = requests.post(
			manager.api_url.rstrip("/") + "/consent-withdrawn", data=body, headers=headers, timeout=20
		)
		outcome, detail = ("Done" if response.ok else "Failed"), f"HTTP {response.status_code}"
	except requests.RequestException as e:
		outcome, detail = "Failed", str(e)
	log(manager.name, "Sent", "consent_withdrawn", outcome, doc.consent_artefact_id, doc.name, detail)
