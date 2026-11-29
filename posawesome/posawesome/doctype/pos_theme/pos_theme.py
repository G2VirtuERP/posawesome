# Copyright (c) 2026, Youssef Restom and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document

HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
COLOUR_FIELDS = ["primary_color", "secondary_color", "accent_color", "success_color", "info_color", "warning_color", "error_color", "background_color", "surface_color", "panel_color", "total_color", "navbar_color"]


class POSTheme(Document):
	def validate(self):
		if self.is_standard and not (frappe.flags.in_import or frappe.flags.in_migrate or frappe.flags.in_install):
			if not self.is_new() and self.has_value_changed_any():
				frappe.throw(_("Standard themes are restored by each update. Use Duplicate to make your own version."))
		for f in COLOUR_FIELDS:
			v = (self.get(f) or "").strip()
			if not HEX.match(v):
				frappe.throw(_("{0} must be a colour like #1976D2").format(self.meta.get_label(f)))
			self.set(f, v.upper())

	def has_value_changed_any(self):
		before = self.get_doc_before_save()
		if not before:
			return False
		keep = ("modified", "modified_by", "idx")
		return any(
			self.get(df.fieldname) != before.get(df.fieldname)
			for df in self.meta.fields
			if df.fieldname not in keep and df.fieldtype not in ("Section Break", "Column Break", "HTML")
		)

	def on_trash(self):
		if self.is_standard and not (frappe.flags.in_migrate or frappe.flags.in_install):
			frappe.throw(_("Standard themes cannot be deleted. Remove them from the POS Profile list instead."))
