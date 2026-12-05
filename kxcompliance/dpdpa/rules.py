# Copyright (c) 2026, KlyONIX Tech Consulting Pvt Ltd and contributors
# For license information, please see license.txt

"""The limits the Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025 set.

DPDP Settings may make each one stricter, never looser."""

# Rule 14: a request or grievance is answered within ninety days.
MAX_RESPONSE_DAYS = 90
# Rule 7: the detailed breach report reaches the Data Protection Board within seventy-two hours.
MAX_BOARD_REPORT_HOURS = 72
# CERT-In directions of 28 April 2022 under the IT Act: a cyber incident is reported in six hours.
MAX_CERT_IN_HOURS = 6
# Rule 8: a person is told at least forty-eight hours before their data is erased for inactivity.
MIN_ERASURE_NOTICE_HOURS = 48
# Rules 6 and 8: logs and the personal data in them are kept at least a year.
MIN_LOG_RETENTION_DAYS = 365
# Section 2(f): a child is anyone who has not completed eighteen years.
CHILD_AGE = 18
