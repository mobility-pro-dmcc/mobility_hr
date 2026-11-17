"""Security regression tests (audit_1 findings).

Run with the other suites through tests/run.py (one rolled-back transaction).
"""

import random
import unittest
from unittest import mock

import frappe
import frappe.client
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


def make_employee(label, user):
	"""Employee linked to `user` (no shift / handbook needed for request permission checks)."""
	name = frappe.db.get_value("Employee", {"first_name": P + label}, "name")
	if not name:
		name = frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": P + label,
				"gender": frappe.db.get_value("Gender", {}, "name"),
				"date_of_birth": "1990-01-01",
				"date_of_joining": "2024-06-01",
				"company": frappe.db.get_value("Company", {}, "name"),
				"status": "Active",
				"user_id": user,
				"create_user_permission": 0,
			}
		).insert(ignore_permissions=True).name
	return name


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

	# F-006: Employee role could read/edit any employee's Checkin Request / Employee Permission
	def request_fixture(self):
		self.user_a = make_user("_t_sec_a@example.com", ["Employee"])
		self.user_b = make_user("_t_sec_b@example.com", ["Employee"])
		self.manager = make_user("_t_sec_mgr@example.com", ["Employee"])  # approver, not HR
		self.emp_a = make_employee("A", self.user_a)
		self.emp_b = make_employee("B", self.user_b)
		make_employee("Manager", self.manager)  # approvers are employees too

		def checkin(employee, approver=None):
			return frappe.get_doc(
				{"doctype": "Checkin Request", "employee": employee, "date": "2026-10-05", "time": "09:00:00",
				 "reason": "forgot", "approver": approver}
			).insert(ignore_permissions=True)

		def permission(employee, approver=None):
			return frappe.get_doc(
				{"doctype": "Employee Permission", "employee": employee, "permission_type": "Late Arrival",
				 "repetition_type": "One-time", "from_date": "2026-10-05", "start_time": "09:00:00",
				 "end_time": "10:00:00", "reason": "doctor", "approver": approver}
			).insert(ignore_permissions=True)

		return checkin, permission

	def test_f006_employees_see_only_their_own_requests(self):
		checkin, permission = self.request_fixture()
		for make in (checkin, permission):
			a_doc, b_doc = make(self.emp_a), make(self.emp_b, approver=self.manager)
			dt = a_doc.doctype
			self.assertTrue(frappe.has_permission(dt, "read", doc=a_doc, user=self.user_a))
			self.assertFalse(frappe.has_permission(dt, "read", doc=b_doc, user=self.user_a))
			self.assertFalse(frappe.has_permission(dt, "write", doc=b_doc, user=self.user_a))
			self.assertTrue(frappe.has_permission(dt, "read", doc=b_doc, user=self.manager))  # approver
			self.assertFalse(frappe.has_permission(dt, "read", doc=a_doc, user=self.manager))
			self.assertTrue(frappe.has_permission(dt, "read", doc=b_doc, user="Administrator"))

			frappe.set_user(self.user_a)
			listed = frappe.get_list(dt, filters={"name": ["in", [a_doc.name, b_doc.name]]}, pluck="name")
			self.assertEqual(listed, [a_doc.name])
			frappe.set_user("Administrator")

	def test_f006_employees_cannot_write_hr_fields(self):
		checkin, permission = self.request_fixture()
		frappe.set_user(self.user_a)
		for doctype, extra in (
			("Checkin Request", {"date": "2026-10-06", "time": "09:00:00", "reason": "forgot"}),
			("Employee Permission", {"permission_type": "Late Arrival", "repetition_type": "One-time",
				"from_date": "2026-10-06", "start_time": "09:00:00", "end_time": "10:00:00", "reason": "doctor"}),
		):
			with self.assertRaises(frappe.PermissionError):  # for someone else
				frappe.get_doc({"doctype": doctype, "employee": self.emp_b, **extra}).insert()
			doc = frappe.get_doc({"doctype": doctype, "employee": self.emp_a, "status": "Approved",
				"approved_by": "Administrator", **extra}).insert()
			self.assertEqual((doc.status, doc.approved_by), ("Open", None))  # cannot self-approve on create

			doc.approved_by = "Administrator"
			doc.save()
			self.assertIsNone(frappe.db.get_value(doctype, doc.name, "approved_by"))
			doc.employee = self.emp_b
			with self.assertRaises(frappe.PermissionError):
				doc.save()
		frappe.set_user("Administrator")

	# F-007: device comm key stored as a plain Int readable by HR User
	def test_f007_comm_key_is_encrypted_and_hr_manager_only(self):
		from mobility_hr.patches.v1 import encrypt_biometric_comm_key

		device = push_device()
		meta = frappe.get_meta("Biometric Device").get_field("comm_password")
		self.assertEqual((meta.fieldtype, meta.permlevel), ("Password", 1))

		# a key left in the column by the old Int field is moved to the encrypted store
		frappe.db.sql("update `tabBiometric Device` set comm_password = '1234' where name = %s", device)
		encrypt_biometric_comm_key.execute()
		self.assertEqual(frappe.db.get_value("Biometric Device", device, "comm_password"), "****")
		self.assertEqual(frappe.get_doc("Biometric Device", device).get_password("comm_password"), "1234")

		hr_user = make_user("_t_sec_hruser@example.com", ["HR User"])
		hr_manager = make_user("_t_sec_hrmgr@example.com", ["HR Manager"])
		frappe.set_user(hr_user)  # can open the device, but not the key field (permlevel 1)
		self.assertIsNone(frappe.client.get("Biometric Device", device).get("comm_password"))
		frappe.set_user(hr_manager)  # sees the masked placeholder; the key itself never leaves __Auth
		self.assertEqual(frappe.client.get("Biometric Device", device).get("comm_password"), "****")
