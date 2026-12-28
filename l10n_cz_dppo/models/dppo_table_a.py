# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Příloha č. 1 II. oddílu, tabulka A: ř. 40 broken down by účtová skupina.

ř. 40 is "výdaje (náklady) neuznávané za výdaje vynaložené k dosažení,
zajištění a udržení příjmů", and the form wants its total to equal ř. 13 of
this table (VetaE/@kc_dpp_a12: "Výsledná částka na řádku 13 tabulky musí být
shodná s částkou na ř. 40 II. oddílu"). The table has twelve rows (VetaU,
maxOccurs 12), each a účtová skupina named in words (naz_uc_skup, at most 60
characters) and an amount in whole crowns (kc_1a).

The rows are entered, not derived: which part of a nákladový účet is
non-deductible is a judgement on the individual expense, and the chart does
not record it.
"""

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

#: VetaU maxOccurs in dppdp9_epo2.xsd and dppd10_epo2.xsd.
TABLE_A_MAX_ROWS = 12


class L10nCzDppoTableALine(models.Model):
    _name = "l10n.cz.dppo.table.a.line"
    _description = "DPPO Příloha č. 1, tabulka A"
    _order = "return_id, sequence, id"

    return_id = fields.Many2one(
        "cssk.income.tax.return", required=True, ondelete="cascade",
        index=True)
    sequence = fields.Integer(default=10)
    # Statutory wording of the form, untranslated (see the module's doc).
    name = fields.Char(
        string="Účtová skupina", required=True, size=60,
        help="The účtová skupina in words, as the form prints it, e.g. "
             "\"51 – Služby\". At most 60 characters (naz_uc_skup).")
    amount = fields.Monetary(
        string="Částka", currency_field="currency_id",
        help="Non-deductible expenses booked in this účtová skupina, in "
             "whole crowns. Filed rounded half up (kc_1a).")
    currency_id = fields.Many2one(related="return_id.currency_id")

    @api.constrains("return_id")
    def _check_row_count(self):
        for ret in self.mapped("return_id"):
            if len(ret.l10n_cz_table_a_ids) > TABLE_A_MAX_ROWS:
                raise ValidationError(_(
                    "Příloha č. 1, tabulka A has %(max)s rows. Group the "
                    "non-deductible expenses of %(ret)s into at most %(max)s "
                    "účtové skupiny.",
                    max=TABLE_A_MAX_ROWS, ret=ret.display_name))
