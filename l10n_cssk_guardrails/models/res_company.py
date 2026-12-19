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
    cssk_guardrails_supply_early_days = fields.Integer(
        string="Ask about the previous month's supply (days)",
        default=5,
        help="An invoice dated within this many first days of a month is "
        "reported when nothing shows that its taxable supply date was "
        "considered: the supply may have been made in the previous month. "
        "0: never.")
    _cssk_guardrails_supply_early_days_range = models.Constraint(
        "CHECK (cssk_guardrails_supply_early_days BETWEEN 0 AND 31)",
        "The number of days at the beginning of the month must be between "
        "0 and 31.")
    cssk_guardrails_vies_max_age = fields.Integer(
        string="VIES confirmation valid for (days)",
        default=365,
        help="A VIES confirmation older than this counts as not checked. "
        "0: any confirmation counts, however old.")
