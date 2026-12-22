# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The Czech guard on the dated rule parameters (l10n_cssk_hr_rule_parameter_oca)."""

from odoo import api, models

from odoo.addons.l10n_cz_hr_payroll_base.models.annual_parameters import (
    check_annual_value,
)


class HrRuleParameter(models.Model):
    _inherit = "hr.rule.parameter"

    @api.model
    def _check_parameter_value(self, code, date, value):
        super()._check_parameter_value(code, date, value)
        check_annual_value(code, date, value.date_from)
