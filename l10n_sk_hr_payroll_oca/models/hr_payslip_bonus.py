# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""A bonus for a period longer than a calendar quarter in the average earnings.

§ 134 ods. 6 Zákonníka práce (zákon č. 311/2001 Z. z.): of a wage provided for
longer than a calendar quarter only the part that falls on one quarter counts
in the determining quarter it is accounted in. The rest counts in the next
determining quarters, as many as the wage is provided for, and each part is
weighed by the time worked out of the working-time fund of its quarter. A
bonus for a work or life anniversary (§ 118 ods. 3) is a wage for four
quarters.

So a bonus input says how many quarters it is for
(``l10n_sk_bonus_quarters``). In the average of a determining quarter:

* the whole amounts of the long bonuses paid in that quarter are taken out;
* one quarter's share of every long bonus still running is put in: the
  quarter the bonus is paid in is the first, the following quarters are the
  rest;
* the shares are weighed by the hours worked over the working-time fund of
  the quarter, at most by one: overtime cannot count more than was paid. What
  an absence cuts off a share is not carried further.

The same calculation as in ``l10n_sk_hr_payroll_base`` for the Enterprise
engine; this module does not depend on that one.
"""

from datetime import datetime, time

from dateutil.relativedelta import relativedelta

from odoo import fields, models


class HrPayslipInput(models.Model):
    _inherit = "hr.payslip.input"

    l10n_sk_bonus_quarters = fields.Integer(
        string="Quarters Covered (SK)",
        default=1,
        help="How many calendar quarters this bonus is for: 2 for a half-year "
        "bonus, 4 for an annual one or for an anniversary. The average earnings "
        "count one quarter's share of it, by the time worked, in each of that "
        "many quarters, starting with the one it is paid in (§ 134 ods. 6 "
        "Zákonníka práce). Pay and deductions do not depend on it.",
    )

    _sql_constraints = [
        (
            "l10n_sk_bonus_quarters_positive",
            "CHECK (l10n_sk_bonus_quarters >= 1)",
            "A bonus covers at least one quarter.",
        ),
    ]


class HrPayslip(models.Model):
    _inherit = "hr.payslip"

    company_country_code = fields.Char(related="company_id.country_code")

    def _l10n_sk_bonus_source(self):
        self.ensure_one()
        # A refund is a copy with the inputs, marked as a credit note.
        return self, -1 if self.credit_note else 1

    def _l10n_sk_bonus_calendar(self):
        self.ensure_one()
        contract = self.contract_id
        return contract.resource_calendar_id

    # ------------------------------------------------------------------
    # The calculation
    # ------------------------------------------------------------------
    def _l10n_sk_long_bonuses(self):
        """``[(amount, quarters)]`` of the bonuses for more than one quarter."""
        self.ensure_one()
        source, sign = self._l10n_sk_bonus_source()
        return [
            (sign * round(line.amount, 2), line.l10n_sk_bonus_quarters)
            for line in source.input_line_ids
            if line.code == "BONUS" and line.l10n_sk_bonus_quarters > 1
        ]

    def _l10n_sk_average_bonus_adjustment(self, payslips, worked_hours):
        """What the long bonuses change in the wage of the determining quarter.

        ``payslips`` are those of the determining quarter, whose wage holds
        the bonuses whole; ``worked_hours`` are the hours worked in them.
        """
        self.ensure_one()
        quarter = self._l10n_sk_previous_quarter()[0]
        longest = max(
            self.env["hr.payslip.input"].search([
                ("payslip_id.employee_id", "=", self.employee_id.id),
                ("l10n_sk_bonus_quarters", ">", 1),
            ]).mapped("l10n_sk_bonus_quarters"),
            default=1,
        )
        if longest == 1:
            return 0.0
        whole = sum(
            amount for slip in payslips for amount, _q in slip._l10n_sk_long_bonuses()
        )
        earlier = self._l10n_sk_confirmed_payslips(
            quarter - relativedelta(months=3 * (longest - 1)),
            quarter - relativedelta(days=1),
        )
        shares = 0.0
        for slip in payslips | earlier:
            months = (quarter.year - slip.date_from.year) * 12
            months += quarter.month - slip.date_from.month
            # 0 in the determining quarter, 1 in the one before it, ...
            age = max((months + 2) // 3, 0)
            shares += sum(
                amount / quarters
                for amount, quarters in slip._l10n_sk_long_bonuses()
                if age < quarters
            )
        return shares * self._l10n_sk_worked_share(payslips, worked_hours) - whole

    def _l10n_sk_worked_share(self, payslips, worked_hours):
        """Hours worked over the working-time fund of the determining quarter.

        Each month's fund is that of the calendar its payslip was computed on,
        so a change of the working time inside the quarter is followed.
        """
        quarter = self._l10n_sk_previous_quarter()[0]
        fund = 0.0
        for offset in range(3):
            first = quarter + relativedelta(months=offset)
            last = first + relativedelta(months=1, days=-1)
            of_month = payslips.filtered(
                lambda slip, a=first, b=last: a <= slip.date_from <= b
            )
            calendar = (of_month or payslips or self)[:1]._l10n_sk_bonus_calendar()
            if not calendar:
                continue
            fund += self.employee_id._get_work_days_data_batch(
                datetime.combine(first, time.min),
                datetime.combine(last, time.max),
                calendar=calendar,
                compute_leaves=False,
            )[self.employee_id.id]["hours"]
        if not fund:
            return 1.0
        return min(max(worked_hours / fund, 0.0), 1.0)
