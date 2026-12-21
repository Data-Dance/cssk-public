# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""BILL_SUPPLY_OTHER_MONTH: a vendor bill booked in a later month than the one
its supply was made in.

A cost belongs to the period it relates to, and every ledger report goes by
the accounting date. Odoo derives that date from the bill date, for Slovakia
without a look at the taxable supply date, so a November service billed in
December is a December cost. The date is not corrected here: by default it
also decides the period of the VAT deduction, which may only be claimed with
the document in hand, and only the user knows when it came.
"""

from odoo import _, api, models
from odoo.tools import date_utils, format_date

from .cssk_guardrail_engine import PURCHASE_TYPES

#: Service periods on a bill line: Enterprise's deferred expenses and OCA's
#: start and end dates. The cost is then spread by those, not by the
#: accounting date.
SERVICE_PERIOD_FIELDS = ("deferred_start_date", "start_date")


class CsskGuardrailEngine(models.AbstractModel):
    _inherit = "cssk.guardrail.engine"

    @api.model
    def _rule_bill_supply_other_month(self, company, date_from, date_to,
                                      records):
        """Vendor bills and refunds whose accounting date is in a later month
        than their supply.

        A bill with no supply date counts as supplied on its bill date: the
        supplier must state the date only where the two differ.

        Warning while the month of the supply is open. Info once a lock date
        covers it: the bill cannot be booked there any more, and Odoo itself
        moved it to the first open period.

        Left alone: a bill whose every line carries a service period; a tax
        document for an advance paid, which has no cost.
        """
        out = []
        for move in self._period_moves(company, date_from, date_to,
                                       PURCHASE_TYPES, records):
            entered = self._bill_supply_date(move)
            supplied = entered or move.invoice_date
            if not supplied or not move.date:
                continue
            month = date_utils.start_of(supplied, "month")
            booked = date_utils.start_of(move.date, "month")
            if month >= booked or self._bill_month_not_judged(move):
                continue
            locked = bool(move._get_violated_lock_dates(
                date_utils.end_of(supplied, "month"),
                move._affect_tax_report()))
            out.append({
                "record": move, "partner": move.commercial_partner_id or None,
                "date": self._move_date(move),
                "severity": "info" if locked else "warning",
                "desc": _("Bill booked in a later month than its supply"),
                "detail": self._bill_month_detail(
                    move, entered, supplied, locked),
                # The months, not the days, and not the lock: locking the
                # month must not re-open what was dismissed.
                "facts": (str(month), str(booked)),
            })
        return out

    @api.model
    def _bill_supply_date(self, move):
        """The day of the supply as recorded, or False. ``l10n_cssk_core``
        knows the companies that keep the VAT period of a bill in the taxable
        supply date and the supply itself in the delivery date."""
        if hasattr(move, "_cssk_supply_date"):
            return move._cssk_supply_date()
        return "taxable_supply_date" in move._fields \
            and move.taxable_supply_date

    @api.model
    def _bill_month_not_judged(self, move):
        if "is_advance_purchase_tax_document" in move._fields \
                and move.is_advance_purchase_tax_document:
            return True
        lines = self._product_lines(move)
        names = [name for name in SERVICE_PERIOD_FIELDS
                 if name in lines._fields]
        return bool(lines) and all(
            any(line[name] for name in names) for line in lines)

    @api.model
    def _bill_month_detail(self, move, entered, supplied, locked):
        supply = format_date(self.env, supplied)
        booked = format_date(self.env, move.date)
        if entered:
            text = _(
                "The supply was made on %(supply)s, but the accounting date "
                "is %(date)s, so the ledger shows the cost in a later month.",
                supply=supply, date=booked)
        else:
            text = _(
                "No taxable supply date is entered, so the bill date "
                "%(supply)s stands for it, but the accounting date is "
                "%(date)s, so the ledger shows the cost in a later month.",
                supply=supply, date=booked)
        if locked:
            text += "\n" + _(
                "The month of the supply is locked, so the bill cannot be "
                "booked there. If the amount matters for the result of that "
                "period, agree with your accountant how to accrue it.")
        return text
