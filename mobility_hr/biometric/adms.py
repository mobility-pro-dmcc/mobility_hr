"""ZKTeco PUSH protocol (ADMS / "Cloud Server Setting") endpoint.

The device is configured with this server's address and talks plain HTTP to:

    GET  /iclock/cdata?SN=<sn>&options=all      handshake → server returns upload options
    POST /iclock/cdata?SN=<sn>&table=ATTLOG&Stamp=<n>
                                                 attendance lines: PIN\tYYYY-MM-DD HH:MM:SS\tstate\tverify\t...
                                                 → "OK: <count>"
    POST /iclock/cdata?SN=<sn>&table=OPERLOG     operation log → "OK"
    GET  /iclock/getrequest?SN=<sn>              command poll → "OK" or "C:<id>:<command>"
    POST /iclock/devicecmd?SN=<sn>               command result → "OK"
    GET/POST /iclock/registry, /iclock/push, /iclock/ping   (newer firmware)

Some firmware appends ".aspx" to these paths; that is handled too.
The device does not authenticate, so only serial numbers registered (and enabled) as a
Biometric Device are accepted, and — when Biometric Settings › "Only Accept Push Devices From
Allowed IP Addresses" is on — only from the listed addresses. Unknown serial numbers are remembered so they can be
picked when creating the device in the desk.
"""

import ipaddress
import re

from datetime import timedelta

import frappe
from frappe.utils import cint, escape_html, get_datetime, now_datetime
from frappe.website.page_renderers.base_renderer import BaseRenderer
from werkzeug.wrappers import Response

from mobility_hr.biometric.processing import DEVICE_DOCTYPE, PUSH, ingest_records, touch_device

UNKNOWN_DEVICES_CACHE_KEY = "biometric_unregistered_devices"

# Limits on the guest push channel. Set far above what a real device does (a poll every 10 s,
# at most ~1 punch every 2 s, uploads in batches), so only abuse is affected.
RATE_LIMIT_REQUESTS = 120  # per serial number + IP address ...
RATE_LIMIT_SECONDS = 60  # ... in this window; the device retries after ErrorDelay (30 s)
MAX_ATTLOG_LINES = 10000  # punches kept from one request; the rest needs a Full Sync
MAX_PUNCH_AGE_DAYS = 366  # older punches are dropped
MAX_PUNCH_FUTURE = timedelta(days=1)  # punches later than now + this are dropped (clock skew allowance)

ATTLOG_LINE = re.compile(
	r"^\s*(?P<pin>[^\t ]+)[\t ]+(?P<ts>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?)"
	r"(?:[\t ]+(?P<state>-?\d+))?(?:[\t ]+(?P<verify>-?\d+))?"
)


class ZKTecoPushRenderer(BaseRenderer):
	"""Registered through the `page_renderer` hook so the device can use its fixed /iclock/* paths."""

	def can_render(self):
		return self.path.split("/", 1)[0].lower() == "iclock"

	def render(self):
		try:
			body, status = handle(self.path)
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title="ZKTeco push request failed")
			body, status = "ERROR", 500
		return Response(body, status=status, mimetype="text/plain")


def handle(path: str) -> tuple[str, int]:
	request = frappe.local.request
	endpoint = path.split("/", 1)[1].lower() if "/" in path else ""
	endpoint = endpoint.removesuffix(".aspx").strip("/")
	args = request.args
	sn = (args.get("SN") or args.get("sn") or "").strip()

	if not sn:
		return "ERROR: missing SN", 400

	ip = request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0].strip()
	if not ip_allowed(ip):
		# Same reply as an unknown serial number: nothing stored, nothing revealed.
		return "OK", 200
	if rate_limited(sn, ip):
		return "ERROR: too many requests", 429

	device = frappe.db.get_value(
		DEVICE_DOCTYPE,
		{"serial_number": sn, "connection_type": PUSH},
		["name", "enabled", "attlog_stamp", "pending_command", "command_id"],
		as_dict=True,
	)

	if not device or not device.enabled:
		if not device:
			remember_unknown_device(sn, ip, endpoint)
		# Reply "OK" so the device keeps polling quietly until it is registered/enabled.
		return "OK", 200

	# Writes made during GET requests must be committed explicitly in Frappe.
	frappe.local.flags.commit = True
	touch_device(device.name, ip)

	if endpoint == "cdata":
		if request.method == "GET":
			return handshake(sn, device), 200
		return receive_data(device, args, request.get_data(as_text=True)), 200

	if endpoint == "getrequest":
		if args.get("INFO"):
			touch_device(device.name, ip, device_info=format_info(args.get("INFO")))
		return pop_command(device), 200

	if endpoint == "devicecmd":
		touch_device(device.name, ip, last_sync_status=f"Command result: {request.get_data(as_text=True)[:500]}")
		return "OK", 200

	if endpoint == "registry":
		body = request.get_data(as_text=True)
		if body:
			touch_device(device.name, ip, device_info=body[:2000])
		return f"RegistryCode={frappe.generate_hash(sn, 10)}", 200

	if endpoint == "push":
		return handshake(sn, device), 200

	# ping, querydata, etc.
	return "OK", 200


def handshake(sn: str, device) -> str:
	"""Upload options sent to the device. ATTLOGStamp tells it which logs we already have."""
	stamp = device.attlog_stamp or "None"  # None → device uploads every log it holds
	return "\n".join(
		[
			f"GET OPTION FROM: {sn}",
			f"ATTLOGStamp={stamp}",
			"OPERLOGStamp=9999",
			"ATTPHOTOStamp=None",
			"ErrorDelay=30",
			"Delay=10",
			"TransTimes=00:00;14:05",
			"TransInterval=1",
			"TransFlag=TransData AttLog",
			"Realtime=1",
			"Encrypt=None",
		]
	)


