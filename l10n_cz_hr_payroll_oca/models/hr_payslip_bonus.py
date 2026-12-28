# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""How many quarters a bonus is for (§ 358 zákoníku práce)."""

from odoo import fields, models


class HrPayslipInput(models.Model):
    _inherit = "hr.payslip.input"

    l10n_cz_bonus_quarters = fields.Integer(
        string="Quarters Covered (CZ)",
        default=1,
        help="How many calendar quarters this bonus is for: 2 for a half-year "
        "bonus, 4 for an annual one. The average earnings count one quarter's "
        "share of it, by the time worked, in each of that many quarters, "
        "starting with the one it is paid in (§ 358 zákoníku práce). Pay and "
        "deductions do not depend on it.",
    )

    _sql_constraints = [
        (
            "l10n_cz_bonus_quarters_positive",
            "CHECK (l10n_cz_bonus_quarters >= 1)",
            "A bonus covers at least one quarter.",
        ),
    ]


class HrPayslip(models.Model):
    _name = "hr.payslip"
    _inherit = ["hr.payslip", "l10n.cz.payslip.bonus.mixin"]

    company_country_code = fields.Char(related="company_id.country_code")

    def _l10n_cz_bonus_source(self):
        self.ensure_one()
        # A refund is a copy with the inputs, marked as a credit note.
        return self, -1 if self.credit_note else 1

    def _l10n_cz_bonus_calendar(self):
        self.ensure_one()
        contract = self._l10n_cz_version()
        return (contract.resource_calendar_id
                or self.employee_id.resource_calendar_id)
