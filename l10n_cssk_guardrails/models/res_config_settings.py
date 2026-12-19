# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    cssk_guardrails_banner = fields.Boolean(
        related="company_id.cssk_guardrails_banner", readonly=False)
    cssk_guardrails_supply_early_days = fields.Integer(
        related="company_id.cssk_guardrails_supply_early_days", readonly=False)
    cssk_guardrails_vies_max_age = fields.Integer(
        related="company_id.cssk_guardrails_vies_max_age", readonly=False)
