"""Closing shift fields (POS Profile > Shift and Cash, POS Payment Method).

Creates only the fields that are missing: a site where they were already made
(by hand or by an earlier version) keeps them exactly as they are.
- posa_submit_closing_shift: Submit Closing Shift from POS (off = draft, the standard)
- series_settlement_accounts / series_transfer_cash: Journal Entry series of the
  Settlement and Transfer Cash Amount journal entries
- settlement_accounts (POS Payment Method): Settlement Account"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

FIELDS = {
    "POS Profile": [
        {
            "fieldname": "posa_submit_closing_shift",
            "fieldtype": "Check",
            "label": "Submit Closing Shift from POS",
            "default": "0",
            "description": "Off (standard): Close Shift on the POS saves the POS Closing Shift as a draft and a manager submits it from the desk. On: Close Shift submits it at once.",
            "insert_after": "hide_sale_amount"
        },
        {
            "fieldname": "series_settlement_accounts",
            "fieldtype": "Select",
            "label": "Settlement Journal Series",
            "description": "Naming series of the Settlement Journal Entry made from a POS Closing Shift (shortage / excess). Empty = the Journal Entry default.",
            "insert_after": "posa_cash_mode_of_payment"
        },
        {
            "fieldname": "series_transfer_cash",
            "fieldtype": "Select",
            "label": "Cash Transfer Journal Series",
            "description": "Naming series of the Transfer Cash Amount Journal Entry (Bank Entry) made from a POS Closing Shift. Empty = the Journal Entry default.",
            "insert_after": "series_settlement_accounts"
        }
    ],
    "POS Payment Method": [
        {
            "fieldname": "settlement_accounts",
            "fieldtype": "Link",
            "options": "Account",
            "label": "Settlement Account",
            "insert_after": "mode_of_payment",
            "in_list_view": 1,
            "columns": 2,
            "description": "Account for the shortage or excess of this payment method, used by Create Settlement Journal Entry on a submitted POS Closing Shift."
        }
    ]
}


def execute():
    missing = {}
    for dt, fields in FIELDS.items():
        meta = frappe.get_meta(dt)
        for df in fields:
            if meta.has_field(df["fieldname"]) or frappe.db.exists("Custom Field", {"dt": dt, "fieldname": df["fieldname"]}):
                continue
            missing.setdefault(dt, []).append(dict(df))
    if missing:
        create_custom_fields(missing, update=False)
