# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResCompany(models.Model):
    _inherit = "res.company"

    # The statute's own term (vyhláška MF SR č. 378/2011 Z. z.), so the label
    # stays Slovak.
    l10n_sk_tax_account_number = fields.Char(
        string="Osobný účet daňovníka (OÚD)",
        size=10,
        help="The ten-digit base number of the company's accounts at the "
             "Štátna pokladnica, as the daňový úrad gave it (without the "
             "six-digit prefix that names the tax). When set, a tax payment "
             "to an account with a different number (someone else's tax paid "
             "from the company's account) is recognised but never booked "
             "automatically.",
    )

    @api.constrains("l10n_sk_tax_account_number")
    def _check_l10n_sk_tax_account_number(self):
        for company in self:
            number = company.l10n_sk_tax_account_number
            if number and not re.fullmatch(r"\d{10}", number):
                raise ValidationError(_("The osobný účet daňovníka is ten digits."))
