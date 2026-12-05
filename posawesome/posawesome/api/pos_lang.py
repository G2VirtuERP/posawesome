# Copyright (c) 2026, Youssef Restom and contributors
# For license information, please see license.txt
"""POS display language (My Settings > Language).

English is the standard. Each POS Language has a code; the standard languages
bring their translations with the app (public/i18n/<code>.json, about 860 POS
texts). The rows of a POS Language change or add texts and are never touched
by an update. A user's choice is kept as the user default `posa_language`
(empty = English, or the POS Profile's Default Language)."""

import json
import os

import frappe
from frappe import _

USER_KEY = "posa_language"
I18N_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "public", "i18n")

# (name, native name, code, right to left)
STANDARD = [
	("Arabic", "العربية", "ar", 1),
	("Urdu", "اردو", "ur", 1),
	("Hindi", "हिन्दी", "hi", 0),
	("Tamil", "தமிழ்", "ta", 0),
	("Spanish", "Español", "es", 0),
	("German", "Deutsch", "de", 0),
	("Indonesian", "Bahasa Indonesia", "id", 0),
	("Swahili", "Kiswahili", "sw", 0),
	("Afrikaans", "Afrikaans", "af", 0),
	("Zulu", "isiZulu", "zu", 0),
	("French", "Français", "fr", 0),
	("Farsi", "فارسی", "fa", 1),
	("Portuguese", "Português", "pt", 0),
	("Italian", "Italiano", "it", 0),
	("Turkish", "Türkçe", "tr", 0),
	("Bosnian", "Bosanski", "bs", 0),
	("Russian", "Русский", "ru", 0),
]


def ensure_standard_languages():
	"""Create the standard languages that are missing (after migrate). Existing
	records are left alone, so the rows a user added stay."""
	if not frappe.db.table_exists("POS Language"):
		return
	for i, (name, native, code, rtl) in enumerate(STANDARD, start=1):
		if frappe.db.exists("POS Language", name):
			continue
		doc = frappe.get_doc(
			{
				"doctype": "POS Language",
				"language_name": name,
				"native_name": native,
				"language_code": code,
				"rtl": rtl,
				"is_standard": 1,
				"sort_order": i,
			}
		)
		doc.flags.ignore_permissions = True
		doc.insert()


def after_migrate():
	try:
		ensure_standard_languages()
	except Exception:
		frappe.log_error(frappe.get_traceback(), "POS Language setup")


def _languages():
	rows = frappe.get_all(
		"POS Language",
		filters={"disabled": 0},
		fields=["name", "language_name", "native_name", "language_code", "rtl", "is_standard", "modified"],
		order_by="sort_order asc, language_name asc",
	)
	for r in rows:
		r["has_file"] = os.path.exists(os.path.join(I18N_DIR, f"{r.language_code}.json"))
		r["version"] = str(r.pop("modified"))
	return rows


def _info(name):
	"""Name, code, rtl and version of a language, or None for English."""
	if not name or not frappe.db.exists("POS Language", {"name": name, "disabled": 0}):
		return None
	for r in _languages():
		if r.name == name:
			return {
				"name": r.name,
				"native_name": r.native_name or r.language_name,
				"code": r.language_code,
				"rtl": int(r.rtl or 0),
				"has_file": r.has_file,
				"version": r.version,
			}
	return None


def current_language(pos_profile=None):
	choice = frappe.defaults.get_user_default(USER_KEY)
	if choice == "English":
		return None
	if choice:
		return _info(choice)
	if pos_profile:
		default = frappe.db.get_value("POS Profile", pos_profile, "posa_default_language")
		return _info(default)
	return None


def boot_session(bootinfo):
	if frappe.session.user == "Guest":
		return
	try:
		bootinfo.posa_language = current_language()
		bootinfo.posa_language_choice = frappe.defaults.get_user_default(USER_KEY) or None
	except Exception:
		bootinfo.posa_language = None


@frappe.whitelist()
def get_languages(pos_profile=None):
	"""Languages a user can choose (English first) and the one in use."""
	langs = [{"name": "English", "native_name": "English", "language_code": "en", "rtl": 0, "has_file": True}]
	langs += _languages()
	return {"languages": langs, "current": current_language(pos_profile), "choice": frappe.defaults.get_user_default(USER_KEY) or None}


@frappe.whitelist()
def get_overrides(language):
	"""The rows of a POS Language: {English text: translation}."""
	if not frappe.db.exists("POS Language", {"name": language, "disabled": 0}):
		return {}
	rows = frappe.get_all(
		"POS Language Translation",
		filters={"parent": language, "parenttype": "POS Language"},
		fields=["source_text", "translated_text"],
		order_by="idx asc",
	)
	return {r.source_text.strip(): r.translated_text for r in rows if r.source_text and r.translated_text}


@frappe.whitelist(methods=["POST"])
def set_my_language(language=None):
	"""Save the user's POS language ("English" or empty = English)."""
	if frappe.session.user == "Guest":
		frappe.throw(_("Please log in"), frappe.PermissionError)
	language = (language or "").strip() or "English"
	if language != "English" and not frappe.db.exists("POS Language", {"name": language, "disabled": 0}):
		frappe.throw(_("Language {0} is not available").format(language))
	frappe.defaults.set_user_default(USER_KEY, language)
	return _info(language) if language != "English" else None


@frappe.whitelist()
def get_standard_texts():
	"""The English texts of the POS (for translators): one per line."""
	path = os.path.join(I18N_DIR, "source.json")
	if not os.path.exists(path):
		return []
	with open(path, encoding="utf-8") as fh:
		return json.load(fh)
