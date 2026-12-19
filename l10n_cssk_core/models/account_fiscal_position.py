# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import fields, models


class AccountFiscalPosition(models.Model):
    _inherit = "account.fiscal.position"

    cssk_vat_non_payer = fields.Boolean(
        string="Partner not a VAT payer",
        help="For contacts who are not VAT payers (SK neplatiteľ DPH, CZ "
        "neplátce DPH), typically a sole trader below the registration "
        "threshold. Their invoices carry no VAT, so a bill from them has "
        "nothing to deduct and reaches no row of the VAT return or the "
        "control statement. Detected automatically, such a position applies "
        "only to a contact WITHOUT a VAT number, so it can share its country "
        "with the domestic position and come before it.",
    )

    def _get_fpos_validation_functions(self, partner):
        """A non-payer position matches only a contact with no VAT number.

        Core can require a VAT number (``vat_required``) but cannot require
        its absence, so without this a domestic non-payer position placed
        before the domestic one would also catch every VAT payer, and placed
        after it would never be reached by a contact without a number: the
        EU positions come first, as the stock Slovak chart orders them, and
        their country group includes the home country.

        Deliberately the bare field, not ``_get_vat_required_valid``: with
        ``base_vat`` that also asks for a VIES answer, and a domestic VAT
        payer whose VIES check failed or never ran is still a payer — taking
        his VAT away on every bill is the worse mistake.
        """
        functions = super()._get_fpos_validation_functions(partner)
        has_vat = bool(partner.vat and partner.vat != "/")
        functions.append(lambda fpos: not fpos.cssk_vat_non_payer or not has_vat)
        return functions
