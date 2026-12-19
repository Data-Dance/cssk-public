# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging
from collections import defaultdict

from dateutil.relativedelta import relativedelta
from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import format_amount, format_date

_logger = logging.getLogger(__name__)

#: A supplier is expected in the open period when a bill of theirs fell in at
#: least ``RECURRING_MIN_PERIODS`` of the last ``RECURRING_LOOKBACK`` periods.
#: Three of four lets one late bill pass without losing the supplier, and
#: keeps a one-off purchase repeated once from being expected for ever.
RECURRING_LOOKBACK = 4
RECURRING_MIN_PERIODS = 3

#: Return states in which the period counts as filed: its figure is final,
#: so the position of the next period is the one that matters.
FILED_STATES = ("exported", "submitted", "legacy")

PURCHASE_TYPES = ("in_invoice", "in_refund")


class CsskVatPosition(models.TransientModel):
    """The VAT of one period, before its return.

    Nothing here computes VAT of its own: the period's form version and the
    return's evaluator do, over sets of move lines this model chooses. So the
    position and the return cannot disagree about what a row means, only
    about which documents exist yet.
    """

    _name = "cssk.vat.position"
    _description = "VAT position"

    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company,
        domain=lambda self: [("id", "in", self.env.companies.ids)],
    )
    currency_id = fields.Many2one(related="company_id.currency_id")
    period_type = fields.Selection(
        [("month", "Monthly"), ("quarter", "Quarterly")], required=True,
        default="month",
    )
    date_from = fields.Date(string="Period", required=True)
    date_to = fields.Date(required=True)

    version_id = fields.Many2one(
        "cssk.vat.return.version", string="Form version",
        compute="_compute_position",
    )
    return_id = fields.Many2one(
        "cssk.vat.return", string="Return", compute="_compute_position",
        help="The return already created for this period, if any.",
    )
    return_state = fields.Selection(related="return_id.state", string="Return status")
    is_filed = fields.Boolean(compute="_compute_position")

    carried_in = fields.Monetary(
        string="Excess deduction carried in", compute="_compute_position",
        help="What the previous return carried forward to this period (§ 79). "
             "Set on that return.",
    )
    posted_to_pay = fields.Monetary(
        string="Posted so far", compute="_compute_position",
        help="To pay (positive) or to refund (negative) on the posted "
             "documents of the period alone.",
    )
    draft_to_pay = fields.Monetary(
        string="With drafts", compute="_compute_position",
        help="As above, with the draft documents of the period posted as they are.",
    )
    expected_vat = fields.Monetary(
        string="Expected bills", compute="_compute_position",
        help="Input VAT of bills that arrive every period and have not arrived "
             "yet, estimated from the supplier's earlier bills.",
    )
    forecast_to_pay = fields.Monetary(
        string="Expected payment", compute="_compute_position",
        help="With drafts, less the expected bills. Positive: VAT to pay; "
             "negative: excess deduction.",
    )
    due_date = fields.Date(
        compute="_compute_position",
        help="The 25th day after the period, moved to the next working day.",
    )
    bank_balance = fields.Monetary(
        compute="_compute_position",
        help="Posted balance of the company's bank accounts today.",
    )
    short_of_cash = fields.Boolean(compute="_compute_position")
    draft_count = fields.Integer(string="Drafts", compute="_compute_position")
    expected_count = fields.Integer(compute="_compute_position")
    deferred_count = fields.Integer(
        string="Deducted elsewhere", compute="_compute_position",
        help="Bills booked in this period whose deduction falls in a later "
             "one, and bills booked earlier deducted in this one.",
    )
    rows_html = fields.Html(compute="_compute_position", sanitize=False)
    expected_html = fields.Html(compute="_compute_position", sanitize=False)
    deferred_html = fields.Html(compute="_compute_position", sanitize=False)
    readiness_html = fields.Html(compute="_compute_position", sanitize=False)
    warning = fields.Char(compute="_compute_position")

    @api.depends("company_id", "date_from", "date_to")
    def _compute_display_name(self):
        for position in self:
            position.display_name = _("VAT position")

    # ------------------------------------------------------------------
    # The period
    # ------------------------------------------------------------------

    @api.model
    def default_get(self, fields_list):
        vals = super().default_get(fields_list)
        company = self.env["res.company"].browse(vals.get("company_id") or self.env.company.id)
        period_type, (date_from, date_to) = self._cssk_open_period(company)
        vals.setdefault("period_type", period_type)
        vals.setdefault("date_from", date_from)
        vals.setdefault("date_to", date_to)
        return vals

    @api.model
    def _cssk_open_period(self, company):
        """The period whose return comes next: the last one while its return
        is not filed and still due, otherwise the current one."""
        Return = self.env["cssk.vat.return"]
        period_type = Return._cssk_default_period_type(company)
        today = fields.Date.context_today(self)
        current = Return._cssk_period_dates(period_type, today)
        previous = Return._cssk_period_dates(period_type, current[0] - relativedelta(days=1))
        filed = Return.search_count([
            ("company_id", "=", company.id),
            ("date_from", "=", previous[0]),
            ("date_to", "=", previous[1]),
            ("state", "in", FILED_STATES),
        ])
        deadline = self._cssk_probe(company, period_type, *previous)._cssk_filing_deadline()
        if not filed and (not deadline or today <= deadline):
            return period_type, previous
        return period_type, current

    @api.onchange("period_type", "date_from")
    def _onchange_period(self):
        if self.period_type and self.date_from:
            self.date_from, self.date_to = self.env["cssk.vat.return"]._cssk_period_dates(
                self.period_type, self.date_from)

    @api.model
    def _cssk_probe(self, company, period_type, date_from, date_to):
        """An unsaved return for the period: the version, the evaluator, the
        deadline and the readiness checks are all the return's own."""
        probe = self.env["cssk.vat.return"].new({
            "company_id": company.id,
            "period_type": period_type,
            "date_from": date_from,
            "date_to": date_to,
        })
        probe._cssk_sync_version()
        return probe

    def _cssk_move_ids(self, states, date_from=None, date_to=None):
        """Moves of the period in *states*, by the return's own period rule."""
        self.ensure_one()
        return self.env["cssk.vat.return"].with_context(
            cssk_period_move_states=list(states),
        )._cssk_period_move_ids(
            self.company_id, date_from or self.date_from, date_to or self.date_to)

    def _cssk_tagged_lines(self, move_ids):
        if not move_ids:
            return self.env["account.move.line"]
        return self.env["account.move.line"].search([
            ("company_id", "=", self.company_id.id),
            ("move_id", "in", list(move_ids)),
            ("tax_tag_ids", "!=", False),
        ])

    @staticmethod
    def _cssk_vat_effect(moves):
        """``{move: VAT}`` of each move as it bears on the return: its tagged
        tax lines, debit positive. Input VAT lowers the payment, output VAT
        and the self-assessed side of a reverse charge raise it (the two legs
        of a reverse charge cancel). The non-deductible part of a tax carries
        no tag and is left out, as the return leaves it out."""
        effect = defaultdict(float)
        for line in moves.line_ids:
            if line.display_type == "tax" and line.tax_tag_ids:
                effect[line.move_id] += line.balance
        return effect

    # ------------------------------------------------------------------
    # The position
    # ------------------------------------------------------------------

    @api.depends("company_id", "period_type", "date_from", "date_to")
    @api.depends_context("date")
    def _compute_position(self):
        for position in self:
            position._cssk_compute_one()

    def _cssk_empty(self, warning=False):
        self.update({
            "version_id": False, "return_id": False, "is_filed": False,
            "carried_in": 0.0, "posted_to_pay": 0.0, "draft_to_pay": 0.0,
            "expected_vat": 0.0, "forecast_to_pay": 0.0, "due_date": False,
            "bank_balance": 0.0, "short_of_cash": False, "draft_count": 0,
            "expected_count": 0, "deferred_count": 0, "rows_html": False,
            "expected_html": False, "deferred_html": False,
            "readiness_html": False, "warning": warning,
        })

    def _cssk_compute_one(self):
        self.ensure_one()
        if not (self.company_id and self.period_type and self.date_from and self.date_to):
            self._cssk_empty()
            return
        probe = self._cssk_probe(self.company_id, self.period_type, self.date_from, self.date_to)
        version = probe.version_id
        if not version:
            self._cssk_empty(_(
                "No VAT return form version covers this period for %(country)s.",
                country=self.company_id.account_fiscal_country_id.display_name or _("this company"),
            ))
            return

        posted_ids = self._cssk_move_ids(["posted"])
        draft_ids = self._cssk_move_ids(["draft"])
        posted_lines = self._cssk_tagged_lines(posted_ids)
        draft_lines = self._cssk_tagged_lines(draft_ids)
        posted = self._cssk_evaluate(probe, version, posted_lines)
        total = self._cssk_evaluate(probe, version, posted_lines | draft_lines)

        existing = self.env["cssk.vat.return"].search([
            ("company_id", "=", self.company_id.id),
            ("date_from", "=", self.date_from),
            ("date_to", "=", self.date_to),
            ("state", "!=", "cancelled"),
        ], order="id desc", limit=1)
        carried_in = self._cssk_carried_in()
        posted_to_pay = self._cssk_to_pay(version, posted, carried_in)
        draft_to_pay = self._cssk_to_pay(version, total, carried_in)

        expected = self._cssk_expected_bills(posted_ids, draft_ids)
        expected_vat = sum(item["vat"] for item in expected)
        forecast = draft_to_pay - expected_vat
        deferred = self._cssk_deferred()
        bank_balance = self._cssk_bank_balance()
        currency = self.currency_id

        warning = False
        if not (version.own_tax_line_code and version.excess_line_code):
            warning = _("The form version %(version)s names no lines for the tax and "
                        "the excess deduction, so no payment can be worked out.",
                        version=version.display_name)

        self.update({
            "version_id": version.id,
            "return_id": existing.id,
            "is_filed": existing.state in FILED_STATES,
            "carried_in": carried_in,
            "posted_to_pay": currency.round(posted_to_pay),
            "draft_to_pay": currency.round(draft_to_pay),
            "expected_vat": currency.round(expected_vat),
            "forecast_to_pay": currency.round(forecast),
            "due_date": probe._cssk_filing_deadline(),
            "bank_balance": bank_balance,
            "short_of_cash": forecast > 0 and currency.compare_amounts(forecast, bank_balance) > 0,
            "draft_count": len(draft_lines.move_id),
            "expected_count": len(expected),
            "deferred_count": len(deferred["later"]) + len(deferred["earlier"]),
            "rows_html": self._cssk_rows_html(version, posted, total),
            "expected_html": self._cssk_expected_html(expected),
            "deferred_html": self._cssk_deferred_html(deferred),
            "readiness_html": probe.cssk_readiness_html,
            "warning": warning,
        })

    @api.model
    def _cssk_evaluate(self, probe, version, move_lines):
        """``{code: value}`` for every line of the version over *move_lines*,
        as ``cssk.vat.return.action_compute_lines`` computes them (without
        the manual overrides a saved return may carry)."""
        computed = {}
        for ldef in version.line_def_ids.sorted("sequence"):
            if ldef.kind == "tags":
                value = probe._eval_tags(ldef.tag_formula, move_lines, ldef.line_filter)
            elif ldef.kind == "aggregate":
                value = probe._eval_aggregate(ldef.aggregate_formula, computed)
            else:
                value = 0.0
            computed[ldef.code] = value
        return computed

    @api.model
    def _cssk_to_pay(self, version, values, carried_in):
        """The return's ``to_pay`` before the period's own carry-out
        election: own tax − excess deduction − excess carried in."""
        own, excess = version.own_tax_line_code, version.excess_line_code
        if not (own and excess):
            return 0.0
        return values.get(own, 0.0) - values.get(excess, 0.0) - carried_in

    def _cssk_carried_in(self):
        """The excess deduction the previous return carried forward to this
        period, by the rule of ``cssk.vat.return._find_prior_return``."""
        prior = self.env["cssk.vat.return"].search([
            ("company_id", "=", self.company_id.id),
            ("country_id", "=", self.company_id.account_fiscal_country_id.id),
            ("date_to", "<", self.date_from),
            ("state", "!=", "cancelled"),
            ("legacy", "=", False),
        ], order="date_to desc", limit=1)
        return prior.excess_carried_out

    def _cssk_expected_bills(self, posted_ids, draft_ids):
        """Suppliers billed in most recent periods and not yet in this one.

        The estimate is the average VAT effect of their bills per period they
        were billed in. A supplier with any bill in the period, posted or
        draft, is not expected: its bill is already counted.
        """
        Return = self.env["cssk.vat.return"]
        Move = self.env["account.move"]
        seen = defaultdict(set)
        vat = defaultdict(float)
        last = {}
        start = self.date_from
        for _index in range(RECURRING_LOOKBACK):
            date_from, date_to = Return._cssk_period_dates(self.period_type, start - relativedelta(days=1))
            start = date_from
            moves = Move.browse(self._cssk_move_ids(["posted"], date_from, date_to)).filtered(
                lambda move: move.move_type in PURCHASE_TYPES and move.commercial_partner_id)
            for move, effect in self._cssk_vat_effect(moves).items():
                partner = move.commercial_partner_id
                seen[partner].add(date_from)
                vat[partner] += effect
                if partner not in last or (move.invoice_date or move.date) > (last[partner].invoice_date or last[partner].date):
                    last[partner] = move
        present = Move.browse(list(posted_ids) + list(draft_ids)).filtered(
            lambda move: move.move_type in PURCHASE_TYPES).commercial_partner_id
        expected = []
        for partner, periods in seen.items():
            if len(periods) < RECURRING_MIN_PERIODS or partner in present:
                continue
            estimate = vat[partner] / len(periods)
            if self.currency_id.is_zero(estimate):
                continue
            expected.append({
                "partner": partner,
                "periods": len(periods),
                "vat": estimate,
                "last": last[partner],
            })
        return sorted(expected, key=lambda item: -abs(item["vat"]))

    def _cssk_deferred(self):
        """Posted bills whose deduction and booking fall in different
        periods: booked here and deducted later, or booked earlier and
        deducted here (``cssk_vat_deduction_date``)."""
        Move = self.env["account.move"]
        base = [
            ("company_id", "=", self.company_id.id),
            ("state", "=", "posted"),
            ("move_type", "in", PURCHASE_TYPES),
            ("cssk_vat_deduction_date", "!=", False),
        ]
        later = Move.search(base + [
            ("date", ">=", self.date_from), ("date", "<=", self.date_to),
            ("cssk_vat_deduction_date", ">", self.date_to),
        ])
        earlier = Move.search(base + [
            ("date", "<", self.date_from),
            ("cssk_vat_deduction_date", ">=", self.date_from),
            ("cssk_vat_deduction_date", "<=", self.date_to),
        ])
        return {"later": later, "earlier": earlier,
                "effect": self._cssk_vat_effect(later | earlier)}

    def _cssk_bank_balance(self):
        accounts = self.env["account.journal"].search([
            ("company_id", "=", self.company_id.id),
            ("type", "=", "bank"),
        ]).default_account_id
        if not accounts:
            return 0.0
        [(balance,)] = self.env["account.move.line"]._read_group([
            ("company_id", "=", self.company_id.id),
            ("account_id", "in", accounts.ids),
            ("parent_state", "=", "posted"),
        ], aggregates=["balance:sum"])
        return balance or 0.0

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def _cssk_amount(self, amount):
        if self.currency_id.is_zero(amount):
            return Markup('<span class="text-muted">—</span>')
        return escape(format_amount(self.env, amount, self.currency_id))

    def _cssk_rows_html(self, version, posted, total):
        settlement = {version.own_tax_line_code, version.excess_line_code} - {False}
        rows = []
        for ldef in version.line_def_ids.sorted("sequence"):
            # Helper aggregates the form versions name "(internal) …" are
            # inputs to other rows, not rows of the tlačivo.
            if (ldef.name or "").startswith("(internal)"):
                continue
            before, after = posted.get(ldef.code, 0.0), total.get(ldef.code, 0.0)
            if (ldef.code not in settlement and self.currency_id.is_zero(before)
                    and self.currency_id.is_zero(after)):
                continue
            css = ' class="fw-bold"' if ldef.code in settlement else ""
            rows.append(Markup(
                "<tr%s><td class='text-nowrap'>%s</td><td>%s</td>"
                "<td class='text-end text-nowrap'>%s</td>"
                "<td class='text-end text-nowrap'>%s</td>"
                "<td class='text-end text-nowrap'>%s</td></tr>"
            ) % (Markup(css), ldef.code, ldef.name, self._cssk_amount(before),
                 self._cssk_amount(after - before), self._cssk_amount(after)))
        if not rows:
            return Markup("<p class='text-muted'>%s</p>") % _("Nothing in this period yet.")
        return Markup(
            "<div class='table-responsive'><table class='table table-sm table-hover'>"
            "<thead><tr><th>%s</th><th>%s</th><th class='text-end'>%s</th>"
            "<th class='text-end'>%s</th><th class='text-end'>%s</th></tr></thead>"
            "<tbody>%s</tbody></table></div>"
        ) % (_("Row"), _("Description"), _("Posted"), _("Drafts"), _("With drafts"),
             Markup("").join(rows))

    def _cssk_expected_html(self, expected):
        if not expected:
            return Markup("<p class='text-muted'>%s</p>") % _(
                "No regular supplier is missing from this period.")
        rows = [
            Markup(
                "<tr><td>%s</td><td class='text-end'>%s / %s</td><td>%s %s</td>"
                "<td class='text-end text-nowrap'>%s</td></tr>"
            ) % (item["partner"].display_name, item["periods"], RECURRING_LOOKBACK,
                 item["last"].name or "",
                 format_date(self.env, item["last"].invoice_date or item["last"].date),
                 self._cssk_amount(item["vat"]))
            for item in expected
        ]
        return Markup(
            "<div class='table-responsive'><table class='table table-sm'>"
            "<thead><tr><th>%s</th><th class='text-end'>%s</th><th>%s</th>"
            "<th class='text-end'>%s</th></tr></thead><tbody>%s</tbody></table></div>"
        ) % (_("Supplier"), _("Billed in"), _("Last bill"), _("Estimated VAT"),
             Markup("").join(rows))

    def _cssk_deferred_html(self, deferred):
        if not (deferred["later"] or deferred["earlier"]):
            return False
        effect = deferred["effect"]
        rows = []
        for label, moves in ((_("Deducted in a later period"), deferred["later"]),
                             (_("Booked earlier, deducted in this period"), deferred["earlier"])):
            for move in moves:
                rows.append(Markup(
                    "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
                    "<td class='text-end text-nowrap'>%s</td></tr>"
                ) % (label, move.name, move.commercial_partner_id.display_name or "",
                     format_date(self.env, move.cssk_vat_deduction_date),
                     self._cssk_amount(effect.get(move, 0.0))))
        return Markup(
            "<div class='table-responsive'><table class='table table-sm'>"
            "<thead><tr><th/><th>%s</th><th>%s</th><th>%s</th><th class='text-end'>%s</th>"
            "</tr></thead><tbody>%s</tbody></table></div>"
        ) % (_("Bill"), _("Supplier"), _("Deduction date"), _("VAT"), Markup("").join(rows))

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def action_open_drafts(self):
        self.ensure_one()
        moves = self._cssk_tagged_lines(self._cssk_move_ids(["draft"])).move_id
        return {
            "type": "ir.actions.act_window",
            "name": _("Drafts in the VAT period"),
            "res_model": "account.move",
            "view_mode": "list,form",
            "domain": [("id", "in", moves.ids)],
            "context": {"create": False},
        }

    def action_open_return(self):
        """The period's return, or a new one for it."""
        self.ensure_one()
        action = {
            "type": "ir.actions.act_window",
            "name": _("VAT return"),
            "res_model": "cssk.vat.return",
            "view_mode": "form",
        }
        if self.return_id:
            action["res_id"] = self.return_id.id
        else:
            action["context"] = {
                "default_company_id": self.company_id.id,
                "default_period_type": self.period_type,
                "default_date_from": fields.Date.to_string(self.date_from),
                "default_date_to": fields.Date.to_string(self.date_to),
            }
        return action

    # ------------------------------------------------------------------
    # Weekly digest
    # ------------------------------------------------------------------

    #: An unfiled return is flagged once its due date is this close.
    DUE_SOON_DAYS = 7

    def _cssk_period_label(self):
        self.ensure_one()
        if self.period_type == "quarter":
            return "Q%d/%d" % ((self.date_from.month - 1) // 3 + 1, self.date_from.year)
        return "%02d/%d" % (self.date_from.month, self.date_from.year)

    def _cssk_digest_alerts(self):
        """What needs a person this week, as plain sentences."""
        self.ensure_one()
        alerts = []
        if self.warning:
            alerts.append(self.warning)
        if self.short_of_cash:
            alerts.append(_(
                "The expected payment of %(payment)s is higher than the %(balance)s "
                "on the bank accounts.",
                payment=format_amount(self.env, self.forecast_to_pay, self.currency_id),
                balance=format_amount(self.env, self.bank_balance, self.currency_id)))
        today = fields.Date.context_today(self)
        if (not self.is_filed and self.due_date
                and (self.due_date - today).days <= self.DUE_SOON_DAYS):
            alerts.append(_(
                "The return is not exported yet and is due on %(date)s.",
                date=format_date(self.env, self.due_date)))
        if self.expected_count:
            names = [item["partner"].display_name for item in self._cssk_expected_bills(
                self._cssk_move_ids(["posted"]), self._cssk_move_ids(["draft"]))]
            alerts.append(_(
                "Regular suppliers without a bill in this period yet: %(names)s",
                names=", ".join(names)))
        if self.readiness_html and self._cssk_probe(
                self.company_id, self.period_type, self.date_from, self.date_to,
        ).cssk_readiness_blocking:
            alerts.append(_("The company still lacks data the return needs; see Readiness."))
        if self.draft_count:
            alerts.append(_(
                "%(count)s draft document(s) in the period, counted in 'With drafts'.",
                count=self.draft_count))
        return alerts

    def _cssk_digest_body(self):
        self.ensure_one()
        figures = [
            (_("Posted so far"), self._cssk_amount(self.posted_to_pay)),
            (_("With drafts"), self._cssk_amount(self.draft_to_pay)),
            (_("Expected bills"), self._cssk_amount(self.expected_vat)),
            (_("Expected payment"), Markup("<b>%s</b>") % self._cssk_amount(self.forecast_to_pay)),
            (_("Due date"), escape(format_date(self.env, self.due_date)) if self.due_date else "—"),
            (_("Bank balance"), self._cssk_amount(self.bank_balance)),
        ]
        rows = Markup("").join(
            Markup("<tr><td>%s</td><td class='text-end'>%s</td></tr>") % (label, value)
            for label, value in figures)
        alerts = self._cssk_digest_alerts()
        alert_html = (Markup("<p><b>%s</b></p><ul>%s</ul>") % (
            _("Needs attention"),
            Markup("").join(Markup("<li>%s</li>") % alert for alert in alerts),
        )) if alerts else Markup("<p>%s</p>") % _("Nothing needs attention.")
        url = "/odoo/action-l10n_cssk_vat_position.cssk_vat_position_action"
        return Markup(
            "<p><b>%s</b> · %s · %s</p><table class='table table-sm'>%s</table>%s"
            "<p><a href='%s'>%s</a></p>"
        ) % (_("VAT position %(period)s", period=self._cssk_period_label()),
             self.company_id.display_name,
             _("return filed") if self.is_filed else _("return not filed"),
             rows, alert_html, url, _("Open the VAT position"))

    def _cssk_post_digest(self, channel):
        self.ensure_one()
        return channel.sudo().message_post(
            body=self._cssk_digest_body(),
            author_id=self.env.ref("base.partner_root").id,
            message_type="comment",
            subtype_xmlid="mail.mt_comment",
        )

    def action_post_digest(self):
        """Post this position to the company's digest channel now."""
        self.ensure_one()
        channel = self.company_id.cssk_vat_position_channel_id
        if not channel:
            raise UserError(_(
                "No digest channel is set for %(company)s (Accounting settings → "
                "Taxes → VAT position digest).", company=self.company_id.display_name))
        self._cssk_post_digest(channel)
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "message": _("Posted to %(channel)s.", channel=channel.display_name),
                "type": "success",
            },
        }

    @api.model
    def _cron_cssk_post_digest(self):
        """The weekly digest: the open period of every company that has a
        channel. One company failing does not stop the others."""
        companies = self.env["res.company"].search([
            ("cssk_vat_position_channel_id", "!=", False),
        ])
        for company in companies:
            try:
                with self.env.cr.savepoint():
                    position = self.with_company(company).create({"company_id": company.id})
                    position._cssk_post_digest(company.cssk_vat_position_channel_id)
            except Exception:
                _logger.exception("VAT position digest failed for %s", company.display_name)

    def action_refresh(self):
        """Recompute (a reload of the form would do the same)."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "current",
        }
