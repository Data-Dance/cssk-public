# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = "account.move"

    def action_l10n_sk_fuel_split(self):
        self.ensure_one()
        if self.move_type not in ("in_invoice", "in_refund"):
            raise UserError(_("Fuel splitting applies to vendor bills."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Split fuel (§ 19 ods. 2 písm. l)"),
            "res_model": "l10n.sk.fuel.split",
            "view_mode": "form",
            "target": "new",
            "context": {"default_move_id": self.id},
        }

    def _inverse_tax_totals(self):
        """A VAT pinned in the tax totals keeps the § 85n split.

        Odoo puts the difference between its own VAT and the pinned one on the
        first tax line of the tax group, whichever leg of whichever tax that
        is. The pinned VAT is then right and its halves are not: of a VAT
        pinned to 32.91 the bill must deduct 16.46.
        """
        res = super()._inverse_tax_totals()
        for move in self:
            if move.state == "draft" and move.is_invoice(include_receipts=True):
                move._l10n_sk_par85n_split_tax_lines()
        return res

    def _l10n_sk_par85n_split_tax_lines(self):
        """Per § 85n tax, the tax lines on the VAT account take their share
        of that tax's VAT on this document, rounded half up; the other leg
        takes the rest. The VAT of the tax is not changed."""
        self.ensure_one()
        currency = self.currency_id
        tax_lines = self.line_ids.filtered(
            lambda line: line.tax_line_id.l10n_sk_par85n
            and line.tax_repartition_line_id.factor_percent > 0)
        for tax in tax_lines.tax_line_id:
            legs = tax_lines.filtered(lambda line: line.tax_line_id == tax)
            deducted = legs.filtered(
                lambda line: line.tax_repartition_line_id.use_in_tax_closing)
            undeducted = legs - deducted
            if not deducted or not undeducted:
                continue
            factor = deducted[0].tax_repartition_line_id.factor
            whole = factor + undeducted[0].tax_repartition_line_id.factor
            if not whole:
                continue
            total = currency.round(sum(legs.mapped("amount_currency")))
            delta = currency.round(
                currency.round(total * factor / whole)
                - sum(deducted.mapped("amount_currency")))
            if currency.is_zero(delta):
                continue
            # the largest line of each side carries it
            deducted.sorted(
                lambda line: -abs(line.amount_currency))[0].amount_currency += delta
            undeducted.sorted(
                lambda line: -abs(line.amount_currency))[0].amount_currency -= delta
