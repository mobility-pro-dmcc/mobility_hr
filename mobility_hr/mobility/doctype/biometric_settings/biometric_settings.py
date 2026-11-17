# Copyright (c) 2026, Mobility Pro and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from mobility_hr.biometric.adms import parse_ip_allowlist


class BiometricSettings(Document):
	def validate(self):
		if self.enable_interval_sync and cint(self.sync_interval_minutes) < 1:
			frappe.throw(_("Interval must be at least 1 minute."))

		seen = set()
		for row in self.schedules:
			key = (str(row.sync_time), row.device or "")
			if key in seen:
				frappe.throw(_("Row {0}: duplicate schedule for the same time and device.").format(row.idx))
			seen.add(key)

		if self.restrict_push_by_ip:
			try:
				networks = parse_ip_allowlist(self.push_allowed_ips)
			except ValueError as e:
				frappe.throw(_("Allowed IP Addresses: {0}").format(frappe.utils.escape_html(str(e))))
			if not networks:
				frappe.throw(_("List at least one allowed IP address, or turn the restriction off."))
