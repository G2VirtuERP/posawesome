# -*- coding: utf-8 -*-
# Copyright (c) 2020, Youssef Restom and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
import json
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt


class POSClosingShift(Document):
    def validate(self):
        user = frappe.get_all(
            "POS Closing Shift",
            filters={
                "user": self.user,
                "docstatus": 1,
                "pos_opening_shift": self.pos_opening_shift,
                "name": ["!=", self.name],
            },
        )

        if user:
            frappe.throw(
                _(
                    "POS Closing Shift {} against {} between selected period".format(
                        frappe.bold("already exists"), frappe.bold(self.user)
                    )
                ),
                title=_("Invalid Period"),
            )

        if (
            frappe.db.get_value("POS Opening Shift", self.pos_opening_shift, "status")
            != "Open"
            and self.is_new()
        ):
            frappe.throw(
                _("Selected POS Opening Shift should be open."),
                title=_("Invalid Opening Entry"),
            )
        self.validate_offline_invoices()
        self.update_payment_reconciliation()

    def validate_offline_invoices(self):
        """Invoices taken offline during this shift must reach the server before
        the shift is closed, otherwise the cash count would not match."""
        try:
            from posawesome.posawesome.api.offline import check_pending_before_closing
        except ImportError:
            return  # a version without offline mode

        pending = check_pending_before_closing(self.pos_opening_shift)
        if not pending:
            return
        waiting = [p.name for p in pending if p.status in ("Queued", "Processing")]
        failed = [p.name for p in pending if p.status == "Failed"]
        if waiting:
            frappe.throw(
                _("{0} offline invoice(s) of this shift are still being synced. Please wait and try again.").format(
                    len(waiting)
                ),
                title=_("Offline Invoices Pending"),
            )
        if failed and self.docstatus == 1:
            frappe.throw(
                _("{0} offline invoice(s) of this shift failed to sync: {1}. Fix them in POS Offline Invoice first.").format(
                    len(failed), ", ".join(failed[:10])
                ),
                title=_("Offline Invoices Failed"),
            )

    def update_payment_reconciliation(self):
        precision = (
            cint(frappe.db.get_single_value("System Settings", "currency_precision")) or 3
        )
        total_expense = flt(sum(frappe.get_all("POS Expense Invoice", filters={"pos_opening_shift": self.pos_opening_shift, "docstatus": 1}, pluck="total_expense"))) or 0  # v16 rejects "sum(...)" string fields

        for d in self.payment_reconciliation:
            d.difference = +flt(d.closing_amount, precision) + flt(total_expense, precision) - flt(
                d.expected_amount, precision
            )

    # change the opening shift status to Closed when the closing shift is saved
    # (also as a draft), so the till asks for a new opening shift.
    def on_update(self):
        if self.docstatus == 0 and self.pos_opening_shift:
            opening_entry = frappe.get_doc(
                "POS Opening Shift",
                self.pos_opening_shift
            )

            if (
                opening_entry.status != "Closed"
                or opening_entry.pos_closing_shift != self.name
            ):
                opening_entry.pos_closing_shift = self.name
                opening_entry.status = "Closed"
                opening_entry.save(ignore_permissions=True)

    def on_submit(self):
        opening_entry = frappe.get_doc("POS Opening Shift", self.pos_opening_shift)
        opening_entry.pos_closing_shift = self.name
        opening_entry.set_status()
        self.delete_draft_invoices()
        opening_entry.save()

    def delete_draft_invoices(self):
        if frappe.get_value("POS Profile", self.pos_profile, "posa_allow_delete"):
            data = frappe.db.sql(
                """
                select
                    name
                from
                    `tabSales Invoice`
                where
                    docstatus = 0 and posa_is_printed = 0 and posa_pos_opening_shift = %s
                """,
                (self.pos_opening_shift),
                as_dict=1,
            )

            for invoice in data:
                frappe.delete_doc("Sales Invoice", invoice.name, force=1)

    @frappe.whitelist()
    def get_payment_reconciliation_details(self):
        currency = frappe.get_cached_value("Company", self.company, "default_currency")
        return frappe.render_template(
            "posawesome/posawesome/doctype/pos_closing_shift/closing_shift_details.html",
            {"data": self, "currency": currency},
        )


