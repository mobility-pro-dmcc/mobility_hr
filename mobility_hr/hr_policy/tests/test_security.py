"""Security regression tests (audit_1 findings).

Run with the other suites through tests/run.py (one rolled-back transaction).
"""

import random
import unittest
from unittest import mock

import frappe
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

P = "_T SEC "


def make_user(email, roles):
	if frappe.db.exists("User", email):
		return email
	frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": "T",
			"send_welcome_email": 0,
			"roles": [{"role": r} for r in roles],
		}
	).insert(ignore_permissions=True)
	return email


def push_device(serial="_TSEC0001"):
	name = P + serial
	if not frappe.db.exists("Biometric Device", name):
		frappe.get_doc(
			{
				"doctype": "Biometric Device",
				"device_name": name,
				"connection_type": "Push (ADMS / Cloud Server)",
				"serial_number": serial,
				"enabled": 1,
			}
		).insert(ignore_permissions=True)
	return name


def device_request(path, serial, body="", method="POST", ip="198.51.100.7", query=None):
	"""Call the /iclock push handler the way the web server would."""
	from mobility_hr.biometric import adms

	builder = EnvironBuilder(
		path="/" + path,
		method=method,
		query_string={"SN": serial, **(query or {})},
		data=body,
		headers={"X-Forwarded-For": ip},
		environ_base={"REMOTE_ADDR": "127.0.0.1"},
	)
	saved = getattr(frappe.local, "request", None)
	frappe.local.request = Request(builder.get_environ())
	try:
		with mock.patch("mobility_hr.biometric.processing.enqueue_processing"):
			return adms.handle(path)
	finally:
		frappe.local.request = saved


def set_push_allowlist(enabled, ips=""):
	settings = frappe.get_single("Biometric Settings")
	settings.restrict_push_by_ip = enabled
	settings.push_allowed_ips = ips
	settings.save(ignore_permissions=True)
	frappe.clear_document_cache("Biometric Settings", "Biometric Settings")


