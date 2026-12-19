# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    cssk_vat_position_channel_id = fields.Many2one(
        "discuss.channel", string="VAT position digest channel",
        help="Every Monday the VAT position of the open period is posted to "
             "this channel, with what needs attention. No channel, no digest.",
    )
