# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""Erasing personal data when it is no longer needed (section 8(7), Rule 8), or when the person asks.

Nothing is erased by itself. The daily run looks, for each enabled Retention Rule, for records
whose confirmed personal-data fields have outlived their purpose's retention period, and proposes
them in an Erasure Batch for the Data Protection Officer. The DPO sends each person a notice, and
once the notice period has passed (DPDP Settings, at least 48 hours) erases the batch. A person
who has come back since the notice, so that their record changed, is kept.

Erasing follows the data map: each field is blanked or anonymised as its entry says. Fields marked
"Keep (required by law)", and fields whose purpose is not approved or has no retention period, are
never touched by the retention run. The record's change history (Version) is deleted too, as it
holds the old values, and files in erased attachment fields are deleted. The DPO is given a task
to have the processors serving those purposes erase their copies. Each record erased is logged as
an Erasure Item, with the fields erased but never their values."""

import hashlib

import frappe
from frappe import _
from frappe.query_builder.functions import Count
from frappe.utils import (
	add_days,
	add_months,
	add_to_date,
	cint,
	escape_html,
	format_datetime,
	get_datetime,
	getdate,
	now_datetime,
	today,
)
from frappe.utils.user import get_users_with_role

from kxcompliance.dpdpa import notice
from kxcompliance.dpdpa.setup import DATA_PROTECTION_OFFICER

BATCH = "Erasure Batch"
ITEM = "Erasure Item"
RULE = "Retention Rule"
ERASABLE = ("Blank", "Anonymise")
OPEN_ITEMS = ("Pending", "Notified")
STANDARD_DATES = ("creation", "modified")
ERASERS = ("System Manager", DATA_PROTECTION_OFFICER)
# Kinds of field that cannot hold a placeholder text: they are emptied instead.
NO_PLACEHOLDER = {"Date", "Datetime", "Time", "Select", "Attach", "Attach Image", "Geolocation", "Phone", "Link"}
NUMBER_TYPES = {"Int", "Float", "Currency", "Percent", "Check"}
CANNOT_ERASE = object()  # a mandatory field that can be neither emptied nor given a placeholder

# Rules the DPO can switch on: (record type, counted from, only when field, has value)
STARTING_RULES = (
	("Lead", "modified", None, None),
	("Job Applicant", "modified", None, None),
	("Employee", "relieving_date", "status", "Left"),
	("Employee Checkin", "time", None, None),
)


def check_eraser():
	# Checked here, not with frappe.only_for, which lets everyone through in tests.
	if set(ERASERS).isdisjoint(frappe.get_roles()):
		raise frappe.PermissionError(_("Only the Data Protection Officer can erase personal data."))


def seed_rules():
	"""The starting rules, switched off, for the DPO to review and switch on."""
	for doctype, starts_from, field, value in STARTING_RULES:
		if frappe.db.exists(RULE, doctype) or not frappe.db.exists("DocType", doctype):
			continue
		if starts_from not in STANDARD_DATES and not frappe.get_meta(doctype).get_field(starts_from):
			continue
		frappe.get_doc(
			{
				"doctype": RULE,
				"reference_doctype": doctype,
				"enabled": 0,
				"starts_from": starts_from,
				"only_when_field": field,
				"only_when_value": value,
			}
		).insert(ignore_permissions=True)


# What may be erased ------------------------------------------------------------------------------


def erasable_fields(doctype: str, retention: bool = True) -> list[frappe._dict]:
	"""The confirmed fields of a record type and its tables that may be erased. For the retention
	run, only those whose purpose is approved and has a retention period, with that period."""
	meta = frappe.get_meta(doctype)
	targets = [(doctype, None)] + [(t.options, t.fieldname) for t in meta.get_table_fields()]
	Field = frappe.qb.DocType("Personal Data Field")
	Purpose = frappe.qb.DocType("Processing Purpose")
	found = []
	for target, parentfield in targets:
		rows = (
			frappe.qb.from_(Field)
			.left_join(Purpose)
			.on(Purpose.name == Field.processing_purpose)
			.select(
				Field.fieldname,
				Field.erasure_action,
				Field.processing_purpose,
				Purpose.status,
				Purpose.retention_period,
				Purpose.retention_unit,
			)
			.where(
				(Field.reference_doctype == target)
				& (Field.status == "Confirmed")
				& (Field.field_missing == 0)
				& Field.erasure_action.isin(ERASABLE)
			)
			.run(as_dict=True)
		)
		target_meta = frappe.get_meta(target)
		for row in rows:
			if not target_meta.get_field(row.fieldname):
				continue
			if retention and (row.status != "Approved" or cint(row.retention_period) <= 0):
				continue
			found.append(
				frappe._dict(
					doctype=target,
					parentfield=parentfield,
					fieldname=row.fieldname,
					action=row.erasure_action,
					purpose=row.processing_purpose,
					period=cint(row.retention_period),
					unit=row.retention_unit or "Years",
				)
			)
	return found


def cutoff(period: int, unit: str):
	"""Records counted from on or before this date have outlived the period."""
	if unit == "Days":
		return getdate(add_days(today(), -period))
	return getdate(add_months(today(), -(period * 12 if unit == "Years" else period)))


def has_value(doctype: str, name: str, field) -> bool:
	if not field.parentfield:
		return frappe.db.get_value(doctype, name, field.fieldname) not in (None, "", 0)
	table = frappe.qb.DocType(field.doctype)
	column = table[field.fieldname]
	return bool(
		frappe.qb.from_(table)
		.select(table.name)
		.where(
			(table.parent == name)
			& (table.parenttype == doctype)
			& (table.parentfield == field.parentfield)
			& column.isnotnull()
			& (column != "")
		)
		.limit(1)
		.run()
	)


def field_lines(fields) -> str:
	return "\n".join(f"{f.parentfield + '.' if f.parentfield else ''}{f.fieldname}: {f.action}" for f in fields)


def parse_lines(text: str):
	for line in (text or "").splitlines():
		where, _sep, action = line.partition(": ")
		parentfield, _dot, fieldname = where.rpartition(".")
		yield (parentfield or None), fieldname, action.strip()


def contact_fields(rule) -> tuple[tuple[str, ...], str | None]:
	from kxcompliance.dpdpa.doctype.notice_campaign.notice_campaign import SOURCES

	emails, name_field = SOURCES.get(rule.reference_doctype, ((), None))
	if rule.email_field:
		emails = (rule.email_field,)
	return emails, rule.name_field or name_field


def person_of(doctype: str, name: str, emails, name_field) -> tuple[str | None, str]:
	meta = frappe.get_meta(doctype)
	wanted = [f for f in (*emails, name_field) if f and meta.get_field(f)]
	values = frappe.db.get_value(doctype, name, wanted, as_dict=True) if wanted else {}
	email = next((values.get(f) for f in emails if values.get(f)), None)
	return email, (values.get(name_field) if name_field else None) or name


def open_items(doctype: str) -> set[str]:
	Item = frappe.qb.DocType(ITEM)
	return set(
		frappe.qb.from_(Item)
		.select(Item.reference_name)
		.where((Item.reference_doctype == doctype) & Item.status.isin(OPEN_ITEMS))
		.run(pluck=True)
	)


def make_batch(items, **values) -> str:
	"""items: (record type, record, person, email, fields)."""
	batch = frappe.get_doc({"doctype": BATCH, "status": "Proposed", **values}).insert(ignore_permissions=True)
	for doctype, name, person, email, fields in items:
		frappe.get_doc(
			{
				"doctype": ITEM,
				"erasure_batch": batch.name,
				"status": "Pending",
				"reference_doctype": doctype,
				"reference_name": name,
				"recipient_name": person,
				"email": email,
				"fields_to_erase": field_lines(fields),
			}
		).insert(ignore_permissions=True)
	count(batch.name)
	return batch.name


# The retention run -------------------------------------------------------------------------------


def propose(rule_name: str) -> str | None:
	"""A batch of the records of a rule whose retention has ended; None if there are none."""
	rule = frappe.get_doc(RULE, rule_name)
	rule.db_set("last_run", now_datetime(), update_modified=False)
	fields = erasable_fields(rule.reference_doctype)
	if not fields:
		return None
	size = cint(rule.batch_size) or 200
	table = frappe.qb.DocType(rule.reference_doctype)
	start = table[rule.starts_from]
	query = (
		frappe.qb.from_(table)
		.select(table.name, start)
		.where(start.isnotnull() & (start <= max(cutoff(f.period, f.unit) for f in fields)))
		.orderby(start)
		.limit(size * 5)
	)
	if rule.only_when_field:
		query = query.where(table[rule.only_when_field] == rule.only_when_value)

	waiting = open_items(rule.reference_doctype)
	emails, name_field = contact_fields(rule)
	items = []
	for name, started in query.run():
		if name in waiting:
			continue
		due = [
			f
			for f in fields
			if getdate(started) <= cutoff(f.period, f.unit) and has_value(rule.reference_doctype, name, f)
		]
		if not due:
			continue
		email, person = person_of(rule.reference_doctype, name, emails, name_field)
		items.append((rule.reference_doctype, name, person, email, due))
		if len(items) >= size:
			break
	if not items:
		return None
	return make_batch(items, source="Retention ended", retention_rule=rule.name)


def run_daily():
	for rule in frappe.get_all(RULE, {"enabled": 1}, pluck="name"):
		try:
			batch = propose(rule)
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"Retention run failed for {rule}")
			continue
		if batch:
			tell_dpo(
				batch,
				_("Erasure batch {0}: {1} {2} records have outlived their retention. Review it and send the notices.").format(
					batch, frappe.db.get_value(BATCH, batch, "records"), rule
				),
			)
		frappe.db.commit()


def tell_dpo(batch: str, subject: str):
	from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification

	users = get_users_with_role(DATA_PROTECTION_OFFICER) or get_users_with_role("System Manager")
	if users:
		enqueue_create_notification(
			users, {"type": "Alert", "document_type": BATCH, "document_name": batch, "subject": subject}
		)


# When the person asks ----------------------------------------------------------------------------


@frappe.whitelist()
def prepare_for_request(name: str) -> str:
	"""A batch erasing what may be erased from every record of the person who asked: no notice
	period, as they asked. "Keep (required by law)" fields stay."""
	check_eraser()
	request = frappe.get_doc("Privacy Request", name)
	if request.request_type != "Erase my data":
		frappe.throw(_("{0} is not a request to erase data.").format(name))
	if not request.data_principal:
		frappe.throw(_("Link the person first."))
	open_batch = frappe.db.get_value(BATCH, {"privacy_request": name, "status": "Proposed"})
	if open_batch:
		return open_batch
	person = frappe.get_doc("Data Principal", request.data_principal)
	items = []
	for row in person.records:
		if not frappe.db.exists(row.reference_doctype, row.reference_name):
			continue
		fields = [
			f
			for f in erasable_fields(row.reference_doctype, retention=False)
			if has_value(row.reference_doctype, row.reference_name, f)
		]
		if fields:
			items.append((row.reference_doctype, row.reference_name, person.full_name, person.email, fields))
	if not items:
		frappe.throw(_("Nothing in the data map may be erased from {0}'s records.").format(person.full_name))
	return make_batch(items, source="Person asked", privacy_request=name, erase_after=now_datetime())


# Notices -----------------------------------------------------------------------------------------


def send_notices(batch_name: str) -> int:
	check_eraser()
	batch = frappe.get_doc(BATCH, batch_name)
	if batch.status != "Proposed" or batch.source != "Retention ended":
		frappe.throw(_("Notices are sent once, for a batch proposed by the retention run."))
	hours = cint(frappe.db.get_single_value("DPDP Settings", "erasure_notice_hours")) or 48
	now = now_datetime()
	erase_on = add_to_date(now, hours=hours)
	c = notice.contact()
	sent = 0
	items = frappe.get_all(
		ITEM,
		{"erasure_batch": batch_name, "status": "Pending"},
		["name", "email", "recipient_name", "reference_doctype"],
	)
	for item in items:
		if not item.email:
			continue
		lines = (
			_("Dear {0},").format(item.recipient_name),
			_(
				"{0} no longer needs the personal data it holds about you in its {1} records, and will "
				"erase it on or after {2}."
			).format(c.fiduciary, _(item.reference_doctype), format_datetime(erase_on)),
			_(
				"If you want us to keep it, for example because you still use our services, write to {0} "
				"before then, and we will not erase it."
			).format(c.email or ""),
		)
		frappe.sendmail(
			recipients=[item.email],
			subject=_("{0} will erase your personal data").format(c.fiduciary),
			message="".join(f"<p>{escape_html(line)}</p>" for line in lines),
			reference_doctype=ITEM,
			reference_name=item.name,
		)
		frappe.db.set_value(ITEM, item.name, {"status": "Notified", "notice_sent_on": now})
		sent += 1
	batch.db_set({"status": "Notices Sent", "notices_sent_on": now, "erase_after": erase_on})
	count(batch_name)
	return sent


# Erasing -----------------------------------------------------------------------------------------


def replacement(df, action: str, key: str):
	"""What a field holds once erased, or CANNOT_ERASE."""
	if df.fieldtype in NUMBER_TYPES:
		return 0
	if action == "Blank" and not df.reqd:
		return None
	if df.fieldtype in NO_PLACEHOLDER:
		return CANNOT_ERASE if df.reqd else None
	tag = hashlib.sha256(key.encode("utf-8")).hexdigest()[:8]
	if df.options == "Email" or "email" in df.fieldname:
		return f"erased-{tag}@erased.invalid"
	return _("Erased {0}").format(tag)


def erase_record(doctype: str, name: str, lines) -> list[str]:
	"""Erase the listed fields of one record; returns notes on what had to be left."""
	meta = frappe.get_meta(doctype)
	autoname = meta.autoname or ""
	naming_field = autoname.removeprefix("field:") if autoname.startswith("field:") else None
	notes = []
	for parentfield, fieldname, action in lines:
		table_field = meta.get_field(parentfield) if parentfield else None
		target = frappe.get_meta(table_field.options) if table_field else meta
		df = target.get_field(fieldname)
		if not df or (parentfield and not table_field):
			notes.append(_("{0} no longer exists").format(fieldname))
			continue
		if not parentfield and fieldname == naming_field:
			notes.append(_("{0} is the record's name: rename the record by hand").format(fieldname))
			continue
		value = replacement(df, action, f"{doctype}|{name}|{fieldname}")
		if value is CANNOT_ERASE:
			notes.append(_("{0} is mandatory and cannot be emptied").format(fieldname))
			continue
		if df.fieldtype in ("Attach", "Attach Image"):
			delete_files(doctype, name, target.name, parentfield, fieldname)
		if not parentfield:
			frappe.db.set_value(doctype, name, fieldname, value, update_modified=False)
		else:
			table = frappe.qb.DocType(target.name)
			(
				frappe.qb.update(table)
				.set(table[fieldname], value)
				.where((table.parent == name) & (table.parenttype == doctype) & (table.parentfield == parentfield))
				.run()
			)
	# The change history holds the old values.
	Version = frappe.qb.DocType("Version")
	frappe.qb.from_(Version).delete().where((Version.ref_doctype == doctype) & (Version.docname == name)).run()
	frappe.clear_document_cache(doctype, name)
	return notes


def delete_files(doctype, name, target, parentfield, fieldname):
	if parentfield:
		table = frappe.qb.DocType(target)
		urls = (
			frappe.qb.from_(table)
			.select(table[fieldname])
			.where((table.parent == name) & (table.parenttype == doctype) & (table.parentfield == parentfield))
			.run(pluck=True)
		)
	else:
		urls = [frappe.db.get_value(doctype, name, fieldname)]
	for url in filter(None, urls):
		files = frappe.get_all(
			"File", {"file_url": url, "attached_to_doctype": doctype, "attached_to_name": name}, pluck="name"
		)
		for file in files:
			frappe.delete_doc("File", file, ignore_permissions=True, force=True)


def came_back(item) -> bool:
	"""The person has acted since their notice: their record changed after it was sent."""
	if not item.notice_sent_on:
		return False
	modified = frappe.db.get_value(item.reference_doctype, item.reference_name, "modified")
	return bool(modified) and get_datetime(modified) > get_datetime(item.notice_sent_on)


def erase(batch_name: str) -> dict:
	check_eraser()
	batch = frappe.get_doc(BATCH, batch_name)
	if batch.status not in ("Proposed", "Notices Sent"):
		frappe.throw(_("{0} is already {1}.").format(batch_name, _(batch.status).lower()))
	if batch.source == "Retention ended" and batch.status != "Notices Sent":
		frappe.throw(_("Send the notices first: people must be told before their data is erased (Rule 8)."))
	if batch.erase_after and now_datetime() < get_datetime(batch.erase_after):
		frappe.throw(
			_("The notice period ends at {0}. Erase the batch after that.").format(format_datetime(batch.erase_after))
		)
	purposes = set()
	for item in frappe.get_all(ITEM, {"erasure_batch": batch_name, "status": ("in", OPEN_ITEMS)}, ["*"]):
		if not frappe.db.exists(item.reference_doctype, item.reference_name):
			frappe.db.set_value(ITEM, item.name, {"status": "Kept", "outcome": _("The record no longer exists.")})
			continue
		if came_back(item):
			outcome = _("The record changed after the notice, so it is kept.")
			frappe.db.set_value(ITEM, item.name, {"status": "Kept", "outcome": outcome})
			continue
		try:
			lines = list(parse_lines(item.fields_to_erase))
			notes = erase_record(item.reference_doctype, item.reference_name, lines)
			purposes |= purposes_of(item.reference_doctype, lines)
			frappe.db.set_value(
				ITEM,
				item.name,
				{"status": "Erased", "erased_on": now_datetime(), "outcome": "; ".join(notes) or None},
			)
		except Exception as e:
			frappe.db.set_value(ITEM, item.name, {"status": "Failed", "outcome": str(e)[:500]})
	batch.db_set({"status": "Erased", "erased_on": now_datetime(), "erased_by": frappe.session.user})
	tell_processors(batch_name, purposes)
	return count(batch_name)


def purposes_of(doctype: str, lines) -> set[str]:
	meta = frappe.get_meta(doctype)
	names = set()
	for parentfield, fieldname, _action in lines:
		target = meta.get_field(parentfield).options if parentfield else doctype
		purpose = frappe.db.get_value("Personal Data Field", f"{target}.{fieldname}", "processing_purpose")
		if purpose:
			names.add(purpose)
	return names


def tell_processors(batch_name: str, purposes: set[str]):
	if not purposes:
		return
	Processor = frappe.qb.DocType("Data Processor")
	Link = frappe.qb.DocType("Data Processor Purpose")
	names = sorted(
		set(
			frappe.qb.from_(Link)
			.join(Processor)
			.on(Processor.name == Link.parent)
			.select(Processor.name)
			.where(Link.processing_purpose.isin(sorted(purposes)) & (Processor.status == "Active"))
			.run(pluck=True)
		)
	)
	if not names:
		return
	description = _(
		"Erasure batch {0} erased personal data that these processors also hold. Ask each to erase its "
		"copies (section 8(7)(b)) and keep their confirmation: {1}."
	).format(batch_name, ", ".join(names))
	for user in get_users_with_role(DATA_PROTECTION_OFFICER) or get_users_with_role("System Manager"):
		frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": user,
				"description": description,
				"reference_type": BATCH,
				"reference_name": batch_name,
				"priority": "High",
				"assigned_by": "Administrator",
			}
		).insert(ignore_permissions=True)


def cancel(batch_name: str):
	check_eraser()
	batch = frappe.get_doc(BATCH, batch_name)
	if batch.status in ("Erased", "Cancelled"):
		frappe.throw(_("{0} is already {1}.").format(batch_name, _(batch.status).lower()))
	Item = frappe.qb.DocType(ITEM)
	(
		frappe.qb.update(Item)
		.set(Item.status, "Cancelled")
		.where((Item.erasure_batch == batch_name) & Item.status.isin(OPEN_ITEMS))
		.run()
	)
	batch.db_set("status", "Cancelled")
	count(batch_name)


def count(batch_name: str) -> dict:
	Item = frappe.qb.DocType(ITEM)
	counts = dict(
		frappe.qb.from_(Item)
		.select(Item.status, Count("*"))
		.where(Item.erasure_batch == batch_name)
		.groupby(Item.status)
		.run()
	)
	values = {
		"records": sum(counts.values()),
		"notified": counts.get("Notified", 0),
		"kept": counts.get("Kept", 0) + counts.get("Cancelled", 0),
		"erased": counts.get("Erased", 0),
		"failed": counts.get("Failed", 0),
	}
	frappe.db.set_value(BATCH, batch_name, values, update_modified=False)
	return values
