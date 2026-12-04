# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    cssk_guardrails_banner = fields.Boolean(
        string="Statutory warnings on documents",
        default=False,
        help="Show the statutory checks marked for the banner on the invoice "
        "or bill itself. Off by default: a rule should reach the banner only "
        "after its findings were checked on this company's data.")
    cssk_guardrails_vies_max_age = fields.Integer(
        string="VIES confirmation valid for (days)",
        default=365,
        help="A VIES confirmation older than this counts as not checked. "
        "0: any confirmation counts, however old.")
