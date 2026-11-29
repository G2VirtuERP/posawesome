# Copyright (c) 2026, Youssef Restom and contributors
# For license information, please see license.txt
"""POS Themes (POS Profile > Screen and Search > Themes).

The POS Profile switches themes on, sets the default theme and which themes
users may choose. Each user's choice is kept as the user default `posa_theme`
(so it follows the user to any till) and every change is recorded in POS Theme
Log."""

import frappe
from frappe import _
from frappe.utils import cint, now_datetime

from posawesome.posawesome.api.offline import check_profile_access

USER_KEY = "posa_theme"
DEFAULT = "Default"
COLOUR_FIELDS = (
	"primary_color",
	"secondary_color",
	"accent_color",
	"success_color",
	"info_color",
	"warning_color",
	"error_color",
	"background_color",
	"surface_color",
	"panel_color",
	"total_color",
	"navbar_color",
)


def _settings(profile_name):
	row = frappe.db.get_value(
		"POS Profile", profile_name, ["posa_enable_themes", "posa_default_theme"], as_dict=True
	) or {}
	allowed = frappe.get_all(
		"POS Profile Theme",
		filters={"parent": profile_name, "parenttype": "POS Profile", "parentfield": "posa_allowed_themes"},
		pluck="theme",
		order_by="idx asc",
	)
	return cint(row.get("posa_enable_themes")), row.get("posa_default_theme") or None, allowed


def _theme_rows(names=None):
	filters = {"disabled": 0}
	if names is not None:
		if not names:
			return []
		filters["name"] = ["in", list(names)]
	return frappe.get_all(
		"POS Theme",
		filters=filters,
		fields=["name", "theme_name", "is_dark", "description", "sort_order", *COLOUR_FIELDS],
		order_by="sort_order asc, theme_name asc",
	)


def _available(profile_name):
	"""(enabled, default theme name or None, list of theme dicts users may choose)."""
	enabled, default, allowed = _settings(profile_name)
	if not enabled:
		return 0, None, []
	if default and not frappe.db.exists("POS Theme", {"name": default, "disabled": 0}):
		default = None
	if allowed:
		names = set(allowed)
		if default:
			names.add(default)
		elif frappe.db.exists("POS Theme", DEFAULT):
			names.add(DEFAULT)
		themes = _theme_rows(names)
	else:
		themes = _theme_rows()
	return 1, default, themes


def _user_choice():
	return frappe.defaults.get_user_default(USER_KEY) or None


@frappe.whitelist()
def get_themes(pos_profile):
	"""Themes this user may pick on this POS Profile, the profile default and the
	user's current theme. Nothing when themes are switched off."""
	name = check_profile_access(pos_profile)
	enabled, default, themes = _available(name)
	if not enabled:
		return {"enabled": 0, "default": None, "current": None, "themes": []}
	names = {t.name for t in themes}
	choice = _user_choice()
	current = choice if choice in names else (default if default in names else None)
	return {"enabled": 1, "default": default, "current": current, "themes": themes}


@frappe.whitelist(methods=["POST"])
def set_theme(pos_profile, theme, device_id=None):
	"""Save the user's theme and record the change in POS Theme Log."""
	name = check_profile_access(pos_profile)
	enabled, default, themes = _available(name)
	if not enabled:
		frappe.throw(_("Themes are not enabled on POS Profile {0}").format(name))
	names = {t.name for t in themes}
	if theme not in names:
		frappe.throw(_("Theme {0} is not available on POS Profile {1}").format(theme, name), frappe.PermissionError)
	old = _user_choice()
	if old not in names:
		old = default if default in names else None
	if old != theme:
		frappe.defaults.set_user_default(USER_KEY, theme)
		log = frappe.get_doc(
			{
				"doctype": "POS Theme Log",
				"user": frappe.session.user,
				"pos_profile": name,
				"device_id": (str(device_id)[:140] if device_id else None),
				"old_theme": old,
				"new_theme": theme,
				"changed_on": now_datetime(),
			}
		)
		log.insert(ignore_permissions=True)
	return {"current": theme}

