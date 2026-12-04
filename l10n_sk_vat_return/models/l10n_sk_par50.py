# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""§ 50 — pomerné odpočítanie dane (proportional deduction of input VAT).

A payer that makes supplies both with and without the right to deduct (a
bank, an insurer, a landlord letting exempt residential space, …) deducts
the VAT on purchases used for both kinds only in proportion: by a
coefficient computed from the previous calendar year's supplies (§ 50
ods. 2), and settles the year at its end with the coefficient computed from
that year's own supplies (§ 50 ods. 3), in the last tax period of the year.

Odoo's own non-deductible pattern carries the proportion: the ``K`` taxes
(``SK_PAR50_TAXES``) have two tax repartition lines, the deductible one on the
input-VAT account with the return's tag, and an account-less one that Odoo
adds to the cost of the purchase. This record writes the year's coefficient
onto those two lines, computes the final coefficient from the year's return
rows, and posts the settlement onto r18 / r18a / r19.

Modelled after KROS Omega, which keeps a coefficient variant of every
deductible VAT type (``18Ak``, ``19bAk``, ``28…ko``) and multiplies them by the
coefficient in r18–r23c and r28 / r29, then subtracts its annual settlement
(``rocneVysporiadanie``) from r18 / r18a / r19
(``DanovePriznanieDphCalculator202507``). Omega applies the coefficient
when it computes the return; here it is applied when the document is posted,
so the cost of the non-deductible part reaches the books with it.
"""
import math
from datetime import date

from odoo import _, api, fields, models
from odoo.exceptions import UserError

#: Rate → the return row tag the settlement adjusts (r18 = 19 %, the reduced
#: rate under § 27 ods. 2; r18a = 5 %, § 27 ods. 3; r19 = the basic rate).
_SETTLEMENT_TAG_BY_RATE = {23.0: "19", 19.0: "18", 5.0: "18a"}

#: The coefficient's terms, as tag formulas over the year (signs as on the
#: return: a supply credits revenue, so its base tags sum negative).
#: Numerator — supplies with the right to deduct: domestic taxable supplies
#: (r01, r01a, r03), exempt supplies that keep the deduction (§ 43 r14,
#: §§ 46–48 r15) and the § 25 corrections of output bases (r24).
#: Exempt without deduction (§§ 28–42) — tag 13 alone: r13 is ``13|14|15``.
_NUMERATOR_FORMULA = "-01|01a|03|14|15|24"
_EXEMPT_FORMULA = "-13"


class AccountTax(models.Model):
    _inherit = "account.tax"

    l10n_sk_par50_proportional = fields.Boolean(
        string="SK § 50 proportional deduction",
        help="Input VAT deducted by the § 50 coefficient. The deductible tax "
        "repartition line carries the coefficient and the line without an "
        "account the rest, which is added to the cost of the purchase. The "
        "year's coefficient record writes the percentage onto both.")


class L10nSkVatCoefficient(models.Model):
    _name = "l10n.sk.vat.coefficient"
    _description = "SK VAT deduction coefficient (§ 50)"
    _order = "company_id, year desc"
    _check_company_auto = True

    company_id = fields.Many2one(
        "res.company", required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    year = fields.Integer(
        required=True, default=lambda s: fields.Date.context_today(s).year)
    coefficient = fields.Float(
        string="Coefficient used (%)", digits=(5, 0), required=True,
        default=100.0,
        help="§ 50 ods. 2: the coefficient of the PREVIOUS calendar year, "
        "used for every period of this one. A payer in its first year uses "
        "the one it estimated and agreed with the tax office.")
    numerator = fields.Monetary(
        string="Supplies with the right to deduct", readonly=True,
        help="Bases on r01, r01a, r03, r14, r15 and r24 of the year.")
    exempt_amount = fields.Monetary(
        string="Exempt supplies without the right to deduct", readonly=True,
        help="Bases of §§ 28–42 exempt supplies (tag 13 alone).")
    excluded_amount = fields.Monetary(
        string="Excluded under § 50 ods. 4",
        help="Supplies the coefficient leaves out — the sale of the payer's "
        "own investment assets and incidental real-estate and financial "
        "transactions. Entered by hand; deducted from the numerator, or from "
        "the exempt supplies when negative.")
    final_coefficient = fields.Float(
        string="Final coefficient (%)", digits=(5, 0),
        help="§ 50 ods. 3: computed from this year's own supplies, rounded "
        "UP to a whole percent (two decimal places of the ratio). It "
        "settles the year and is the next year's coefficient.")
    final_computed = fields.Boolean(
        copy=False, help="The final coefficient was computed or entered, so "
        "a 0 is a real 0 % rather than a field nobody filled in.")
    settlement_move_id = fields.Many2one(
        "account.move", string="Settlement entry", readonly=True, copy=False,
        check_company=True)
    journal_id = fields.Many2one(
        "account.journal", string="Settlement journal", check_company=True,
        domain="[('type', '=', 'general')]")
    expense_account_id = fields.Many2one(
        "account.account", string="Cost account for the difference",
        check_company=True,
        help="Where the non-deductible part was costed; the settlement "
        "moves the difference between it and the input-VAT account.")
    applied = fields.Boolean(
        compute="_compute_applied",
        help="The coefficient is what the § 50 taxes carry right now.")

    _company_year_uniq = models.Constraint(
        "UNIQUE(company_id, year)",
        "One § 50 coefficient per company and year.")

    @api.constrains("coefficient", "final_coefficient")
    def _check_range(self):
        for rec in self:
            for value in (rec.coefficient, rec.final_coefficient):
                if value < 0.0 or value > 100.0:
                    raise UserError(_("A § 50 coefficient is a percentage "
                                      "between 0 and 100."))

    @api.onchange("final_coefficient")
    def _onchange_final_coefficient(self):
        self.final_computed = True

    @api.depends_context("company")
    def _compute_applied(self):
        for rec in self:
            lines = rec._par50_deductible_lines()
            rec.applied = bool(lines) and all(
                math.isclose(l.factor_percent, rec.coefficient)
                for l in lines)

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = _("§ 50 coefficient %(year)s", year=rec.year)

    # -- the taxes ---------------------------------------------------------

    def _par50_taxes(self):
        self.ensure_one()
        return self.env["account.tax"].with_context(active_test=False).search([
            ("company_id", "=", self.company_id.id),
            ("l10n_sk_par50_proportional", "=", True),
        ])

    def _par50_deductible_lines(self):
        taxes = self._par50_taxes()
        return taxes.repartition_line_ids.filtered(
            lambda l: l.repartition_type == "tax" and l.account_id)

    def action_apply_to_taxes(self):
        """Write the coefficient onto the § 50 taxes of the company.

        Each tax carries one deductible and one account-less tax line per
        document type; both are written in ONE write per tax, because the
        repartition must total 100 % after every write. Documents already
        posted keep what they were posted with — the settlement deals with
        the year as a whole.
        """
        for rec in self:
            taxes = rec._par50_taxes()
            if not taxes:
                raise UserError(_(
                    "The company has no § 50 taxes (23%% K, 19%% K, 5%% K). "
                    "Upgrade l10n_sk_vat_return, or tick 'SK § 50 "
                    "proportional deduction' on a tax with a deductible and "
                    "an account-less tax repartition line."))
            for tax in taxes:
                commands = []
                for field in ("invoice_repartition_line_ids",
                              "refund_repartition_line_ids"):
                    tax_lines = tax[field].filtered(
                        lambda l: l.repartition_type == "tax")
                    deductible = tax_lines.filtered("account_id")
                    rest = tax_lines - deductible
                    if len(deductible) != 1 or len(rest) != 1:
                        raise UserError(_(
                            "Tax %(tax)s needs exactly one tax repartition "
                            "line with an account and one without, per "
                            "document type, to carry a § 50 coefficient.",
                            tax=tax.display_name))
                    commands.append((field, [
                        (1, deductible.id, {"factor_percent": rec.coefficient}),
                        (1, rest.id, {"factor_percent": 100.0 - rec.coefficient}),
                    ]))
                tax.write({field: cmds for field, cmds in commands})
        return True

    # -- the final coefficient -----------------------------------------------

    def _year_return(self):
        """An unsaved return over the calendar year — the same period
        selection and tag arithmetic as a filed return."""
        self.ensure_one()
        version = self.env["cssk.vat.return.version"].search([
            ("country_id.code", "=", "SK"),
            ("valid_from", "<=", date(self.year, 12, 31)),
        ], order="valid_from desc", limit=1)
        return self.env["cssk.vat.return"].new({
            "company_id": self.company_id.id,
            "version_id": version.id,
            "date_from": date(self.year, 1, 1),
            "date_to": date(self.year, 12, 31),
        })

    @staticmethod
    def _round_up_percent(ratio):
        # § 50 ods. 2: "zaokrúhľuje na dve desatinné miesta nahor". The
        # epsilon keeps 0.8 (an exact 80 %) from rounding up to 81.
        return float(min(100, math.ceil(ratio * 100.0 - 1e-9)))

    def action_compute_final(self):
        for rec in self:
            ret = rec._year_return()
            lines = ret._period_move_lines()
            numerator = ret._eval_tags(_NUMERATOR_FORMULA, lines)
            exempt = ret._eval_tags(_EXEMPT_FORMULA, lines)
            rec.write({"numerator": numerator, "exempt_amount": exempt})
            num = numerator - max(rec.excluded_amount, 0.0)
            exc = exempt - max(-rec.excluded_amount, 0.0)
            total = num + exc
            if num < 0.0 or exc < 0.0:
                raise UserError(_(
                    "The § 50 ods. 4 exclusion is larger than the supplies it "
                    "is taken from."))
            if total <= 0.0:
                raise UserError(_(
                    "The year %(year)s has no supplies to compute a § 50 "
                    "coefficient from.", year=rec.year))
            rec.write({"final_coefficient": rec._round_up_percent(num / total),
                       "final_computed": True})
        return True

    # -- the settlement ------------------------------------------------------

    def _par50_settlement_amounts(self):
        """Per (rate, input-VAT account): (deducted, full tax) over the year.

        The deducted part is what the § 50 tax lines put on the input-VAT
        account. The full tax is taken from the line's base and the tax's
        rate rather than from the repartition factor, which may have been
        changed since the document was posted.
        """
        self.ensure_one()
        taxes = self._par50_taxes()
        aml = self.env["account.move.line"].search([
            ("company_id", "=", self.company_id.id),
            ("parent_state", "=", "posted"),
            ("tax_line_id", "in", taxes.ids),
            ("account_id", "!=", False),
            ("date", ">=", date(self.year, 1, 1)),
            ("date", "<=", date(self.year, 12, 31)),
        ])
        out = {}
        for line in aml:
            if not line.tax_repartition_line_id.account_id:
                continue
            rate = line.tax_line_id.amount
            key = (rate, line.account_id)
            deducted, full = out.get(key, (0.0, 0.0))
            sign = -1.0 if line.balance < 0 else 1.0
            out[key] = (deducted + line.balance,
                        full + sign * abs(line.tax_base_amount) * rate / 100.0)
        return out

    def action_post_settlement(self):
        """§ 50 ods. 3: settle the year in its last tax period.

        Per rate, the difference between the tax the final coefficient allows
        and the tax deducted during the year moves between the input-VAT
        account and the cost account, on the return row of that rate (tag
        19 / 18 / 18a: r19 / r18 / r18a). A positive difference deducts more,
        a negative one returns part of the deduction. The next year's record
        is prepared with the final coefficient.
        """
        for rec in self:
            if rec.settlement_move_id:
                raise UserError(_("The year %(year)s is already settled.",
                                  year=rec.year))
            if not rec.final_computed and not rec.final_coefficient:
                raise UserError(_("Compute the final coefficient first."))
            if not rec.journal_id or not rec.expense_account_id:
                raise UserError(_("Choose the settlement journal and the cost "
                                  "account first."))
            country = rec.company_id.account_fiscal_country_id
            lines = []
            amounts = rec._par50_settlement_amounts()
            for (rate, account), (deducted, full) in sorted(
                    amounts.items(), key=lambda kv: (kv[0][0], kv[0][1].code)):
                diff = rec.currency_id.round(
                    full * rec.final_coefficient / 100.0 - deducted)
                if rec.currency_id.is_zero(diff):
                    continue
                tag_name = _SETTLEMENT_TAG_BY_RATE.get(rate)
                if not tag_name:
                    raise UserError(_(
                        "No return row for a § 50 tax at %(rate)s %%.",
                        rate=rate))
                tag = self.env["account.account.tag"]._get_tax_tags(
                    tag_name, country.id)
                label = _("§ 50 ods. 3 vysporiadanie %(year)s — %(rate)s %%",
                          year=rec.year, rate=rate)
                lines += [
                    (0, 0, {"name": label, "account_id": account.id,
                            "debit": max(diff, 0.0), "credit": max(-diff, 0.0),
                            "tax_tag_ids": [(6, 0, tag.ids)]}),
                    (0, 0, {"name": label,
                            "account_id": rec.expense_account_id.id,
                            "debit": max(-diff, 0.0), "credit": max(diff, 0.0)}),
                ]
            rec._par50_prepare_next_year()
            if not lines:
                continue
            move = self.env["account.move"].create({
                "move_type": "entry",
                "company_id": rec.company_id.id,
                "journal_id": rec.journal_id.id,
                "date": date(rec.year, 12, 31),
                "ref": _("§ 50 koeficient %(year)s: %(used)s %% → %(final)s %%",
                         year=rec.year, used=int(rec.coefficient),
                         final=int(rec.final_coefficient)),
                "line_ids": lines,
            })
            move.action_post()
            rec.settlement_move_id = move
        return True

    def _par50_prepare_next_year(self):
        """§ 50 ods. 2: this year's final coefficient is next year's — also
        when the settlement has nothing to post."""
        self.ensure_one()
        if not self.search([("company_id", "=", self.company_id.id),
                            ("year", "=", self.year + 1)]):
            self.copy({"year": self.year + 1,
                       "coefficient": self.final_coefficient,
                       "final_coefficient": 0.0, "numerator": 0.0,
                       "exempt_amount": 0.0, "excluded_amount": 0.0})
