app_name = "mobility_hr"
app_title = "Mobility HR"
app_publisher = "Mobility Pro"
app_description = "Hr rules for Mobility"
app_email = "info@mobilityp.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "mobility",
# 		"logo": "/assets/mobility_hr/logo.png",
# 		"title": "Mobility HR",
# 		"route": "/mobility",
# 		"has_permission": "mobility_hr.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/mobility_hr/css/mobility.css"
# app_include_js = "/assets/mobility_hr/js/mobility.js"

# include js, css files in header of web template
# web_include_css = "/assets/mobility_hr/css/mobility.css"
# web_include_js = "/assets/mobility_hr/js/mobility.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "mobility/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "mobility/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "mobility.utils.jinja_methods",
# 	"filters": "mobility.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "mobility.install.before_install"
# after_install = "mobility.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "mobility.uninstall.before_uninstall"
# after_uninstall = "mobility.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "mobility.utils.before_app_install"
# after_app_install = "mobility.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "mobility.utils.before_app_uninstall"
# after_app_uninstall = "mobility.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "mobility.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "mobility.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "mobility.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["mobility.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"mobility.tasks.all"
# 	],
# 	"daily": [
# 		"mobility.tasks.daily"
# 	],
# 	"hourly": [
# 		"mobility.tasks.hourly"
# 	],
# 	"weekly": [
# 		"mobility.tasks.weekly"
# 	],
# 	"monthly": [
# 		"mobility.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "mobility.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "mobility.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "mobility.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["mobility.utils.before_request"]
# after_request = ["mobility.utils.after_request"]

# Job Events
# ----------
# before_job = ["mobility.utils.before_job"]
# after_job = ["mobility.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"mobility.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []


# Biometric devices (ZKTeco)
# --------------------------
# Serves the ZKTeco PUSH/ADMS protocol on /iclock/* so devices can send punches directly.
page_renderer = ["mobility_hr.biometric.adms.ZKTecoPushRenderer"]

scheduler_events = {
	"cron": {
		# device syncs: interval + daily schedules configured in Biometric Settings
		"* * * * *": ["mobility_hr.biometric.scheduler.run"],
		# convert pending punches + retry punches whose employee was missing
		"*/10 * * * *": ["mobility_hr.biometric.processing.scheduled_processing"],
	}
}

# HR Handbook policy engine
# -------------------------
after_migrate = ["mobility_hr.hr_policy.setup.after_migrate"]
before_uninstall = "mobility_hr.hr_policy.setup.before_uninstall"

doc_events = {
	"Attendance": {
		# WFH weekdays (Shift Type) + handbook half-day rules, for new attendance before submit
		"validate": "mobility_hr.hr_policy.attendance_hooks.validate",
	},
	"Leave Application": {
		# handbook leave rules on top of HRMS validations
		"validate": "mobility_hr.hr_policy.leave_policy.validate_leave_application",
		# "deducted from annual leave" (Casual / Emergency) — and its reversal
		"on_submit": "mobility_hr.hr_policy.leave_policy.deduct_linked_leave",
		"on_cancel": "mobility_hr.hr_policy.leave_policy.reverse_linked_leave",
	},
	"Leave Allocation": {
		# handbook carry-forward cap for handbook-generated allocations
		"validate": "mobility_hr.hr_policy.leave_entitlement.cap_carry_forward",
	},
}

scheduler_events["daily_long"] = [
	# leave entitlement, WFH attendance, overtime, late penalties, half-day deductions
	"mobility_hr.hr_policy.jobs.run_daily",
]

# Brand design (desk, login page, website): Brand Settings + Company Theme per company,
# Bright (default) / Dark mode saved per browser. See mobility_hr/branding.py.
def _asset(path):
	"""/assets URL with ?v=<mtime>: nginx caches /assets for a year, so a changed file needs a new URL."""
	import os

	file = os.path.join(os.path.dirname(__file__), "public", path)
	return f"/assets/mobility_hr/{path}?v={int(os.path.getmtime(file))}" if os.path.exists(file) else f"/assets/mobility_hr/{path}"


app_include_css = [_asset("css/mobility_desk.css")]
app_include_js = [_asset("js/mobility_brand.js")]
web_include_css = [_asset("css/mobility_website.css"), _asset("css/mobility_login.css")]
web_include_js = [_asset("js/mobility_website.js")]
extend_bootinfo = ["mobility_hr.branding.boot_session"]
update_website_context = ["mobility_hr.branding.website_context"]
before_request = ["mobility_hr.branding.skip_page_cache_for_users"]

# Employees see/edit only their own requests (or ones they approve) — see hr_policy/access.py
has_permission = {
	"Checkin Request": "mobility_hr.hr_policy.access.has_permission",
	"Employee Permission": "mobility_hr.hr_policy.access.has_permission",
}
permission_query_conditions = {
	"Checkin Request": "mobility_hr.hr_policy.access.checkin_request_query_conditions",
	"Employee Permission": "mobility_hr.hr_policy.access.employee_permission_query_conditions",
}
