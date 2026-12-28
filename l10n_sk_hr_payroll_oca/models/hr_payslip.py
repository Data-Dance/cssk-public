# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import calendar as _calendar
from datetime import date, datetime, time, timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, models

from ..sick_pay import merge_spans, round_sick_pay, sick_pay_amount, split_sick_days

# Leave-type payroll codes that COUNT AS AN ABSENCE (they cut worked days, so
# the basic wage is prorated down for them). Holiday / paid obstacle are added
# back as náhrada at priemerný zárobok by their own rules; PN drives the
# employer sick-pay náhrada; family care / unpaid leave are simply unpaid.
# § 142 obstacles on the EMPLOYER's side, each paid at its own statutory
# percentage of average earnings (100 / 50 / 100 / 60). They cannot share one
# bucket the way the § 141 employee-side reasons do: the worked-day line is
# keyed by code, so a single bucket would lose the rate and pay everything at
# 100 % — which is what happened before these existed.
L10N_SK_EMPLOYER_OBSTACLE_CODES = (
    "PREKAZKA_PRESTOJ",
    "PREKAZKA_POCASIE",
    "PREKAZKA_INE",
    "PREKAZKA_VAZNE",
)

# Materská / rodičovská / otcovská (§ 166). The employer pays NOTHING — these
# are dávky of the Sociálna poisťovňa — so they behave like OČR.
L10N_SK_FAMILY_LEAVE_CODES = ("MATERSKA", "RODICOVSKA", "OTCOVSKA")

L10N_SK_ABSENCE_CODES = (
    "DOVOLENKA", "PN", "OCR", "NEPLATENE", "OBSTACLE",
) + L10N_SK_EMPLOYER_OBSTACLE_CODES + L10N_SK_FAMILY_LEAVE_CODES


