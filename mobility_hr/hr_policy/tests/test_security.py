"""Security regression tests (audit_1 findings).

Run with the other suites through tests/run.py (one rolled-back transaction).
"""

import unittest

import frappe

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
