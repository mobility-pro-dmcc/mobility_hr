"""Record-level access for employee requests (Checkin Request, Employee Permission).

The Employee role may create and edit these DocTypes, so without a record rule an employee could
read or edit any other employee's requests (unless User Permissions happen to be configured).

Rules for users without an HR role (HR Manager, HR User, System Manager):
- they see and edit only requests of their own Employee record, or requests where they are the
  approver (line managers approve from the desk);
- they cannot move a request to another employee, create it for someone else, create it already
  approved, or set approved_by / approved_on themselves (these are set by the approval logic).

Wired in hooks.py: has_permission + permission_query_conditions; controllers call guard_fields().
"""

import frappe
from frappe import _

HR_ROLES = {"HR Manager", "HR User", "System Manager"}


def is_hr(user: str | None = None) -> bool:
	user = user or frappe.session.user
	return user == "Administrator" or bool(HR_ROLES & set(frappe.get_roles(user)))


def own_employees(user: str) -> list[str]:
	return frappe.get_all("Employee", filters={"user_id": user}, pluck="name")


def has_permission(doc, ptype=None, user=None, **kwargs):
	user = user or frappe.session.user
	if is_hr(user):
		return None  # role permissions decide
	if doc.is_new() and ptype in ("create", None):
		return None  # creation is checked in guard_fields (employee must be their own)
	if doc.get("employee") in own_employees(user) or (doc.get("approver") and doc.get("approver") == user):
		return None
	return False


def query_conditions(doctype: str, user: str | None = None) -> str:
	user = user or frappe.session.user
	if is_hr(user):
		return ""
	table = f"`tab{doctype}`"
	quoted = frappe.db.escape(user)
	return (
		f"({table}.employee in (select name from `tabEmployee` where user_id = {quoted})"
		f" or {table}.approver = {quoted})"
	)


def checkin_request_query_conditions(user=None, **kwargs):
	return query_conditions("Checkin Request", user)


def employee_permission_query_conditions(user=None, **kwargs):
	return query_conditions("Employee Permission", user)


def guard_fields(doc):
	"""Called first in the controllers' validate(): stop non-HR users from writing HR-only fields."""
	user = frappe.session.user
	if is_hr(user):
		return
	if doc.is_new():
		if doc.employee not in own_employees(user):
			frappe.throw(_("You can only create requests for yourself."), frappe.PermissionError)
		doc.status = "Open"
		doc.approved_by = None
		doc.approved_on = None
		return
	before = doc.get_doc_before_save()
	if not before:
		return
	if doc.employee != before.employee:
		frappe.throw(_("You cannot change the employee of a request."), frappe.PermissionError)
	# set only by the approval logic (validate_status_change), which runs after this
	doc.approved_by = before.approved_by
	doc.approved_on = before.approved_on