@frappe.whitelist()
def get_cashiers(doctype, txt, searchfield, start, page_len, filters):
    cashiers_list = frappe.get_all("POS Profile User", filters=filters, fields=["user"])
    return [c["user"] for c in cashiers_list]


@frappe.whitelist()
def get_pos_invoices(pos_opening_shift):
    submit_printed_invoices(pos_opening_shift)
    data = frappe.db.sql(
        """
	select
		name
	from
		`tabSales Invoice`
	where
		docstatus = 1 and posa_pos_opening_shift = %s
	""",
        (pos_opening_shift),
        as_dict=1,
    )

    data = [frappe.get_doc("Sales Invoice", d.name).as_dict() for d in data]

    return data


@frappe.whitelist()
def get_pos_expense_invoice(pos_opening_shift):
    data = frappe.db.sql(
        """
	select
		name, date, total_expense
	from
		`tabPOS Expense Invoice`
	where
		docstatus = 1 and pos_opening_shift = %s
	""",
        (pos_opening_shift),
        as_dict=1,
    )

    return data


@frappe.whitelist()
def get_payments_entries(pos_opening_shift):
    """Payment Entries made from the POS in this shift. Money received
    (Receive) adds to the expected amount of its mode of payment; money paid
    out of the till (Pay, e.g. to a supplier) is returned negative, so it is
    taken off."""
    rows = frappe.get_all(
        "Payment Entry",
        filters={
            "docstatus": 1,
            "reference_no": pos_opening_shift,
            "payment_type": ["in", ["Receive", "Pay"]],
        },
        fields=[
            "name",
            "mode_of_payment",
            "paid_amount",
            "reference_no",
            "posting_date",
            "party_type",
            "party",
            "payment_type",
        ],
        order_by="creation asc",
    )
    for row in rows:
        if row.payment_type == "Pay":
            row.paid_amount = -abs(flt(row.paid_amount))
    return rows


