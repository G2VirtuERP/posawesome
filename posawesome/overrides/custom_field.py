import frappe
from frappe.custom.doctype.custom_field.custom_field import CustomField

# Optional checkbox on System Settings (a site's own custom field): when it is
# ticked, new Custom Fields get their fieldname without the "custom_" prefix.
STRIP_SETTING = "remove_custom__on_custom_field"


def _strip_custom_prefix():
	"""True only when the System Settings checkbox exists and is ticked.

	On a new site (bench new-site / reinstall) the checkbox does not exist yet
	while the app's own custom fields are being imported, so this must never
	fail: it just answers False and the standard fieldname is kept."""
	try:
		if not frappe.get_meta("System Settings").has_field(STRIP_SETTING):
			return False
		return bool(frappe.db.get_single_value("System Settings", STRIP_SETTING))
	except Exception:
		return False


class CustomCustomField(CustomField):
	def set_fieldname(self):
		super().set_fieldname()

		if not _strip_custom_prefix():
			return

		prefix = "custom_"
		if self.fieldname and self.fieldname.startswith(prefix):
			self.fieldname = self.fieldname[len(prefix) :]
