# Copyright (c) 2026, Youssef Restom and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document

CODE = re.compile(r"^[a-z]{2,3}(-[A-Za-z]{2,4})?$")
PH = re.compile(r"\{\d+\}")


class POSLanguage(Document):
	def validate(self):
		self.language_code = (self.language_code or "").strip()
		if not CODE.match(self.language_code):
			frappe.throw(_("Language Code must look like ur, ar or pt-BR"))
		seen = set()
		for row in self.translations or []:
			src = (row.source_text or "").strip()
			if src in seen:
				frappe.throw(_("Row {0}: {1} is in the table twice").format(row.idx, src))
			seen.add(src)
			if row.translated_text and sorted(PH.findall(src)) != sorted(PH.findall(row.translated_text)):
				frappe.throw(_("Row {0}: the translation must keep the same {{0}}, {{1}} ... as the English text").format(row.idx))

	def on_update(self):
		# open tills fetch the new texts at their next start
		frappe.cache.delete_value("posa_lang_list")

	def on_trash(self):
		if self.is_standard and not (frappe.flags.in_migrate or frappe.flags.in_install):
			frappe.throw(_("Standard languages cannot be deleted. Tick Disabled instead."))