@frappe.whitelist()
def make_closing_shift_from_opening(opening_shift):
    opening_shift = json.loads(opening_shift)
    submit_printed_invoices(opening_shift.get("name"))
    closing_shift = frappe.new_doc("POS Closing Shift")
    closing_shift.pos_opening_shift = opening_shift.get("name")
    closing_shift.period_start_date = opening_shift.get("period_start_date")
    closing_shift.period_end_date = frappe.utils.get_datetime()
    closing_shift.pos_profile = opening_shift.get("pos_profile")
    closing_shift.user = opening_shift.get("user")
    closing_shift.company = opening_shift.get("company")
    closing_shift.grand_total = 0
    closing_shift.net_total = 0
    closing_shift.total_quantity = 0
    closing_shift.total_return = 0
    closing_shift.return_not_paid = 0
    closing_shift.total_return_invoices = 0
    closing_shift.discount_on_items = 0
    closing_shift.discount_on_invoice = 0
    closing_shift.total_discount = 0

    invoices = get_pos_invoices(opening_shift.get("name"))

    pos_transactions = []
    taxes = []
    payments = []
    pos_payments_table = []
    for detail in opening_shift.get("balance_details"):
        payments.append(
            frappe._dict(
                {
                    "mode_of_payment": detail.get("mode_of_payment"),
                    "opening_amount": detail.get("amount") or 0,
                    "expected_amount": detail.get("amount") or 0,
                }
            )
        )

    for denomination in opening_shift.get("denomination_details", []):
        closing_shift.append("denomination_details", {
            "currency": denomination.get("currency"),
            "mode_of_denomination": denomination.get("mode_of_denomination"),
            "opening_qty": denomination.get("qty"),
            "opening_cash": denomination.get("amount")
        })

    for d in invoices:
        items_discount = 0

        items = d.get('items')
        #if items:
        for item in items:
            items_discount += flt(item.get('discount_amount', 0))

        pos_transactions.append(
            frappe._dict(
                {
                    "sales_invoice": d.name,
                    "posting_date": d.posting_date,
                    "grand_total": d.grand_total,
                    "customer": d.customer,
                    "discount_amount": d.discount_amount,
                    "items_discount": items_discount,
                }
            )
        )
        closing_shift.grand_total += flt(d.grand_total)
        closing_shift.net_total += flt(d.net_total)
        closing_shift.total_quantity += flt(d.total_qty)

        discount_on_items = 0
        discount_on_invoice = flt(d.discount_amount)

        items = d.get('items')
        if items:
            for item in items:
                discount_on_items += flt(item.get('discount_amount', 0))

        closing_shift.discount_on_items += discount_on_items
        closing_shift.discount_on_invoice += discount_on_invoice
        closing_shift.total_discount += (discount_on_items + discount_on_invoice)

        if d.is_return == 1:
            closing_shift.total_return += flt(d.grand_total)
            closing_shift.total_return_invoices += 1
        if d.is_return == 1 and d.is_pos == 0:
            closing_shift.return_not_paid += flt(d.grand_total)

        for t in d.taxes:
            existing_tax = [
                tx
                for tx in taxes
                if tx.account_head == t.account_head and tx.rate == t.rate
            ]
            if existing_tax:
                existing_tax[0].amount += flt(t.tax_amount)
            else:
                taxes.append(
                    frappe._dict(
                        {
                            "account_head": t.account_head,
                            "rate": t.rate,
                            "amount": t.tax_amount,
                        }
                    )
                )

        for p in d.payments:
            existing_pay = [
                pay for pay in payments if pay.mode_of_payment == p.mode_of_payment
            ]
            if existing_pay:
                cash_mode_of_payment = frappe.get_value(
                    "POS Profile",
                    opening_shift.get("pos_profile"),
                    "posa_cash_mode_of_payment",
                )
                if not cash_mode_of_payment:
                    cash_mode_of_payment = "Cash"
                #if existing_pay[0].mode_of_payment == cash_mode_of_payment:
                #    amount = p.amount - d.change_amount
                posa_allow_received_advance = d.get("posa_allow_received_advance")

                if existing_pay[0].mode_of_payment == cash_mode_of_payment:
                    if posa_allow_received_advance:
                        # Advance kept, no cash returned
                        amount = p.amount
                    else:
                        # Normal change returned
                        amount = p.amount - d.change_amount
                else:
                    amount = p.amount
                existing_pay[0].expected_amount += flt(amount)
            else:
                payments.append(
                    frappe._dict(
                        {
                            "mode_of_payment": p.mode_of_payment,
                            "opening_amount": 0,
                            "expected_amount": p.amount,
                        }
                    )
                )

    pos_payments = get_payments_entries(opening_shift.get("name"))

    for py in pos_payments:
        pos_payments_table.append(
            frappe._dict(
                {
                    "payment_entry": py.name,
                    "mode_of_payment": py.mode_of_payment,
                    "paid_amount": py.paid_amount,
                    "posting_date": py.posting_date,
                    "payment_type": py.payment_type,
                    "party_type": py.party_type,
                    "party": py.party,
                    "customer": py.party if py.party_type == "Customer" else None,
                }
            )
        )
        existing_pay = [
            pay for pay in payments if pay.mode_of_payment == py.mode_of_payment
        ]
        if existing_pay:
            existing_pay[0].expected_amount += flt(py.paid_amount)
        else:
            payments.append(
                frappe._dict(
                    {
                        "mode_of_payment": py.mode_of_payment,
                        "opening_amount": 0,
                        "expected_amount": py.paid_amount,
                    }
                )
            )

    closing_shift.set("pos_transactions", pos_transactions)
    closing_shift.set("payment_reconciliation", payments)
    closing_shift.set("taxes", taxes)
    closing_shift.set("pos_payments", pos_payments_table)

    # supermarket (POS Profile > Supermarket): cash pickups / cash in / out
    # change the expected cash. Nothing changes while it is switched off.
    try:
        from posawesome.posawesome.api.supermarket import add_to_closing
    except ImportError:
        add_to_closing = None  # a version without the supermarket features
    if add_to_closing:
        closing_shift = add_to_closing(closing_shift)

    return closing_shift

def submit_from_pos(pos_profile):
    """POS Profile > Shift and Cash > Submit Closing Shift from POS.
    Off (standard): the closing shift is saved as a draft and a manager submits it
    from the desk. On: it is submitted at once."""
    if not pos_profile:
        return False
    try:
        return bool(cint(frappe.db.get_value("POS Profile", pos_profile, "posa_submit_closing_shift")))
    except Exception:
        # field not there yet (before migrate): keep the draft behaviour
        return False