def receive_data(device, args, body: str) -> str:
	table = (args.get("table") or "").upper()

	if table == "ATTLOG":
		records, truncated = parse_attlog(body)
		records, out_of_range = within_time_window(records)
		result = ingest_records(device.name, records)
		status = f"{now_datetime():%Y-%m-%d %H:%M:%S} push: {result['received']} received, {result['new']} new"
		if out_of_range:
			status += f", {out_of_range} ignored (timestamp out of range)"
		if truncated:
			status += f", only the first {MAX_ATTLOG_LINES} lines kept — run a Full Sync"
			frappe.log_error(
				title="ZKTeco push: too many punches in one request",
				message=f"Device {device.name} sent more than {MAX_ATTLOG_LINES} lines in one request; the rest were "
				"not stored. Run a Full Sync from the device to fetch them.",
			)
		values = {"last_sync_status": status}
		if args.get("Stamp") and not truncated:  # don't mark punches we dropped as received
			values["attlog_stamp"] = args.get("Stamp")
		frappe.db.set_value(DEVICE_DOCTYPE, device.name, values, update_modified=False)
		return f"OK: {len(records) + out_of_range}"

	if table == "OPTIONS" and body:
		frappe.db.set_value(DEVICE_DOCTYPE, device.name, "device_info", escape_html(body[:2000]), update_modified=False)

	# OPERLOG, ATTPHOTO, USERINFO, BIODATA ... are acknowledged but not needed for attendance.
	return "OK"


def parse_attlog(body: str) -> tuple[list[dict], bool]:
	"""Punches in an ATTLOG body (at most MAX_ATTLOG_LINES) and whether lines were cut off."""
	records = []
	lines = (body or "").splitlines()
	truncated = len(lines) > MAX_ATTLOG_LINES
	for line in lines[:MAX_ATTLOG_LINES]:
		m = ATTLOG_LINE.match(line)
		if not m:
			continue
		ts = m.group("ts").replace("T", " ")
		if len(ts) == 16:
			ts += ":00"
		records.append(
			{
				"user_id": m.group("pin"),
				"timestamp": ts,
				"punch_status": cint(m.group("state")),
				"verify_type": cint(m.group("verify")),
			}
		)
	return records, truncated


def within_time_window(records: list[dict]) -> tuple[list[dict], int]:
	"""Drop punches more than MAX_PUNCH_FUTURE ahead of now or older than MAX_PUNCH_AGE_DAYS."""
	now = now_datetime()
	earliest, latest = now - timedelta(days=MAX_PUNCH_AGE_DAYS), now + MAX_PUNCH_FUTURE
	kept = []
	for r in records:
		try:
			ts = get_datetime(r["timestamp"])
		except Exception:
			continue
		if earliest <= ts <= latest:
			kept.append(r)
	return kept, len(records) - len(kept)


def rate_limited(sn: str, ip: str) -> bool:
	"""Same counter pattern as frappe.rate_limiter, keyed by serial number + IP address."""
	key = frappe.cache.make_key(f"rl:iclock:{sn}:{ip}")
	if not frappe.cache.get(key):
		frappe.cache.setex(key, RATE_LIMIT_SECONDS, 0)
	return frappe.cache.incrby(key, 1) > RATE_LIMIT_REQUESTS


def pop_command(device) -> str:
	if not device.pending_command:
		return "OK"
	cmd_id = cint(device.command_id) + 1
	frappe.db.set_value(
		DEVICE_DOCTYPE,
		device.name,
		{"pending_command": None, "command_id": cmd_id},
		update_modified=False,
	)
	return f"C:{cmd_id}:{device.pending_command}\n"


def format_info(info: str) -> str:
	# INFO=Ver,UserCount,FPCount,AttCount,IP,FPVersion,FaceVersion,FaceCount,...
	labels = ["Firmware", "Users", "Fingerprints", "Attendance Records", "Device IP", "FP Algorithm", "Face Algorithm", "Face Templates"]
	parts = info.split(",")
	lines = [f"{label}: {value}" for label, value in zip(labels, parts) if value]
	return "\n".join(lines) or info[:2000]


def parse_ip_allowlist(text: str | None) -> list:
	"""Biometric Settings › Allowed IP Addresses → networks. Raises ValueError for a bad entry."""
	networks = []
	for entry in (text or "").replace(",", "\n").splitlines():
		entry = entry.strip()
		if entry:
			networks.append(ipaddress.ip_network(entry, strict=False))
	return networks


def ip_allowed(ip: str) -> bool:
	"""True unless Biometric Settings restricts Push devices to allowed IP addresses and `ip` is not one."""
	settings = frappe.get_cached_doc("Biometric Settings")
	if not settings.restrict_push_by_ip:
		return True
	try:
		address = ipaddress.ip_address(ip)
		return any(address in network for network in parse_ip_allowlist(settings.push_allowed_ips))
	except ValueError:
		return False


def remember_unknown_device(sn: str, ip: str, endpoint: str):
	if not re.fullmatch(r"[A-Za-z0-9_\-]{3,40}", sn):
		return
	unknown = frappe.cache.get_value(UNKNOWN_DEVICES_CACHE_KEY) or {}
	if sn not in unknown and len(unknown) >= 50:
		return
	unknown[sn] = {"ip": ip, "last_seen": str(now_datetime()), "endpoint": endpoint}
	frappe.cache.set_value(UNKNOWN_DEVICES_CACHE_KEY, unknown, expires_in_sec=7 * 24 * 3600)
