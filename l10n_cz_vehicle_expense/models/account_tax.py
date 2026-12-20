# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""§ 72 odst. 3 a 4 ZDPH: the input VAT of a vybraný osobní automobil.

"U pořízení vybraného osobního automobilu, který je dlouhodobým majetkem
plátce, se pro účely daně z přidané hodnoty za částku daně na vstupu
považuje a) částka 420000 Kč, pokud daň na vstupu podle odstavce 2 je u
pořízení tohoto automobilu nejméně 420000 Kč, nebo b) daň na vstupu podle
odstavce 2". (odst. 3) Odst. 4 lets the technical improvements of the car
use what the acquisition left of the same 420 000 Kč.

The limit is an amount per car, not a share, so no fixed repartition can
state it. The tax carries two legs: the deduction, on 343 with the tags of
its row, at 100 %, and a second leg at 0 % with no account and no tag. For
each document the hook below moves the VAT above the car's limit from the
first to the second; with no account of its own that leg books on the
account of the bill line, the car, so the VAT that cannot be deducted
becomes part of its cost. The base is not touched: the tax administration
has the base reported in full and the tax up to the limit, on ř. 40 / 47 and
in B.2 of the kontrolní hlášení alike (Informace GFŘ č. j.
2032/24/7100-30116-010207, bod 8).
"""

from datetime import date

from odoo import api, fields, models

#: § 72 odst. 3 písm. a).
PAR72_VAT_LIMIT = 420000.0

#: Zákon č. 180/2026 Sb., část třetí, bod 9, repeals § 72 odst. 3, 4 and 10
#: from 1. 1. 2027: a right to deduct that arises from that day has no
#: limit. Its § 33 keeps the limit, for a right that arose from 1. 1. 2024,
#: only where the car or its technical improvement was "uveden[o] do stavu
#: způsobilého k užívání přede dnem nabytí účinnosti tohoto zákona" (odst.
#: 4); where it is made usable from 1. 1. 2027 the limit is not applied at
#: all (odst. 5), and a deduction already claimed under it may be raised in
#: a dodatečné přiznání by the end of January 2027 (odst. 6).
PAR72_REPEALED_FROM = date(2027, 1, 1)
PAR72_TRANSITION_FROM = date(2024, 1, 1)


class AccountTax(models.Model):
    _inherit = "account.tax"

    l10n_cz_par72 = fields.Boolean(
        string="Vybraný osobní automobil (§ 72 odst. 3)",
        help="Input VAT of this tax counts only up to 420 000 Kč per car, "
             "acquisition and technical improvements together. The rest "
             "goes to the tax's undeducted leg and into the cost of the "
             "car.")
    l10n_cz_par72_source_tax_id = fields.Many2one(
        "account.tax", string="Vytvořeno z daně", copy=False,
        ondelete="set null", index="btree_not_null",
        help="The purchase tax this car tax was copied from; how the "
             "module recognises a tax it already made.")

    def _cssk_statement_reads_deducted_tax(self):
        """B.2 of the kontrolní hlášení carries the tax up to the limit
        ("Shodným způsobem bude přijaté zdanitelné plnění vykázané i v
        rámci části B.2 kontrolního hlášení", Informace GFŘ, bod 8). The
        control-statement engine is not a dependency: without it there is
        nothing to call up to."""
        self.ensure_one()
        if self.l10n_cz_par72:
            return True
        parent = getattr(super(), "_cssk_statement_reads_deducted_tax", None)
        return parent() if parent else False

    @api.model
    def _add_accounting_data_in_base_lines_tax_details(
            self, base_lines, company, include_caba_tags=False):
        """Cap the deducted VAT once per document.

        The one place where the engine has the legs of every base line of
        a document in hand and has not yet added them up into tax lines.
        """
        super()._add_accounting_data_in_base_lines_tax_details(
            base_lines, company, include_caba_tags=include_caba_tags)
        self._l10n_cz_par72_cap_per_document(base_lines, company)

    @api.model
    def _l10n_cz_par72_legs(self, base_lines):
        """``[(deducted leg, undeducted leg, document currency)]`` of the
        car taxes, and the document they belong to (an ``account.move`` or
        nothing)."""
        pairs = []
        move = None
        for base_line in base_lines:
            for tax_data in base_line["tax_details"]["taxes_data"]:
                tax = tax_data["tax"]
                if not tax.l10n_cz_par72 or tax_data.get("is_reverse_charge"):
                    continue
                legs = tax_data.get("tax_reps_data") or []
                deducted = [leg for leg in legs if leg["tax_rep"].factor > 0]
                undeducted = [
                    leg for leg in legs if not leg["tax_rep"].factor]
                # Only the shape this module makes; anything else is
                # somebody's own tax and is left as the engine split it.
                if len(deducted) != 1 or len(undeducted) != 1:
                    continue
                pairs.append(
                    (deducted[0], undeducted[0], base_line["currency_id"]))
                record = base_line.get("record")
                if move is None and record is not None \
                        and getattr(record, "_name", "") == "account.move.line":
                    move = record.move_id
        return pairs, move

    @api.model
    def _l10n_cz_par72_cap_per_document(self, base_lines, company):
        pairs, move = self._l10n_cz_par72_legs(base_lines)
        if not pairs:
            return
        currency = company.currency_id
        # The VAT of the DOCUMENT, lines of both signs netted: a discount
        # line lowers what the car was charged, it is not a second charge.
        net = currency.round(sum(
            pair[0]["tax_amount"] + pair[1]["tax_amount"] for pair in pairs))
        if currency.is_zero(net):
            return
        total = abs(net)
        if move:
            allowed = move._l10n_cz_par72_allowed(total, reverse=net < 0)
        else:
            allowed = min(total, PAR72_VAT_LIMIT)
        allowed = min(max(currency.round(allowed), 0.0), total)
        ratio = allowed / total
        self._l10n_cz_par72_move(
            pairs, "tax_amount", ratio, lambda pair: currency)
        self._l10n_cz_par72_move(
            pairs, "tax_amount_currency", ratio,
            lambda pair: pair[2] or currency)
        if currency.is_zero(allowed):
            self._l10n_cz_par72_drop_base_tags(base_lines)

    @api.model
    def _l10n_cz_par72_move(self, pairs, field, ratio, currency_of):
        """Leave ``ratio`` of each pair's VAT on its deducted leg and move
        the rest to the undeducted one. The sum of each pair, and so every
        total of the document, is kept; the largest pair takes the cents so
        that the deducted legs add up to the ratio of the whole. Rounded in
        the currency the amounts are in."""
        ordered = sorted(
            pairs, key=lambda pair: -abs(pair[0][field] + pair[1][field]))
        first = ordered[0]
        whole = sum(pair[0][field] + pair[1][field] for pair in pairs)
        target = currency_of(first).round(whole * ratio)
        done = 0.0
        for pair in ordered[1:]:
            rounding = currency_of(pair).round
            both = pair[0][field] + pair[1][field]
            keep = rounding(both * ratio)
            pair[0][field], pair[1][field] = keep, rounding(both - keep)
            done += keep
        rounding = currency_of(first).round
        both = first[0][field] + first[1][field]
        keep = rounding(target - done)
        first[0][field], first[1][field] = keep, rounding(both - keep)

    @api.model
    def _l10n_cz_par72_drop_base_tags(self, base_lines):
        """A document that deducts nothing is not a deduction to report.

        Where the car's limit was used up before (odst. 4 písm. a), the
        payer "neuplatní žádný nárok na odpočet daně". The return and the
        kontrolní hlášení list what is deducted, base in full and tax up to
        the limit; with no tax to deduct there is no row, and a base on
        ř. 40 with nothing beside it would be a deduction of nothing.
        """
        for base_line in base_lines:
            for tax_data in base_line["tax_details"]["taxes_data"]:
                tax = tax_data["tax"]
                if not tax.l10n_cz_par72 or tax_data.get("is_reverse_charge"):
                    continue
                tags = tax.repartition_line_ids.filtered(
                    lambda r: r.repartition_type == "base").tag_ids
                # Only the deduction's rows; a self-assessed tax keeps the
                # base tags of its output side on its reverse-charge half.
                deduction = tags.filtered(lambda t: any(
                    row in (t.name or "") for row in (
                        "VAT 40", "VAT 41", "VAT 42", "VAT 43", "VAT 44",
                        "VAT 47")))
                base_line["tax_tag_ids"] -= deduction