@frappe.whitelist()
def submit_closing_shift(closing_shift):
    closing_shift = json.loads(closing_shift)
    closing_shift_doc = frappe.get_doc(closing_shift)
    closing_shift_doc.flags.ignore_permissions = True

    if closing_shift_doc.is_new():
        closing_shift_doc.insert(ignore_permissions=True)
    else:
        closing_shift_doc.save(ignore_permissions=True)

    if submit_from_pos(closing_shift_doc.pos_profile):
        closing_shift_doc.flags.ignore_permissions = True
        closing_shift_doc.submit()

    return closing_shift_doc.name


def submit_printed_invoices(pos_opening_shift):
    invoices_list = frappe.get_all(
        "Sales Invoice",
        filters={
            "posa_pos_opening_shift": pos_opening_shift,
            "docstatus": 0,
            "posa_is_printed": 1,
        },
    )
    for invoice in invoices_list:
        invoice_doc = frappe.get_doc("Sales Invoice", invoice.name)
        invoice_doc.submit()


@frappe.whitelist()
def check_open_invoices(pos_opening_shift):
    open_invoices = frappe.get_list('Sales Invoice', filters={
        'posa_pos_opening_shift': pos_opening_shift,
        'docstatus': 0
    })

    if open_invoices:
        return {
            "status": "error",
            "message": _("Please close all open invoices before closing the shift."),
            "open_invoices": open_invoices
        }
    else:
        return {
            "status": "success"
        }


# POS Closing Shift Settlement

def get_pos_settlement_accounts(pos_profile):
    payment_methods = frappe.get_all(
        "POS Payment Method",
        filters={
            "parent": pos_profile,
            "parenttype": "POS Profile",
            "parentfield": "payments",
        },
        fields=[
            "mode_of_payment",
            "settlement_accounts",
        ],
    )

    return {
        row.mode_of_payment: row.settlement_accounts
        for row in payment_methods
        if row.settlement_accounts
    }

def get_profile_series(pos_profile, fieldname):
    """Journal Entry naming series chosen on the POS Profile, or None to keep
    the Journal Entry default."""
    series = frappe.db.get_value("POS Profile", pos_profile, fieldname)
    return (series or "").strip() or None

@frappe.whitelist()
def get_closing_settlement_data(closing_shift):
    doc = frappe.get_doc("POS Closing Shift", closing_shift)

    if doc.docstatus != 1:
        frappe.throw(_("POS Closing Shift must be submitted."))

    if doc.settlement_journal_entry:
        return {
            "journal_entry": doc.settlement_journal_entry,
            "rows": []
        }

    settlement_accounts = get_pos_settlement_accounts(
        doc.pos_profile
    )

    rows = []

    for payment in doc.payment_reconciliation:
        difference = flt(payment.difference, 2)

        if not difference:
            continue

        settlement_account = settlement_accounts.get(
            payment.mode_of_payment
        )

        if not settlement_account:
            frappe.throw(
                _("Settlement Account is not configured for {0} in POS Profile {1}").format(
                    payment.mode_of_payment,
                    doc.pos_profile
                )
            )

        rows.append({
            "mode_of_payment": payment.mode_of_payment,
            "difference": difference,
            "settlement_account": settlement_account,
            "settlement_amount": abs(difference),
            "type": "Excess" if difference > 0 else "Shortage"
        })

    return {
        "journal_entry": None,
        "rows": rows
    }


