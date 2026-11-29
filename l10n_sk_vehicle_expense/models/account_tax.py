# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class AccountTax(models.Model):
    _inherit = "account.tax"

    l10n_sk_par85n = fields.Boolean(
        string="Vehicle VAT limited by § 85n",
        help="The VAT this tax leaves undeducted is the 50 % that § 85n of "
        "the VAT Act withholds on a passenger vehicle. Under § 52zzzk of the "
        "Income Tax Act it is then not a tax expense, and on a purchased "
        "vehicle not part of its tax entry price: the tax depreciation board "
        "leaves it out of the entry value it proposes.",
    )

    # -- § 85n: the DOCUMENT deducts half of its VAT, rounded up ----------
    @api.model
    def _add_accounting_data_in_base_lines_tax_details(
            self, base_lines, company, include_caba_tags=False):
        """Split the vehicle VAT once per document, not once per bill line.

        Odoo splits a tax over its repartition legs base line by base line,
        so every line with an odd cent of VAT rounds its deducted half up:
        two such lines with 75.46 of VAT deducted 37.74, where half of the
        document's VAT is 37.73. What is deducted is half of the VAT of the
        DOCUMENT, rounded half up, and the rest is the cost.

        This is the one place where the engine has the legs of every base
        line of a document in hand and has not yet added them up into tax
        lines (``_prepare_tax_lines`` does that next), so a cent can be moved
        between two legs of one base line without touching the tax of any
        line or of the document.
        """
        super()._add_accounting_data_in_base_lines_tax_details(
            base_lines, company, include_caba_tags=include_caba_tags)
        self._l10n_sk_par85n_split_per_document(base_lines, company)

    @api.model
    def _l10n_sk_par85n_split_per_document(self, base_lines, company):
        # {(tax, currency): [(deducted leg, undeducted leg), ...]}
        per_tax = {}
        for base_line in base_lines:
            currency = base_line["currency_id"] or company.currency_id
            for tax_data in base_line["tax_details"]["taxes_data"]:
                tax = tax_data["tax"]
                if not tax.l10n_sk_par85n or tax_data.get("is_reverse_charge"):
                    continue
                legs = tax_data.get("tax_reps_data") or []
                deducted = [
                    leg for leg in legs if leg["tax_rep"].use_in_tax_closing]
                undeducted = [
                    leg for leg in legs
                    if not leg["tax_rep"].use_in_tax_closing]
                # Only the shape § 85n describes; anything else is somebody's
                # own tax and is left as the engine split it.
                if len(deducted) != 1 or len(undeducted) != 1:
                    continue
                per_tax.setdefault((tax, currency), []).append(
                    (deducted[0], undeducted[0]))
        for (_tax, currency), pairs in per_tax.items():
            for field, cur in (("tax_amount_currency", currency),
                               ("tax_amount", company.currency_id)):
                self._l10n_sk_par85n_move_cents(pairs, field, cur)

    @api.model
    def _l10n_sk_par85n_move_cents(self, pairs, field, currency):
        """Make the deducted legs of ``pairs`` sum to their share of the
        whole, rounded half up, by moving cents between the two legs of the
        largest pair. The sum of each pair, and so every total, is kept."""
        deducted = sum(pair[0][field] for pair in pairs)
        total = currency.round(deducted + sum(pair[1][field] for pair in pairs))
        factor = pairs[0][0]["tax_rep"].factor
        whole = factor + pairs[0][1]["tax_rep"].factor
        if not whole:
            return
        delta = currency.round(
            currency.round(total * factor / whole) - deducted)
        if currency.is_zero(delta):
            return
        anchor = max(pairs, key=lambda pair: abs(pair[0][field]))
        anchor[0][field] += delta
        anchor[1][field] -= delta