class HrPayslip(models.Model):
    _inherit = "hr.payslip"

    def _cssk_payslip_line_direction(self):
        """A refund's copied lines are positive: they count back."""
        self.ensure_one()
        return -1 if self.credit_note else 1

    def l10n_sk_absence_codes(self):
        """The worked-day codes that count as an absence, for the BASIC rule.

        Exposed as a method so the rule body reads the list instead of keeping
        its own copy: adding an absence type in one place and forgetting the
        other silently stops prorating the wage for it.
        """
        return L10N_SK_ABSENCE_CODES

    def rule_parameter(self, code):
        """Accessor for dated statutory parameters.

        Returns the value of the ``hr.rule.parameter`` with ``code`` that is
        effective at the payslip ``date_to``.
        """
        self.ensure_one()
        return self.env["hr.rule.parameter"]._get_parameter_value(code, self.date_to)

    # ------------------------------------------------------------------
    # Absence -> payroll code mapping
    # ------------------------------------------------------------------
    def _compute_leave_days(self, contract, day_from, day_to):
        """Key each leave worked-day line by its Slovak payroll code.

        The upstream OCA engine keys the per-leave-type worked-day line on
        ``holiday_status_id.work_entry_type_id.code`` (defaulting to ``GLOBAL``
        when the optional ``hr_work_entry`` stack is absent, as it is here).
        We instead key it on ``hr.leave.type.l10n_sk_payroll_code`` so the
        Slovak rules can tell holiday / PN / OČR / unpaid / obstacle apart
        without depending on the work-entry stack. Reimplemented from
        ``payroll/models/hr_payslip.py:_compute_leave_days`` (OCA 18.0); only
        the ``code``/``sequence`` source is changed.
        """
        from pytz import timezone

        leaves_positive = (
            self.env["ir.config_parameter"].sudo().get_param("payroll.leaves_positive")
        )
        leaves = {}
        calendar = contract.resource_calendar_id
        tz = timezone(calendar.tz)
        day_leave_intervals = contract.employee_id.list_leaves(
            day_from, day_to, calendar=contract.resource_calendar_id
        )
        for day, hours, leave in day_leave_intervals:
            holiday = leave[:1].holiday_id
            leave_type = holiday.holiday_status_id
            # Cross-install: a CZ leave type carries its own code; key it
            # correctly even when this SK override wins the hr.payslip MRO.
            sk_code = leave_type.l10n_sk_payroll_code or getattr(
                leave_type, "l10n_cz_payroll_code", False
            )
            current_leave_struct = leaves.setdefault(
                leave_type,
                {
                    "name": leave_type.name or _("Global Leaves"),
                    "sequence": 5,
                    "code": sk_code or "GLOBAL",
                    "number_of_days": 0.0,
                    "number_of_hours": 0.0,
                    "contract_id": contract.id,
                },
            )
            if leaves_positive:
                current_leave_struct["number_of_hours"] += hours
            else:
                current_leave_struct["number_of_hours"] -= hours
            work_hours = calendar.get_work_hours_count(
                tz.localize(datetime.combine(day, time.min)),
                tz.localize(datetime.combine(day, time.max)),
                compute_leaves=False,
            )
            if work_hours:
                if leaves_positive:
                    current_leave_struct["number_of_days"] += hours / work_hours
                else:
                    current_leave_struct["number_of_days"] -= hours / work_hours
        return leaves.values()

    # ------------------------------------------------------------------
    # Average earnings (priemerný zárobok, §134 Zákonníka práce)
    # ------------------------------------------------------------------
    def _l10n_sk_previous_quarter(self):
        """Rozhodujúce obdobie = the calendar quarter BEFORE the payslip's."""
        self.ensure_one()
        d = self.date_from
        q_index = (d.month - 1) // 3  # 0..3
        year, pq = d.year, q_index - 1
        if pq < 0:
            pq, year = 3, year - 1
        start_month = pq * 3 + 1
        end_month = start_month + 2
        q_start = date(year, start_month, 1)
        q_end = date(year, end_month, _calendar.monthrange(year, end_month)[1])
        return q_start, q_end

    def _l10n_sk_confirmed_payslips(self, date_from, date_to):
        """The employee's confirmed payslips between two days."""
        self.ensure_one()
        return self.search([
            ("employee_id", "=", self.employee_id.id),
            # Only a CONFIRMED payslip counts. §134 keys on the wage
            # "zúčtovaná" in the determining period, and a payslip in the
            # engine's "verify" (Waiting) state has been computed but not
            # confirmed. There is no "paid" state on this engine.
            ("state", "=", "done"),
            ("date_from", ">=", date_from),
            ("date_to", "<=", date_to),
            ("id", "!=", self.id),
        ])

    def l10n_sk_average_hourly_earnings(self):
        """Priemerný hodinový zárobok per §134 Zákonníka práce (č. 311/2001).

        Rozhodujúce obdobie = the previous calendar quarter. The average hourly
        earnings = gross wage credited in that quarter (EXCLUDING wage
        replacements / náhrady) ÷ hours worked in that quarter, rounded to 4
        decimals. If the employee did not work at least 168 hours in the
        determining period (§134 ods. 3) the probable earnings (pravdepodobný
        zárobok) are used instead — here the current contract wage over the
        month's scheduled hours. Finally the statutory floor applies: if the
        result is below the hourly minimum wage it is raised to it (§134 ods. 5).

        Sources: podnikajte.sk "Priemerný zárobok (dovolenkový priemer)"
        <https://www.podnikajte.sk/zamestnanci-a-hr/priemerny-zarobok-dovolenkovy-priemer>,
        Národný inšpektorát práce <https://www.ip.gov.sk/faq/104739/>,
        §134 zákona č. 311/2001 Z. z. (Zákonník práce).

        SIMPLIFICATIONS: (a) the "counted gross" is the GROSS line less the SK
        náhrada lines rather than a from-scratch §118 wage classification; (b)
        the ≥21-days alternative to the ≥168-hours test is not modelled.
        """
        self.ensure_one()
        min_hourly = self.rule_parameter("l10n_sk_min_hourly_wage")
        slips = self._l10n_sk_confirmed_payslips(*self._l10n_sk_previous_quarter())
        gross = 0.0
        hours = 0.0
        for slip in slips:
            # The OCA engine refunds a payslip by confirming a copy marked as
            # a credit note, with the same positive lines and worked days:
            # it takes the refunded payslip back.
            sign = -1 if slip.credit_note else 1
            for line in slip.line_ids:
                if line.code == "GROSS":
                    gross += sign * line.total
                elif line.code in ("DOVOLENKA_NAHRADA", "OBSTACLE_NAHRADA",
                                   "PREKAZKA_NAHRADA"):
                    # náhrady are excluded from the priemerný-zárobok base
                    gross -= sign * line.total
            for wd in slip.worked_days_line_ids:
                if wd.code == "WORK100":
                    hours += sign * wd.number_of_hours
        # § 134 ods. 6: a bonus for several quarters counts by its shares.
        gross += self._l10n_sk_average_bonus_adjustment(slips, hours)
        if hours >= 168.0 and gross > 0.0:
            phz = round(gross / hours, 4)
        else:
            sched_hours = self.l10n_sk_scheduled_hours()
            phz = round(self.contract_id.wage / sched_hours, 4) if sched_hours else 0.0
        return max(phz, min_hourly)

    def l10n_sk_scheduled_days(self):
        """Full scheduled working days in the payslip period.

        Denominator for the partial-month proration of the basic wage: unlike
        ``worked_days.WORK100`` (which the engine clamps to the contract start
        date), this counts the working days of the WHOLE payslip period per the
        resource calendar, ignoring the contract start/end. For a full month the
        two are equal, so the basic wage is unchanged; for a mid-month hire or
        leaver the worked days are fewer and the wage is prorated.
        """
        self.ensure_one()
        contract = self.contract_id
        calendar = contract.resource_calendar_id
        if not calendar:
            return 0.0
        data = self.employee_id._get_work_days_data_batch(
            datetime.combine(self.date_from, time.min),
            datetime.combine(self.date_to, time.max),
            calendar=calendar,
            compute_leaves=False,
        )
        return data.get(self.employee_id.id, {}).get("days", 0.0)

    def l10n_sk_pn_split(self, tier1_days, employer_days):
        """Calendar-day sick-pay split for this payslip, from the PN leaves.

        Returns ``(tier1, tier2, calendar_days)``, or ``False`` when no
        validated PN leave reaches the period.
        """
        spans = self._l10n_sk_pn_spans()
        if spans is False:
            return False
        first, last = self._l10n_sk_pn_payment_period()
        return split_sick_days(spans, first, last, tier1_days, employer_days)

    def _l10n_sk_pn_spans(self):
        """The validated PN spans of this company, with their real onset."""
        self.ensure_one()
        leaves = self.env["hr.leave"].sudo().search(
            [
                ("employee_id", "=", self.employee_id.id),
                ("company_id", "=", self.company_id.id),
                ("state", "=", "validate"),
                ("request_date_from", "<=", self.date_to),
                ("request_date_to", ">=", self.date_from - timedelta(days=366)),
                ("holiday_status_id.l10n_sk_payroll_code", "=", "PN"),
            ]
        )
        spans = [(x.request_date_from, x.request_date_to) for x in leaves]
        if not any(
            start <= self.date_to and end >= self.date_from for start, end in spans
        ):
            return False
        return merge_spans(spans)

    def _l10n_sk_pn_payment_period(self):
        """The employer stops paying when the employment ends."""
        contract = self.contract_id
        first, last = self.date_from, self.date_to
        if contract.date_start:
            first = max(first, contract.date_start)
        if contract.date_end:
            last = min(last, contract.date_end)
        return first, last

    def l10n_sk_pn_compensation(self, daily_base):
        """Employer sick pay from the native PN episodes.

        Each episode uses the statutory terms in force at its onset: a PN that
        began in 2025 keeps the ten-day employer period and the 2025 daily-base
        cap in 2026 (§ 8 ods. 7 zákona 462/2003). Payment stops at the end of
        the employment without restarting the day count. The daily base is cut
        to four decimals (§ 8 ods. 8) and the sum rounded UP to the cent
        (§ 10 ods. 2). ``False`` means no native episode; 0 is a real result.
        """
        spans = self._l10n_sk_pn_spans()
        if spans is False:
            return False
        first, last = self._l10n_sk_pn_payment_period()
        Param = self.env["hr.rule.parameter"]
        total = 0
        for start, end in spans:
            if start > last or end < first:
                continue

            def parameter(code, _start=start):
                return Param._get_parameter_value(code, _start)

            tier1, tier2, _calendar_days = split_sick_days(
                [(start, end)],
                first,
                last,
                parameter("l10n_sk_pn_tier1_days"),
                parameter("l10n_sk_pn_employer_days"),
            )
            capped = min(daily_base, parameter("l10n_sk_pn_max_dvz"))
            total += sick_pay_amount(
                capped,
                tier1,
                tier2,
                parameter("l10n_sk_pn_rate_tier1") / 100.0,
                parameter("l10n_sk_pn_rate_tier2") / 100.0,
            )
        return round_sick_pay(total)

    def l10n_sk_pn_manual_compensation(self, daily_base, tier1, tier2, rate1, rate2):
        """The manual fallback, on the same statutory rounding."""
        return round_sick_pay(sick_pay_amount(daily_base, tier1, tier2, rate1, rate2))

    def l10n_sk_scheduled_hours(self):
        """Full scheduled working HOURS of the whole payslip period.

        Companion to :meth:`l10n_sk_scheduled_days`; used as the denominator of
        the probable-earnings (pravdepodobný zárobok) fallback.
        """
        self.ensure_one()
        calendar = self.contract_id.resource_calendar_id
        if not calendar:
            return 0.0
        data = self.employee_id._get_work_days_data_batch(
            datetime.combine(self.date_from, time.min),
            datetime.combine(self.date_to, time.max),
            calendar=calendar,
            compute_leaves=False,
        )
        return data.get(self.employee_id.id, {}).get("hours", 0.0)

    def _get_baselocaldict(self, contracts):
        # The payroll engine only injects ``math`` (via tools) into the
        # salary-rule namespace.  The Slovak income-tax rules need date helpers,
        # so we also expose ``relativedelta``.
        localdict = super()._get_baselocaldict(contracts)
        localdict["relativedelta"] = relativedelta
        return localdict
