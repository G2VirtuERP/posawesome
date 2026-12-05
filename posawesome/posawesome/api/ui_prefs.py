# Copyright (c) 2026, Youssef Restom and contributors
# For license information, please see license.txt
"""My Settings on the POS (Menu > My Settings) and the POS brand.

Each user's screen preferences (top bar labels and style, button style,
keyboard shortcuts) are kept as the user default `posa_ui` (JSON), so they
follow the user to every till. The brand name and logo of the POS top bar come
from the single DocType POS G2Virtu Settings (System Manager)."""

import json
import re

import frappe
from frappe import _

PREFS_KEY = "posa_ui"
CHOICES = {
	"navLabels": ("both", "icon", "text"),
	"navStyle": ("outlined", "tonal", "text", "elevated"),
	"btnShape": ("default", "rounded", "pill", "square"),
	"btnCase": ("default", "normal"),
	"btnShadow": ("default", "flat", "raised"),
}
ACTIONS = {
	"search",
	"customer",
	"price_check",
	"edit_qty",
	"payments",
	"submit",
	"submit_print",
	"remove_first",
	"expand_first",
	"qty_up",
	"qty_down",
	"discount",
	"hold",
	"resume",
	"returns",
	"cancel",
	"hold_search",
}
# Ctrl / Alt / Shift + one key; F1..F12 alone. Shortcut checks are repeated on the till.
COMBO = re.compile(r"^(Ctrl\+)?(Alt\+)?(Shift\+)?([A-Z0-9]|F([1-9]|1[0-2])|\+|-|=|,|\.|/)$")
BLOCKED = {"Ctrl+W", "Ctrl+T", "Ctrl+N", "Ctrl+Shift+T", "Ctrl+Shift+N", "Ctrl+Shift+W", "F5", "Ctrl+R", "F12", "Ctrl+L"}


def clean_prefs(prefs):
	"""Only known keys and values; anything else is dropped (never trusted)."""
	if isinstance(prefs, str):
		try:
			prefs = json.loads(prefs or "{}")
		except ValueError:
			prefs = {}
	if not isinstance(prefs, dict):
		prefs = {}
	out = {}
	for key, allowed in CHOICES.items():
		v = prefs.get(key)
		if v in allowed and v != allowed[0]:
			out[key] = v
	keys = {}
	seen = {}
	for action, combo in (prefs.get("shortcuts") or {}).items():
		if action not in ACTIONS or not isinstance(combo, str):
			continue
		combo = combo.strip()
		has_mod = combo.startswith(("Ctrl+", "Alt+")) or re.match(r"^(Shift\+)?F([1-9]|1[0-2])$", combo)
		if not COMBO.match(combo) or combo in BLOCKED or not has_mod:
			frappe.throw(_("{0} cannot be used as a shortcut").format(combo))
		if combo in seen:
			frappe.throw(_("{0} is used for two actions").format(combo))
		seen[combo] = action
		keys[action] = combo
	if keys:
		out["shortcuts"] = keys
	return out


def _my_prefs():
	raw = frappe.defaults.get_user_default(PREFS_KEY)
	try:
		return clean_prefs(raw)
	except frappe.ValidationError:
		return {}


def get_brand():
	try:
		row = frappe.db.get_singles_dict("POS G2Virtu Settings") or {}
	except Exception:
		row = {}
	prefix = (row.get("brand_prefix") or "").strip()
	name = (row.get("brand_name") or "").strip()
	if not prefix and not name:
		prefix, name = "RMS", "G2Virtu"
	width = row.get("logo_width") or 32
	try:
		width = min(120, max(16, int(width)))
	except (TypeError, ValueError):
		width = 32
	return {"prefix": prefix, "name": name, "logo": row.get("brand_logo") or None, "logo_width": width}


def boot_session(bootinfo):
	"""Brand and the user's screen preferences reach the POS with the desk boot,
	so they are there at once (also when the installed app starts offline)."""
	if frappe.session.user == "Guest":
		return
	bootinfo.posa_brand = get_brand()
	bootinfo.posa_ui = _my_prefs()


@frappe.whitelist()
def get_my_settings():
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("Please log in"), frappe.PermissionError)
	u = frappe.db.get_value(
		"User",
		user,
		["name", "email", "first_name", "middle_name", "last_name", "full_name", "mobile_no", "user_image", "username"],
		as_dict=True,
	)
	return {"user": u, "prefs": _my_prefs(), "brand": get_brand()}


@frappe.whitelist(methods=["POST"])
def save_my_prefs(prefs):
	if frappe.session.user == "Guest":
		frappe.throw(_("Please log in"), frappe.PermissionError)
	clean = clean_prefs(prefs)
	frappe.defaults.set_user_default(PREFS_KEY, json.dumps(clean, sort_keys=True))
	return clean


@frappe.whitelist(methods=["POST"])
def update_my_profile(first_name, middle_name=None, last_name=None, mobile_no=None):
	"""A user changes only their own name and mobile number."""
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("Please log in"), frappe.PermissionError)
	first_name = (first_name or "").strip()
	if not first_name:
		frappe.throw(_("First Name is required"))
	doc = frappe.get_doc("User", user)
	doc.first_name = first_name[:140]
	doc.middle_name = (middle_name or "").strip()[:140] or None
	doc.last_name = (last_name or "").strip()[:140] or None
	doc.mobile_no = (mobile_no or "").strip()[:140] or None
	doc.flags.ignore_permissions = True  # own record only, these four fields only
	doc.save()
	return {"full_name": doc.full_name, "first_name": doc.first_name}