class SecurityTests(unittest.TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.savepoint("sec_test")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="sec_test")

	# F-001: SQL injection + missing permission checks in mobility/api.py
	def test_f001_brand_items_sql_is_parameterised(self):
		from mobility_hr.mobility import api

		payload = "x' UNION SELECT name, password FROM `__Auth` -- "
		self.assertEqual(api.get_brand_items(payload), [])  # treated as a brand name, not SQL

	def test_f001_stock_api_requires_permission(self):
		from mobility_hr.mobility import api

		user = make_user("_t_sec_emp@example.com", ["Employee"])
		frappe.set_user(user)
		for call in (
			api.get_brands,
			lambda: api.get_brand_items("x"),
			lambda: api.get_item_name("x"),
			lambda: api.get_stock_details("x", "x", 1),
		):
			with self.assertRaises(frappe.PermissionError):
				call()

	# F-002: /iclock push accepted from anywhere for a known serial number
	def test_f002_push_ip_allowlist(self):
		device = push_device()
		punch = "4242\t2026-10-05 09:00:00\t0\t1\n"
		logs = lambda: frappe.db.count("Biometric Attendance Log", {"device": device})

		set_push_allowlist(0)  # default: off → accepted from any address
		self.assertEqual(device_request("iclock/cdata", "_TSEC0001", punch, query={"table": "ATTLOG"}), ("OK: 1", 200))
		self.assertEqual(logs(), 1)

		set_push_allowlist(1, "203.0.113.0/24\n192.0.2.10")
		blocked = device_request("iclock/cdata", "_TSEC0001", "4242\t2026-10-06 09:00:00\t0\t1\n", query={"table": "ATTLOG"})
		self.assertEqual(blocked, ("OK", 200))  # same reply as an unknown serial
		self.assertEqual(logs(), 1)  # nothing stored
		handshake = device_request("iclock/cdata", "_TSEC0001", method="GET", ip="198.51.100.7")
		self.assertNotIn("GET OPTION", handshake[0])  # no oracle for registered serials

		allowed = device_request("iclock/cdata", "_TSEC0001", "4242\t2026-10-06 09:00:00\t0\t1\n", query={"table": "ATTLOG"}, ip="203.0.113.44")
		self.assertEqual(allowed, ("OK: 1", 200))
		self.assertEqual(logs(), 2)

	def test_f002_allowlist_validation(self):
		with self.assertRaises(frappe.ValidationError):
			set_push_allowlist(1, "")
		with self.assertRaises(frappe.ValidationError):
			set_push_allowlist(1, "not-an-ip")

	# F-003: device-supplied text stored raw and rendered as HTML in the desk form
	def test_f003_device_text_is_escaped(self):
		device = push_device()
		set_push_allowlist(0)
		xss = '<img src=x onerror="alert(1)">'
		device_request("iclock/registry", "_TSEC0001", xss)
		self.assertNotIn("<img", frappe.db.get_value("Biometric Device", device, "device_info"))
		device_request("iclock/devicecmd", "_TSEC0001", xss)
		self.assertNotIn("<img", frappe.db.get_value("Biometric Device", device, "last_sync_status"))
		device_request("iclock/getrequest", "_TSEC0001", method="GET", query={"INFO": xss + ",1,2"})
		self.assertNotIn("<img", frappe.db.get_value("Biometric Device", device, "device_info"))
		device_request("iclock/cdata", "_TSEC0001", xss, query={"table": "OPTIONS"})
		self.assertNotIn("<img", frappe.db.get_value("Biometric Device", device, "device_info"))

	# F-004: push channel had no rate limit, line cap or timestamp window
	def test_f004_rate_limit_per_serial_and_ip(self):
		from mobility_hr.biometric import adms

		push_device()
		set_push_allowlist(0)
		ip = "198.51.100.%d" % random.randint(1, 250)  # fresh counter for this run
		frappe.cache.delete_value(f"rl:iclock:_TSEC0001:{ip}")
		with mock.patch.object(adms, "RATE_LIMIT_REQUESTS", 3):
			replies = [device_request("iclock/getrequest", "_TSEC0001", method="GET", ip=ip)[1] for _ in range(4)]
		self.assertEqual(replies, [200, 200, 200, 429])

	def test_f004_line_cap_and_time_window(self):
		from mobility_hr.biometric import adms

		device = push_device()
		set_push_allowlist(0)
		now = frappe.utils.now_datetime()
		fmt = lambda d: d.strftime("%Y-%m-%d %H:%M:%S")
		body = "".join(
			f"{pin}\t{fmt(ts)}\t0\t1\n"
			for pin, ts in [
				("1", now - frappe.utils.datetime.timedelta(days=3)),  # kept
				("2", now + frappe.utils.datetime.timedelta(days=30)),  # future: dropped
				("3", now - frappe.utils.datetime.timedelta(days=800)),  # too old: dropped
			]
		)
		self.assertEqual(device_request("iclock/cdata", "_TSEC0001", body, query={"table": "ATTLOG", "Stamp": "77"}), ("OK: 3", 200))
		self.assertEqual(frappe.db.get_all("Biometric Attendance Log", {"device": device}, pluck="user_id"), ["1"])
		self.assertEqual(frappe.db.get_value("Biometric Device", device, "attlog_stamp"), "77")

		many = "".join(f"{pin}\t{fmt(now - frappe.utils.datetime.timedelta(hours=pin))}\t0\t1\n" for pin in range(10, 13))
		with mock.patch.object(adms, "MAX_ATTLOG_LINES", 2):
			self.assertEqual(device_request("iclock/cdata", "_TSEC0001", many, query={"table": "ATTLOG", "Stamp": "99"}), ("OK: 2", 200))
		self.assertEqual(frappe.db.count("Biometric Attendance Log", {"device": device}), 3)  # 1 + first 2 lines
		self.assertEqual(frappe.db.get_value("Biometric Device", device, "attlog_stamp"), "77")  # not advanced
