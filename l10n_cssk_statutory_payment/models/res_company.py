# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    cssk_statutory_auto_book = fields.Boolean(
        string="Book statutory payments on import",
        help="Statement lines recognised by a rule marked 'Book automatically' "
             "are booked to the payment type's account as soon as they are "
             "imported. The others only get their type and period.",
    )
