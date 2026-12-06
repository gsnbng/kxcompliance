# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from kxcompliance.dpdpa import sdf

# What an approved assessment may no longer change.
FIXED = (
	"period_from",
	"period_to",
	"processing_description",
	"necessity",
	"algorithmic_due_diligence",
	"localisation",
	"significant_observations",
	"conclusion",
)
RISK_FIELDS = (
	"risk",
	"processing_purpose",
	"likelihood",
	"impact",
	"measures",
	"residual_likelihood",
	"residual_impact",
	"owner_user",
)


def content(doc) -> str:
	values = {field: str(doc.get(field) or "") for field in FIXED}
	values["risks"] = [{field: row.get(field) for field in RISK_FIELDS} for row in doc.risks]
	values["purposes"] = sorted(row.processing_purpose for row in doc.purposes)
	return json.dumps(values, sort_keys=True, default=str)


class DataProtectionImpactAssessment(Document):
	"""A Significant Data Fiduciary's yearly impact assessment (section 10(2)(c), Rule 13; dpdpa/sdf.py).
	Once approved its content is fixed; sending the observations to the Board is recorded by date."""

	def validate(self):
		if getdate(self.period_to) < getdate(self.period_from):
			frappe.throw(_("Covers To cannot be before Covers From."))
		self.due_by = sdf.next_due(self.period_to)
		for row in self.risks:
			row.rating = sdf.rating(row.likelihood, row.impact)
			row.residual_rating = sdf.rating(row.residual_likelihood, row.residual_impact)
		before = self.get_doc_before_save()
		if before and before.status != "Draft" and content(self) != content(before):
			frappe.throw(_("{0} is approved and cannot change. Make a new assessment.").format(self.name))
		if self.board_reported_on and self.status == "Approved":
			self.status = "Reported to Board"
