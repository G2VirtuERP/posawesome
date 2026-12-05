# Copyright (c) 2026, Youssef Restom and contributors
# For license information, please see license.txt
"""The app's Custom Fields (POS Profile, Sales Invoice, Item, Customer ...).

They used to be fixtures. Frappe imports every fixture on every migrate with
force=True: each field is deleted, inserted again, its doctype's fields are
validated and the table is compared with the database. For ~500 fields (about
360 on POS Profile) that made "Syncing fixtures..." take minutes.

Now they live in posawesome/setup/custom_field.json and this module writes only
what is new or changed, then refreshes each changed doctype once. On a site where
nothing changed, migrate does no writes at all here.

The result is the same as the fixture import: a field that exists is brought back
to the app's definition (as the fixture import did), a new field is created, and
fields of the site that are not in the file are left alone."""

import json
import os
from decimal import Decimal

import frappe

FILE = os.path.join(os.path.dirname(__file__), "setup", "custom_field.json")

# kept on insert but not compared: set by Frappe itself, not a field's definition
NOT_COMPARED = {"is_system_generated", "module"}


def _load():
	with open(FILE, encoding="utf-8") as fh:
		return json.load(fh)


def _norm(value):
	"""Compare like the database stores it: None == "", 1 == 1.0 == "1"."""
	if value is None:
		return ""
	if isinstance(value, bool):
		return str(int(value))
	if isinstance(value, (int, float, Decimal)):
		f = float(value)
		return str(int(f)) if f.is_integer() else repr(f)
	return str(value)


def sync_custom_fields(verbose=True):
	"""Create the missing fields and update the changed ones. Returns counts."""
	records = _load()
	columns = {df.fieldname for df in frappe.get_meta("Custom Field").fields}
	names = [r["name"] for r in records]
	existing = {
		r.name: r
		for r in frappe.get_all("Custom Field", filters={"name": ("in", names)}, fields=["*"])
	}

	added, updated, unchanged = 0, 0, 0
	changed_doctypes = set()
	frappe.flags.in_create_custom_fields = True  # refresh each doctype once, at the end
	try:
		for rec in records:
			data = {k: v for k, v in rec.items() if k in columns}
			current = existing.get(rec["name"])
			if not current:
				# same field under another record name (made by hand before): update that one
				other = frappe.db.get_value(
					"Custom Field", {"dt": rec["dt"], "fieldname": rec["fieldname"]}, "name"
				)
				if other:
					current = frappe.get_all("Custom Field", filters={"name": other}, fields=["*"])[0]

			if not current:
				doc = frappe.get_doc({"doctype": "Custom Field", **data})
				doc.flags.ignore_permissions = True
				doc.insert()
				added += 1
				changed_doctypes.add(rec["dt"])
				continue

			diff = {
				k: v
				for k, v in data.items()
				if k not in NOT_COMPARED and _norm(current.get(k)) != _norm(v)
			}
			if not diff:
				unchanged += 1
				continue
			doc = frappe.get_doc("Custom Field", current.name)
			doc.update(diff)
			doc.flags.ignore_permissions = True
			doc.save()
			updated += 1
			changed_doctypes.add(rec["dt"])

		for dt in sorted(changed_doctypes):
			frappe.clear_cache(doctype=dt)
			frappe.db.updatedb(dt)
	finally:
		frappe.flags.in_create_custom_fields = False

	if changed_doctypes:
		frappe.db.commit()
	if verbose:
		print(f"POS G2Virtu custom fields: {added} added, {updated} updated, {unchanged} unchanged")
	return {"added": added, "updated": updated, "unchanged": unchanged}


def after_migrate():
	sync_custom_fields()


def after_install():
	sync_custom_fields()
