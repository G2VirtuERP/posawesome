# Copyright (c) 2026, Youssef Restom and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class POSG2VirtuSettings(Document):
	def validate(self):
		for f in ("brand_prefix", "brand_name"):
			self.set(f, (self.get(f) or "").strip()[:40])
		if self.logo_width and not (16 <= int(self.logo_width) <= 120):
			frappe.throw(frappe._("Logo Width must be between 16 and 120 pixels"))

	def on_update(self):
		# every desk session gets the brand at boot (api/ui_prefs.boot_brand)
		frappe.clear_cache()
