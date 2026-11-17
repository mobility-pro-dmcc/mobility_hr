"""F-007: the device comm key was a plain Int column; it is now a Password field.

After the model sync the column holds the old number as text. Move any real key into Frappe's
encrypted password store (__Auth) and leave the usual "*****" placeholder in the column.
"""

import frappe
from frappe.utils.password import set_encrypted_password


def execute():
	doctype = "Biometric Device"
	for name, value in frappe.db.sql(f"select name, comm_password from `tab{doctype}`"):
		value = (value or "").strip()
		if not value or set(value) == {"*"}:
			continue
		if value == "0":  # old default: no key set
			frappe.db.set_value(doctype, name, "comm_password", None, update_modified=False)
			continue
		set_encrypted_password(doctype, name, value, "comm_password")
		frappe.db.set_value(doctype, name, "comm_password", "*" * len(value), update_modified=False)
