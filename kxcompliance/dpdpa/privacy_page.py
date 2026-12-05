# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The public privacy page (/privacy): anyone may ask about their data without a login.

They first prove they hold an email address: a six-digit code is emailed to it, valid for the
minutes DPDP Settings allows, with five tries. A correct code opens a session of half an hour in
which they can make requests and see their status. The page never shows personal data: answers go
only to the verified email. Codes and sessions are kept hashed, in the cache, never in the
database; asking for a code gives the same reply whether or not the address is known."""

import hashlib
import hmac
import secrets
import time

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, escape_html, now_datetime, validate_email_address

from kxcompliance.dpdpa import notice

REQUEST = "Privacy Request"
REQUEST_TYPES = ("See my data", "Correct my data", "Erase my data", "Grievance", "Nominate someone")
DETAILS_MAX = 2000
MAX_TRIES = 5
SESSION_SECONDS = 30 * 60


def _digest(*parts: str) -> str:
	return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


def _new_code() -> str:
	return f"{secrets.randbelow(10**6):06d}"


def _clean_email(email: str) -> str:
	email = (email or "").strip().lower()
	if not validate_email_address(email):
		frappe.throw(_("Enter a valid email address."))
	return email


def check_enabled():
	if not cint(frappe.db.get_single_value("DPDP Settings", "privacy_page_enabled")):
		frappe.throw(_("The privacy page is not open. Write to us instead."), frappe.PermissionError)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60 * 60)
def request_code(email: str) -> str:
	check_enabled()
	email = _clean_email(email)
	code = _new_code()
	minutes = cint(frappe.db.get_single_value("DPDP Settings", "code_valid_minutes")) or 10
	frappe.cache.set_value(
		f"dpdpa:code:{_digest(email)}",
		{"hash": _digest(email, code), "tries": 0, "expires": time.time() + minutes * 60},
		expires_in_sec=minutes * 60,
	)
	fiduciary = notice.contact().fiduciary
	frappe.sendmail(
		recipients=[email],
		subject=_("Your code for the {0} privacy page").format(fiduciary),
		message="<p>"
		+ escape_html(_("Your code is {0}. It is valid for {1} minutes.").format(code, minutes))
		+ "</p><p>"
		+ escape_html(_("If you did not ask for it, ignore this email."))
		+ "</p>",
		now=True,
	)
	return _("If the address is right, a code is on its way. It is valid for {0} minutes.").format(minutes)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def verify_code(email: str, code: str) -> str:
	check_enabled()
	email = _clean_email(email)
	key = f"dpdpa:code:{_digest(email)}"
	stored = frappe.cache.get_value(key)
	left = int(stored["expires"] - time.time()) if stored else 0
	if left <= 0:
		frappe.throw(_("The code has expired. Ask for a new one."))
	if not hmac.compare_digest(stored["hash"], _digest(email, (code or "").strip())):
		stored["tries"] += 1
		if stored["tries"] >= MAX_TRIES:
			frappe.cache.delete_value(key)
			frappe.throw(_("Too many wrong codes. Ask for a new one."))
		frappe.cache.set_value(key, stored, expires_in_sec=left)  # the code keeps its own expiry
		frappe.throw(_("That code is not right."))
	frappe.cache.delete_value(key)
	token = secrets.token_urlsafe(32)
	frappe.cache.set_value(
		f"dpdpa:session:{_digest(token)}",
		{"email": email, "verified_on": str(now_datetime())},
		expires_in_sec=SESSION_SECONDS,
	)
	return token


def _session(token: str) -> dict:
	check_enabled()
	session = token and frappe.cache.get_value(f"dpdpa:session:{_digest(token)}")
	if not session:
		frappe.throw(_("Your session has ended. Verify your email again."), frappe.PermissionError)
	return session


@frappe.whitelist(allow_guest=True, methods=["POST"])
def my_requests(token: str) -> list[dict]:
	email = _session(token)["email"]
	return frappe.get_all(
		REQUEST,
		filters={"requester_email": email},
		fields=["name", "request_type", "status", "received_on", "due_by", "closed_on"],
		order_by="received_on desc",
		limit=50,
	)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=60 * 60)
def submit_request(
	token: str,
	request_type: str,
	details: str,
	full_name: str,
	nominee_name: str | None = None,
	nominee_email: str | None = None,
	nominee_relation: str | None = None,
) -> dict:
	session = _session(token)
	if request_type not in REQUEST_TYPES:
		frappe.throw(_("{0} is not a kind of privacy request.").format(request_type))
	details = (details or "").strip()
	full_name = (full_name or "").strip()
	if not details:
		frappe.throw(_("Say what you are asking for."))
	if len(details) > DETAILS_MAX:
		frappe.throw(_("Keep the details under {0} characters.").format(DETAILS_MAX))
	if not full_name:
		frappe.throw(_("Enter your name."))
	if request_type == "Nominate someone":
		nominee_email = _clean_email(nominee_email)
	request = frappe.get_doc(
		{
			"doctype": REQUEST,
			"source": "Privacy page",
			"requester_email": session["email"],
			"requester_name": full_name[:140],
			"verified_on": session["verified_on"],
			"request_type": request_type,
			"details": details,
			"nominee_name": (nominee_name or "").strip()[:140] or None,
			"nominee_email": nominee_email if request_type == "Nominate someone" else None,
			"nominee_relation": (nominee_relation or "").strip()[:140] or None,
		}
	)
	# A guest may make a request about themselves; only staff read or answer them.
	request.insert(ignore_permissions=True)
	return {"name": request.name, "due_by": str(request.due_by)}