@frappe.whitelist()
def create_closing_settlement_journal(
    closing_shift,
    settlement_rows
):
    settlement_rows = json.loads(settlement_rows)

    doc = frappe.get_doc("POS Closing Shift", closing_shift)

    if doc.docstatus != 1:
        frappe.throw(_("POS Closing Shift must be submitted."))

    if doc.settlement_journal_entry:
        frappe.throw(
            _("Settlement Journal Entry already exists: {0}").format(
                doc.settlement_journal_entry
            )
        )

    if not settlement_rows:
        frappe.throw(_("No settlement amounts provided."))

    settlement_accounts = get_pos_settlement_accounts(
        doc.pos_profile
    )

    original_rows = {
        row.mode_of_payment: row
        for row in doc.payment_reconciliation
    }

    je = frappe.new_doc("Journal Entry")
    je.voucher_type = "Journal Entry"
    je.company = doc.company
    je.posting_date = doc.posting_date
    series = get_profile_series(doc.pos_profile, "series_settlement_accounts")
    if series:
        je.naming_series = series

    total_rows = 0
    processed_modes = set()

    for row in settlement_rows:
        mode = row.get("mode_of_payment")

        if mode in processed_modes:
            frappe.throw(
                _("Duplicate payment mode: {0}").format(mode)
            )

        processed_modes.add(mode)

        if mode not in original_rows:
            frappe.throw(_("Invalid payment mode: {0}").format(mode))

        original = original_rows[mode]
        difference = flt(original.difference, 2)
        amount = flt(row.get("settlement_amount"), 2)

        if not difference:
            frappe.throw(
                _("No outstanding difference for {0}.").format(mode)
            )

        if amount <= 0:
            frappe.throw(
                _("Settlement amount must be greater than zero for {0}.").format(mode)
            )

        if amount > abs(difference):
            frappe.throw(
                _("Settlement amount cannot exceed the difference for {0}.").format(
                    mode
                )
            )

        # Fetch settlement account from POS Profile.
        settlement_account = settlement_accounts.get(mode)

        if not settlement_account:
            frappe.throw(
                _("Settlement Account is not configured for {0} in POS Profile {1}").format(
                    mode,
                    doc.pos_profile
                )
            )

        # Get counterpart account from Mode of Payment.
        counterpart_account = frappe.db.get_value(
            "Mode of Payment Account",
            {
                "parent": mode,
                "company": doc.company
            },
            "default_account"
        )

        if not counterpart_account:
            frappe.throw(
                _("Please configure the default account for Mode of Payment {0}.").format(
                    mode
                )
            )

        # Validate settlement account.
        if not frappe.db.exists(
            "Account",
            {
                "name": settlement_account,
                "company": doc.company,
                "is_group": 0
            }
        ):
            frappe.throw(
                _("Invalid settlement account {0} for company {1}.").format(
                    settlement_account,
                    doc.company
                )
            )

        # Validate counterpart account.
        if not frappe.db.exists(
            "Account",
            {
                "name": counterpart_account,
                "company": doc.company,
                "is_group": 0
            }
        ):
            frappe.throw(
                _("Invalid counterpart account {0} for {1}.").format(
                    counterpart_account,
                    mode
                )
            )

        # Shortage = Debit settlement account.
        # Excess = Credit settlement account.

        if difference > 0:
            debit_account = counterpart_account
            credit_account = settlement_account
        else:
            debit_account = settlement_account
            credit_account = counterpart_account

        # Automatic row-level remarks
        row_remarks = _(
            "POS Closing Shift: {0} | User: {1} | "
            "Payment Mode: {2} | {3} | Posting Date: {4}"
        ).format(
            doc.name,
            doc.user,
            mode,
            "Excess" if difference > 0 else "Shortage",
            doc.posting_date
        )

        je.append("accounts", {
            "account": debit_account,
            "debit_in_account_currency": amount,
            "credit_in_account_currency": 0,
            "user_remark": row_remarks
        })

        je.append("accounts", {
            "account": credit_account,
            "debit_in_account_currency": 0,
            "credit_in_account_currency": amount,
            "user_remark": row_remarks
        })

        total_rows += 1

    if not total_rows:
        frappe.throw(_("No valid settlement amounts entered."))

    je.user_remark = _(
        "POS Closing Shift Settlement: {0}\n"
        "Cashier/User: {1}\n"
        "POS Profile: {2}\n"
        "Posting Date: {3}"
    ).format(
        doc.name,
        doc.user,
        doc.pos_profile,
        doc.posting_date
    )

    je.insert(ignore_permissions=True)
    je.submit()

    frappe.db.set_value(
        "POS Closing Shift",
        doc.name,
        "settlement_journal_entry",
        je.name,
        update_modified=False
    )

    return je.name


# cash transfers between payment modes and cash/bank accounts.

