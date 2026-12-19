# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from dateutil.relativedelta import relativedelta
from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import format_amount

#: A month's payroll payments fall due during the following month (wages,
#: insurance, wage-tax advances), so a period is reported as missing only
#: once the month after it has ended.
DUE_AFTER_MONTHS = 2

#: How far before the start of the checked range to look for the first
#: payment of a type expected every month.
LOOKBACK_MONTHS = 12

CELL_CLASSES = {
    "booked": "text-success",
    "to_book": "text-warning",
    "missing": "text-danger fw-bold",
    "not_due": "text-muted",
    "none": "text-muted",
}


def _month_start(date):
    return date.replace(day=1)


def _months(date_from, date_to):
    month = _month_start(date_from)
    while month <= date_to:
        yield month
        month += relativedelta(months=1)


class CsskStatutoryPaymentCoverage(models.TransientModel):
    _name = "cssk.statutory.payment.coverage"
    _description = "Statutory payment coverage check"

    def _default_date_from(self):
        return fields.Date.context_today(self).replace(month=1, day=1)

    def _default_date_to(self):
        return _month_start(fields.Date.context_today(self)) - relativedelta(days=1)

    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company,
        domain=lambda self: [("id", "in", self.env.companies.ids)],
    )
    currency_id = fields.Many2one(related="company_id.currency_id")
    date_from = fields.Date(string="From", required=True, default=_default_date_from)
    date_to = fields.Date(string="To", required=True, default=_default_date_to)

    line_count = fields.Integer(string="Bank lines", compute="_compute_coverage")
    unmatched_count = fields.Integer(
        string="Unmatched bank lines", compute="_compute_coverage",
        help="Bank lines in the range still on the suspense account: no "
             "document, no statutory booking.",
    )
    to_book_count = fields.Integer(
        string="Recognised, not booked", compute="_compute_coverage",
        help="Statutory payments with a type that still sit on the suspense account.",
    )
    untyped_count = fields.Integer(
        string="Unmatched outgoing, no type", compute="_compute_coverage",
        help="Outgoing payments with neither a document nor a statutory type: "
             "where a missing payroll or tax payment would hide.",
    )
    missing_count = fields.Integer(
        string="Missing monthly payments", compute="_compute_coverage",
        help="Months without a payment of a type expected every month, counted "
             "from the first month the company paid one.",
    )
    matched_percent = fields.Float(
        string="Bank lines matched", compute="_compute_coverage",
        help="Share of the range's bank lines that are reconciled. Figures built "
             "on the ledger are only as complete as this.",
    )
    matrix_html = fields.Html(string="Payments by month", compute="_compute_coverage", sanitize=False)

    @api.depends("date_from", "date_to")
    def _compute_display_name(self):
        for wizard in self:
            wizard.display_name = _("Statutory payment coverage")

    @api.constrains("date_from", "date_to")
    def _check_dates(self):
        for wizard in self:
            if wizard.date_from > wizard.date_to:
                raise ValidationError(_("The start of the range must not be after its end."))

    # ------------------------------------------------------------------
    # Domains
    # ------------------------------------------------------------------

    def _line_domain(self):
        self.ensure_one()
        return [
            ("company_id", "=", self.company_id.id),
            ("date", ">=", self.date_from),
            ("date", "<=", self.date_to),
        ]

    def _unmatched_domain(self):
        return self._line_domain() + [("is_reconciled", "=", False)]

    def _to_book_domain(self):
        return self._unmatched_domain() + [("cssk_payment_type_id", "!=", False)]

    def _untyped_domain(self):
        return self._unmatched_domain() + [("cssk_payment_type_id", "=", False), ("amount", "<", 0)]

    # ------------------------------------------------------------------
    # Computation
    # ------------------------------------------------------------------

    @api.depends("company_id", "date_from", "date_to")
    def _compute_coverage(self):
        Line = self.env["account.bank.statement.line"]
        for wizard in self:
            if not (wizard.company_id and wizard.date_from and wizard.date_to) \
                    or wizard.date_from > wizard.date_to:
                wizard.update({
                    "line_count": 0, "unmatched_count": 0, "to_book_count": 0,
                    "untyped_count": 0, "missing_count": 0, "matched_percent": 0.0,
                    "matrix_html": False,
                })
                continue
            line_count = Line.search_count(wizard._line_domain())
            unmatched = Line.search_count(wizard._unmatched_domain())
            rows = wizard._cssk_coverage_rows()
            wizard.update({
                "line_count": line_count,
                "unmatched_count": unmatched,
                "to_book_count": Line.search_count(wizard._to_book_domain()),
                "untyped_count": Line.search_count(wizard._untyped_domain()),
                "missing_count": sum(
                    1 for row in rows for cell in row["cells"] if cell["state"] == "missing"
                ),
                "matched_percent": (
                    100.0 * (line_count - unmatched) / line_count if line_count else 0.0
                ),
                "matrix_html": wizard._cssk_render_matrix(rows),
            })

    def _cssk_coverage_rows(self, today=None):
        """One row per statutory type paid in (or expected during) the range.

        Each row carries one cell per month of the range with the state:

        * ``booked``: paid, every payment for the month booked;
        * ``to_book``: paid, at least one payment still on the suspense account;
        * ``missing``: the type is expected every month, was paid before, the
          month is due, and nothing was paid for it;
        * ``not_due``: expected, but the month's payments are not due yet;
        * ``none``: nothing paid and nothing expected.

        The month is the period the payment belongs to, not the day it left
        the bank: the October insurance paid on 8 November is October's.
        """
        self.ensure_one()
        today = today or fields.Date.context_today(self)
        Line = self.env["account.bank.statement.line"]
        months = list(_months(self.date_from, self.date_to))
        first_month = months[0]
        lookback = first_month - relativedelta(months=LOOKBACK_MONTHS)
        groups = Line._read_group(
            [
                ("company_id", "=", self.company_id.id),
                ("cssk_payment_type_id", "!=", False),
                ("cssk_payment_period", ">=", lookback),
                ("cssk_payment_period", "<=", self.date_to),
            ],
            groupby=["cssk_payment_type_id", "cssk_payment_period:month"],
            aggregates=["amount:sum", "__count", "is_reconciled:bool_and"],
        )
        paid = {}
        first_paid = {}
        for ptype, month, amount, count, all_booked in groups:
            month = _month_start(month)
            first_paid[ptype] = min(first_paid.get(ptype, month), month)
            if month >= first_month:
                paid[ptype, month] = (amount, count, all_booked)

        types = self.env["cssk.statutory.payment.type"].browse(
            {ptype.id for ptype, _month in paid}
            | {ptype.id for ptype in first_paid if ptype.expected_monthly}
        ).sorted(lambda t: (t.sequence, t.id))

        rows = []
        for ptype in types:
            cells = []
            for month in months:
                if (ptype, month) in paid:
                    amount, count, all_booked = paid[ptype, month]
                    state = "booked" if all_booked else "to_book"
                    cells.append({"month": month, "state": state, "amount": amount, "count": count})
                    continue
                state = "none"
                if ptype.expected_monthly and ptype in first_paid and month >= first_paid[ptype]:
                    due = today >= month + relativedelta(months=DUE_AFTER_MONTHS)
                    state = "missing" if due else "not_due"
                cells.append({"month": month, "state": state, "amount": 0.0, "count": 0})
            rows.append({"type": ptype, "cells": cells})
        return rows

    def _cssk_render_matrix(self, rows):
        self.ensure_one()
        if not rows:
            return Markup("<p class='text-muted'>%s</p>") % _(
                "No statutory payments recognised in this range."
            )
        months = [cell["month"] for cell in rows[0]["cells"]]
        notes = {
            "to_book": _("not booked"),
            "missing": _("missing"),
            "not_due": _("not due yet"),
        }
        head = Markup("").join(
            Markup("<th class='text-end'>%s</th>") % month.strftime("%m/%Y") for month in months
        )
        body = Markup("")
        for row in rows:
            ptype = row["type"]
            name = escape(ptype.name)
            if ptype.expected_monthly:
                name += Markup(" <span class='text-muted' title='%s'>*</span>") % _("Expected every month")
            cells = Markup("")
            for cell in row["cells"]:
                css = CELL_CLASSES[cell["state"]]
                note = notes.get(cell["state"])
                text = Markup("")
                if cell["count"]:
                    text = escape(format_amount(self.env, -cell["amount"], self.currency_id))
                    if cell["count"] > 1:
                        text += Markup(" <small>(%s)</small>") % cell["count"]
                if note:
                    text += (Markup("<br/>") if text else Markup("")) + Markup("<small>%s</small>") % note
                cells += Markup("<td class='text-end text-nowrap %s'>%s</td>") % (css, text)
            body += Markup("<tr><th class='text-nowrap'>%s</th>%s</tr>") % (name, cells)
        legend = _("Amounts paid for the month the payment belongs to. "
                   "* Expected every month from the first month paid.")
        return Markup(
            "<div class='table-responsive'><table class='table table-sm table-hover'>"
            "<thead><tr><th/>%s</tr></thead><tbody>%s</tbody></table></div>"
            "<p class='text-muted small'>%s</p>"
        ) % (head, body, legend)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _cssk_open_lines(self, domain, name, group_by_type=True):
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "l10n_cssk_statutory_payment.cssk_statutory_payment_line_action"
        )
        action.update({
            "name": name,
            "display_name": name,
            "domain": domain,
            "context": {"search_default_group_type": 1} if group_by_type else {},
            "target": "current",
        })
        return action

    def action_open_unmatched(self):
        self.ensure_one()
        return self._cssk_open_lines(self._unmatched_domain(), _("Unmatched bank lines"))

    def action_open_to_book(self):
        self.ensure_one()
        return self._cssk_open_lines(self._to_book_domain(), _("Recognised, not booked"))

    def action_open_untyped(self):
        self.ensure_one()
        return self._cssk_open_lines(self._untyped_domain(), _("Unmatched outgoing, no type"), group_by_type=False)