@frappe.whitelist()
def get_closing_cash_transfer_data(closing_shift):
    doc = frappe.get_doc("POS Closing Shift", closing_shift)

    if doc.docstatus != 1:
        frappe.throw(_("POS Closing Shift must be submitted."))

    if doc.cash_transfer_journal_entry:
        return {
            "journal_entry": doc.cash_transfer_journal_entry
        }

    cash_mode = frappe.db.get_value(
        "POS Profile",
        doc.pos_profile,
        "posa_cash_mode_of_payment"
    )

    if not cash_mode:
        frappe.throw(
            _("Cash Mode of Payment is not configured in POS Profile.")
        )

    source_account = frappe.db.get_value(
        "Mode of Payment Account",
        {
            "parent": cash_mode,
            "company": doc.company
        },
        "default_account"
    )

    if not source_account:
        frappe.throw(
            _("Default account is not configured for {0}.").format(
                cash_mode
            )
        )

    cash_row = next(
        (
            row for row in doc.payment_reconciliation
            if row.mode_of_payment == cash_mode
        ),
        None
    )

    if not cash_row:
        frappe.throw(
            _("Cash payment reconciliation not found for {0}.").format(
                cash_mode
            )
        )

    available_amount = flt(cash_row.closing_amount, 2)

    if available_amount <= 0:
        frappe.throw(
            _("No closing cash balance available for transfer.")
        )

    return {
        "journal_entry": None,
        "cash_mode": cash_mode,
        "source_account": source_account,
        "available_amount": available_amount,
        "company": doc.company,
        "posting_date": doc.posting_date,
        "user": doc.user,
        "closing_shift": doc.name
    }


@frappe.whitelist()
def create_closing_cash_transfer(
    closing_shift,
    target_account,
    transfer_amount
):
    doc = frappe.get_doc("POS Closing Shift", closing_shift)

    if doc.docstatus != 1:
        frappe.throw(_("POS Closing Shift must be submitted."))

    if doc.cash_transfer_journal_entry:
        frappe.throw(
            _("Cash Transfer Journal Entry already exists: {0}").format(
                doc.cash_transfer_journal_entry
            )
        )

    transfer_amount = flt(transfer_amount, 2)

    if transfer_amount <= 0:
        frappe.throw(_("Transfer amount must be greater than zero."))

    cash_mode = frappe.db.get_value(
        "POS Profile",
        doc.pos_profile,
        "posa_cash_mode_of_payment"
    )

    if not cash_mode:
        frappe.throw(
            _("Cash Mode of Payment is not configured.")
        )

    source_account = frappe.db.get_value(
        "Mode of Payment Account",
        {
            "parent": cash_mode,
            "company": doc.company
        },
        "default_account"
    )

    cash_row = next(
        (
            row for row in doc.payment_reconciliation
            if row.mode_of_payment == cash_mode
        ),
        None
    )

    if not cash_row:
        frappe.throw(_("Cash reconciliation row not found."))

    available_amount = flt(cash_row.closing_amount, 2)

    if transfer_amount > available_amount:
        frappe.throw(
            _("Transfer amount cannot exceed available cash balance {0}.").format(
                available_amount
            )
        )

    if not source_account:
        frappe.throw(_("Source cash account is not configured."))

    if source_account == target_account:
        frappe.throw(
            _("Source and destination accounts cannot be the same.")
        )

    for account in [source_account, target_account]:
        if not frappe.db.exists(
            "Account",
            {
                "name": account,
                "company": doc.company,
                "is_group": 0
            }
        ):
            frappe.throw(
                _("Invalid account {0} for company {1}.").format(
                    account,
                    doc.company
                )
            )

    je = frappe.new_doc("Journal Entry")
    je.voucher_type = "Bank Entry"
    je.company = doc.company
    je.posting_date = doc.posting_date
    # Reference = the closing shift (Bank Entry needs this; it is kept for every type).
    je.cheque_no = doc.name
    je.cheque_date = doc.posting_date
    series = get_profile_series(doc.pos_profile, "series_transfer_cash")
    if series:
        je.naming_series = series

    remarks = _(
        "Cash Transfer from POS Closing Shift: {0} | "
        "User: {1} | Cash Mode: {2} | "
        "Posting Date: {3}"
    ).format(
        doc.name,
        doc.user,
        cash_mode,
        doc.posting_date
    )

    # Debit destination cash/bank account.
    je.append("accounts", {
        "account": target_account,
        "debit_in_account_currency": transfer_amount,
        "credit_in_account_currency": 0,
        "user_remark": remarks
    })

    # Credit source cash account.
    je.append("accounts", {
        "account": source_account,
        "debit_in_account_currency": 0,
        "credit_in_account_currency": transfer_amount,
        "user_remark": remarks
    })

    je.user_remark = remarks

    je.insert(ignore_permissions=True)
    je.submit()

    frappe.db.set_value(
        "POS Closing Shift",
        doc.name,
        "cash_transfer_journal_entry",
        je.name,
        update_modified=False
    )

    return je.name
