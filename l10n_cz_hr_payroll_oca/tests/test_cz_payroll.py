# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
#
# Asserts the Czech monthly payslip (2026 dated parameters):
#   * GROSS, employee social 7.1 %, employee health 4.5 %
#   * TAXBASE = gross (superhrubá abolished)
#   * 15 % income-tax advance and the taxpayer credit
#   * child tax benefit capped by the tax, and the daňový bonus payout surplus

import math
from datetime import date, datetime, time

from dateutil.relativedelta import relativedelta

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged
from odoo.tools.convert import convert_file


@tagged("post_install", "-at_install")
class TestCzPayroll(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env["res.company"].create(
            {"name": "CZ Test Co", "country_id": cls.env.ref("base.cz").id}
        )
        cls.env.user.company_ids |= cls.company
        cls.env.user.group_ids |= cls.env.ref("payroll.group_payroll_manager")
        cls.env.user.group_ids |= cls.env.ref(
            "hr_holidays.group_hr_holidays_manager"
        )
        cls.env = cls.env(context=dict(
            cls.env.context, allowed_company_ids=cls.company.ids))
        cls.calendar = cls.env["resource.calendar"].create(
            {"name": "CZ 40h/week", "company_id": cls.company.id}
        )
        cls.structure = cls.env.ref(
            "l10n_cz_hr_payroll_oca.hr_payroll_structure_cz_employee_salary"
        )

    def _employee(self, name, **version_vals):
        # In 19.0 there is no hr.contract model: the "contract" is the
        # employee's working version (hr.version). Create the employee (which
        # auto-creates version_id) with the version fields, then write the
        # remaining Czech attributes on the version.
        date_start = version_vals.pop("date_start", date(2024, 1, 1))
        wage = version_vals.pop("wage", 0.0)
        employee = self.env["hr.employee"].with_company(self.company).create(
            {
                "name": name,
                "company_id": self.company.id,
                "resource_calendar_id": self.calendar.id,
                "date_version": date_start,
                "contract_date_start": date_start,
                "wage": wage,
                "struct_id": self.structure.id,
            }
        )
        version = employee.version_id
        if version_vals:
            version.write(version_vals)
        return employee, version

    def _payslip(self, employee, contract, date_from=date(2026, 3, 1),
                 date_to=date(2026, 3, 31)):
        payslip = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "Payslip %s" % employee.name,
                    "employee_id": employee.id,
                    "contract_id": contract.id,
                    "struct_id": self.structure.id,
                    "company_id": self.company.id,
                    "date_from": date_from,
                    "date_to": date_to,
                }
            )
        )
        payslip.compute_sheet()
        return payslip

    def _payslip_with_inputs(self, employee, contract, inputs,
                             date_from=date(2026, 3, 1), date_to=date(2026, 3, 31)):
        payslip = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "Payslip %s" % employee.name,
                    "employee_id": employee.id,
                    "contract_id": contract.id,
                    "struct_id": self.structure.id,
                    "company_id": self.company.id,
                    "date_from": date_from,
                    "date_to": date_to,
                    "input_line_ids": [
                        (
                            0,
                            0,
                            {
                                "name": i["name"],
                                "code": i["code"],
                                "amount": i["amount"],
                                "contract_id": contract.id,
                            },
                        )
                        for i in inputs
                    ],
                }
            )
        )
        payslip.compute_sheet()
        return payslip

    def _t(self, payslip, code):
        return round(payslip.get_salary_line_total(code), 2)

    @staticmethod
    def _expected_health(gross, min_base, employer_pays=False):
        """(employee, employer) health premium by hand: 13.5 % rounded up,
        the employee's third rounded up, the min-base top-up on one side."""
        premium = math.ceil(round(gross * 0.135, 6))
        ee = math.ceil(round(premium / 3.0, 6))
        er = premium - ee
        if min_base > gross:
            topup = math.ceil(round(min_base * 0.135, 6)) - premium
            if employer_pays:
                er += topup
            else:
                ee += topup
        return ee, er

    def _part_time_calendar(self, hours_per_week):
        """5 equal week-days summing to *hours_per_week* (e.g. 20 -> 4 h/day)."""
        per_day = hours_per_week / 5.0
        return self.env["resource.calendar"].create(
            {
                "name": "CZ Part Time %sh" % hours_per_week,
                "company_id": self.company.id,
                "attendance_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "Day %s" % d,
                            "dayofweek": str(d),
                            "hour_from": 8.0,
                            "hour_to": 8.0 + per_day,
                            "day_period": "morning",
                        },
                    )
                    for d in range(5)
                ],
            }
        )

    def test_social_discount_part_time(self):
        """20 h/week + category over55, base within 1.5x avg -> 5 % discount."""
        cal = self._part_time_calendar(20)
        emp, con = self._employee(
            "Sleva PT",
            wage=20000.0,
            l10n_cz_tax_declaration=True,
            l10n_cz_social_discount_category="over55",
            resource_calendar_id=cal.id,
        )
        emp.resource_calendar_id = cal.id
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "GROSS"), 20000.0)
        # gross premium unchanged (PVPOJ reads this), discount is a separate line
        self.assertEqual(self._t(p, "SOCIALER"), 4960.0)          # 24.8 %
        self.assertEqual(self._t(p, "SOCIAL_DISCOUNT"), -1000.0)  # -5 % of 20000
        # employer cost reduced: 20000 + 4960 + 1800 - 1000
        self.assertEqual(self._t(p, "EMPLOYERCOST"), 25760.0)

    def test_social_discount_under21_full_time(self):
        """Under-21 is exempt from the 8-30 h/week band -> discount even full-time."""
        emp, con = self._employee(
            "Sleva U21",
            wage=20000.0,
            l10n_cz_tax_declaration=True,
            l10n_cz_social_discount_category="under21",
            # 20 h/week keeps 20000 above the hourly minimum wage, so the
            # § 111 top-up (l10n_cz_hr_payroll_surcharges_oca) cannot interfere.
            resource_calendar_id=self._part_time_calendar(20).id,
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "SOCIAL_DISCOUNT"), -1000.0)

    def test_social_discount_full_time_excluded(self):
        """Category set but full-time (40 h/week) and not under 21 -> no discount."""
        emp, con = self._employee(
            "Sleva FT",
            wage=20000.0,
            l10n_cz_tax_declaration=True,
            l10n_cz_social_discount_category="over55",
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "SOCIAL_DISCOUNT"), 0.0)

    def test_social_discount_over_base_cap_excluded(self):
        """Part-time but monthly base above 1.5x avg wage -> no discount."""
        cal = self._part_time_calendar(20)
        emp, con = self._employee(
            "Sleva Cap",
            wage=80000.0,  # > 1.5 * 48967 = 73450.5
            l10n_cz_tax_declaration=True,
            l10n_cz_social_discount_category="over55",
            resource_calendar_id=cal.id,
        )
        emp.resource_calendar_id = cal.id
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "SOCIAL_DISCOUNT"), 0.0)

    def test_standard_employee(self):
        """Wage 50000, declaration signed, no children."""
        emp, con = self._employee(
            "Pavel Novak", wage=50000.0, l10n_cz_tax_declaration=True
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "GROSS"), 50000.0)
        self.assertEqual(self._t(p, "SOCIALEE"), -3550.0)   # 7.1 %
        self.assertEqual(self._t(p, "HEALTHEE"), -2250.0)   # 4.5 %
        self.assertEqual(self._t(p, "TAXBASE"), 50000.0)    # = gross
        self.assertEqual(self._t(p, "INCOMETAX"), -7500.0)  # 15 % of 50000
        self.assertEqual(self._t(p, "TAXCREDIT"), 2570.0)   # sleva na poplatníka
        self.assertEqual(self._t(p, "NET"), 39270.0)

    def test_no_declaration_no_credit(self):
        """Without the signed declaration the tax credit is not applied."""
        emp, con = self._employee(
            "Jana Bezprohlaseni", wage=50000.0, l10n_cz_tax_declaration=False
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "TAXCREDIT"), 0.0)

    def test_dpp_below_threshold_withholding(self):
        """DPP, wage 8000 < 12000 (2026 threshold), no declaration.

        Below the insurance threshold: no social/health insurance, and the income
        is taxed by the 15 % final withholding tax (srážková daň).

        8000 is ABOVE the 4500 DPČ rozhodný příjem on purpose: the DPP amount
        applies to every DPP (§ 7a odst. 1 zák. 187/2006 Sb.), there is no
        "non-notified" DPP that falls back to the DPČ threshold.
        """
        emp, con = self._employee(
            "Karel Dohodar",
            wage=8000.0,
            l10n_cz_agreement_type="dpp",
            l10n_cz_tax_declaration=False,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "GROSS"), 8000.0)
        self.assertEqual(self._t(p, "SOCIALEE"), 0.0)      # no insurance
        self.assertEqual(self._t(p, "HEALTHEE"), 0.0)
        self.assertEqual(self._t(p, "SOCIALER"), 0.0)
        self.assertEqual(self._t(p, "HEALTHER"), 0.0)
        self.assertEqual(self._t(p, "INCOMETAX"), 0.0)     # replaced by WHTAX
        self.assertEqual(self._t(p, "WHTAX"), -1200.0)     # 15 % of 8000
        self.assertEqual(self._t(p, "NET"), 6800.0)        # 8000 - 1200

    def test_dpp_below_threshold_2027_taxed_by_advance(self):
        """DPP 8000, no declaration, January 2027: no srážková daň.

        Act No. 360/2025 Sb. rewords § 6 odst. 4 ZDP from 1 January 2027; the
        income is a separate base for the advance, without credits since no
        declaration is signed. Same 15 %, now on the INCOMETAX line.
        """
        emp, con = self._employee(
            "Karel Dohodar 2027",
            wage=8000.0,
            l10n_cz_agreement_type="dpp",
            l10n_cz_tax_declaration=False,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip(emp, con, date(2027, 1, 1), date(2027, 1, 31))
        self.assertEqual(self._t(p, "WHTAX"), 0.0)
        self.assertEqual(self._t(p, "INCOMETAX"), -1200.0)  # 15 % of 8000
        self.assertEqual(self._t(p, "TAXCREDIT"), 0.0)
        self.assertEqual(self._t(p, "NET"), 6800.0)
        # ... and marked as the separate base the JMHZ reports apart.
        self.assertEqual(self._t(p, "PAR6BASE"), 8000.0)

    def test_separate_base_2027_rounds_to_whole_crowns(self):
        """§ 6 odst. 18: 8 051 x 15 % = 1 207.65, rounded up to 1 208.

        Rounding the base up to 100 Kč would take 1 215.
        """
        emp, con = self._employee(
            "Karel Dohodar 2027 zaokrouhleni",
            wage=8051.0,
            l10n_cz_agreement_type="dpp",
            l10n_cz_tax_declaration=False,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip(emp, con, date(2027, 1, 1), date(2027, 1, 31))
        self.assertEqual(self._t(p, "INCOMETAX"), -1208.0)

    def test_declared_dpp_2027_still_rounds_to_100(self):
        """A signed declaration keeps the ordinary advance base (§ 38h)."""
        emp, con = self._employee(
            "Karel Dohodar 2027 prohlaseni",
            wage=8051.0,
            l10n_cz_agreement_type="dpp",
            l10n_cz_tax_declaration=True,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip(emp, con, date(2027, 1, 1), date(2027, 1, 31))
        self.assertEqual(self._t(p, "INCOMETAX"), -1215.0)

    def test_dpp_below_threshold_december_2026_still_withheld(self):
        """The period decides, not the payment date: a December 2026 DPP is
        still taxed by srážková daň even when paid in January 2027."""
        emp, con = self._employee(
            "Karel Dohodar Prosinec",
            wage=8000.0,
            l10n_cz_agreement_type="dpp",
            l10n_cz_tax_declaration=False,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip(emp, con, date(2026, 12, 1), date(2026, 12, 31))
        self.assertEqual(self._t(p, "INCOMETAX"), 0.0)
        self.assertEqual(self._t(p, "WHTAX"), -1200.0)
        self.assertEqual(self._t(p, "PAR6BASE"), 0.0)

    def test_small_employment_2026_is_withheld(self):
        """A pracovní poměr below the 4 500 rozhodný příjem, no declaration,
        2026: § 6 odst. 4 písm. b) ZDP is not limited to dohody, so the final
        withholding tax applies, not the advance."""
        emp, con = self._employee(
            "Malý Rozsah 2026",
            wage=4000.0,
            l10n_cz_agreement_type="standard",
            l10n_cz_tax_declaration=False,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip(emp, con, date(2026, 11, 1), date(2026, 11, 30))
        self.assertEqual(self._t(p, "INCOMETAX"), 0.0)
        self.assertEqual(self._t(p, "WHTAX"), -600.0)

    def test_2027_statutory_figures(self):
        """The 2027 statutory figures, from their published sources: the
        průměrná mzda of NV č. 177/2026 Sb. (48 900 x 1,0565, rounded up) and
        its multiples, the minimum wage of sdělení č. 171/2026 Sb. and what
        follows from it, the DPP amount of sdělení č. 184/2026 Sb., and the
        sick-pay thresholds of sdělení č. 185/2026 Sb. x 0.175, the meal
        limit of vyhl. č. 301/2026 Sb. (192 x 0.7) and the garnishment
        figures of NV č. 297/2026 Sb. with sdělení č. 284/2026 Sb.
        Hand-copied, not read back from the data file."""
        on = date(2027, 1, 1)
        expected = {
            "l10n_cz_avg_wage": 51663.0,
            "l10n_cz_social_max_base": 2479824.0,
            "l10n_cz_tax_threshold_month": 154989.0,
            "l10n_cz_tax_threshold_year": 1859868.0,
            "l10n_cz_health_min_base": 24900.0,
            "l10n_cz_min_wage": 24900.0,
            "l10n_cz_min_wage_hourly": 148.30,
            "l10n_cz_bonus_min_income_month": 12450.0,
            "l10n_cz_bonus_min_income_year": 149400.0,
            "l10n_cz_dpp_threshold": 12500.0,
            "l10n_cz_dpc_threshold": 5000.0,
            "l10n_cz_sick_rh1": 301.53,
            "l10n_cz_sick_rh2": 452.20,
            "l10n_cz_sick_rh3": 904.23,
            "l10n_cz_meal_exempt": 134.40,
            "l10n_cz_garnish_subsistence": 5500.0,
            "l10n_cz_garnish_normative_rent": 8620.32,
            "l10n_cz_garnish_energy": 2300.0,
            "l10n_cz_garnish_base_pct": 90.0,
            "l10n_cz_garnish_unlimited_limit": 32840.64,
        }
        for code, value in expected.items():
            self.assertAlmostEqual(
                float(self.env['hr.rule.parameter']._get_parameter_value(code, on)), value, 2, code)

    # -- 2023 and 2024: the figures of those years and what changed ----------

    def test_2023_2024_statutory_figures(self):
        """The 2023 and 2024 figures, from their published sources:
        průměrná mzda of NV č. 290/2022 Sb. and NV č. 286/2023 Sb. and its
        multiples (48x the maximum base; the 23 % band at 48x / 4x in 2023,
        36x / 3x from 2024 by zák. č. 349/2023 Sb.), the minimum wage of NV
        č. 465/2022 Sb. and NV č. 396/2023 Sb. and what follows from it, the
        employee social rate (no nemocenské pojistné in 2023), the stravné of
        vyhl. č. 467/2022 Sb. and č. 398/2023 Sb. x 0.7, the sick-pay
        thresholds of sdělení č. 319/2022 Sb. and č. 313/2023 Sb. x 0.175
        rounded up, the garnishment figures of NV č. 595/2006 Sb. as worded
        then. Hand-copied, not read back from the data file."""
        expected = {
            2023: {
                "l10n_cz_avg_wage": 40324.0,
                "l10n_cz_social_max_base": 1935552.0,
                "l10n_cz_social_rate_ee": 6.5,
                "l10n_cz_tax_threshold_month": 161296.0,
                "l10n_cz_tax_threshold_year": 1935552.0,
                "l10n_cz_health_min_base": 17300.0,
                "l10n_cz_min_wage": 17300.0,
                "l10n_cz_min_wage_hourly": 103.80,
                "l10n_cz_bonus_min_income_month": 8650.0,
                "l10n_cz_bonus_min_income_year": 103800.0,
                "l10n_cz_dpp_threshold": 10000.01,
                "l10n_cz_dpc_threshold": 4000.0,
                "l10n_cz_meal_exempt": 107.10,
                "l10n_cz_sick_rh1": 235.38,
                "l10n_cz_sick_rh2": 352.98,
                "l10n_cz_sick_rh3": 705.78,
                "l10n_cz_garnish_normative_rent": 15597.0,
                "l10n_cz_garnish_unlimited_limit": 30685.50,
                "l10n_cz_gift_max_pct": 30.0,
            },
            2024: {
                "l10n_cz_avg_wage": 43967.0,
                "l10n_cz_social_max_base": 2110416.0,
                "l10n_cz_social_rate_ee": 7.1,
                "l10n_cz_tax_threshold_month": 131901.0,
                "l10n_cz_tax_threshold_year": 1582812.0,
                "l10n_cz_health_min_base": 18900.0,
                "l10n_cz_min_wage": 18900.0,
                "l10n_cz_min_wage_hourly": 112.50,
                "l10n_cz_bonus_min_income_month": 9450.0,
                "l10n_cz_bonus_min_income_year": 113400.0,
                "l10n_cz_dpp_threshold": 10000.01,
                "l10n_cz_dpc_threshold": 4000.0,
                "l10n_cz_meal_exempt": 116.20,
                "l10n_cz_sick_rh1": 256.55,
                "l10n_cz_sick_rh2": 384.83,
                "l10n_cz_sick_rh3": 769.48,
                "l10n_cz_garnish_normative_rent": 14197.0,
                "l10n_cz_garnish_unlimited_limit": 28585.50,
            },
        }
        Param = self.env["hr.rule.parameter"]
        for year, figures in expected.items():
            for code, value in figures.items():
                self.assertAlmostEqual(
                    float(Param._get_parameter_value(code, date(year, 6, 1))),
                    value, 2, "%s %s" % (code, year))

    def test_every_parameter_is_valued_for_2023(self):
        """No salary rule parameter of this module raises for a 2023 payslip.
        The pensioner discount is the exception: its rule applies from 2025
        only and never reads the rate before."""
        params = self.env["hr.rule.parameter"].search([
            ("code", "=like", "l10n_cz_%"),
            ("code", "!=", "l10n_cz_social_pensioner_rate"),
        ])
        self.assertGreater(len(params), 50)
        for param in params:
            for day in (date(2023, 1, 1), date(2024, 1, 1)):
                self.env["hr.rule.parameter"]._get_parameter_value(param.code, day)

    def test_standard_employee_2023(self):
        """2023: the employee paid 6.5 % social insurance (no nemocenské
        pojistné until zák. č. 349/2023 Sb.): 50 000 -> 3 250."""
        emp, con = self._employee(
            "Pavel Novak 2023", wage=50000.0, date_start=date(2023, 1, 1),
            l10n_cz_tax_declaration=True)
        p = self._payslip(emp, con, date(2023, 6, 1), date(2023, 6, 30))
        self.assertEqual(self._t(p, "SOCIALEE"), -3250.0)
        self.assertEqual(self._t(p, "SOCIALER"), 12400.0)
        self.assertEqual(self._t(p, "HEALTHEE"), -2250.0)
        self.assertEqual(self._t(p, "INCOMETAX"), -7500.0)
        self.assertEqual(self._t(p, "TAXCREDIT"), 2570.0)
        self.assertEqual(self._t(p, "NET"), 39570.0)

    def test_standard_employee_2024(self):
        """2024: 7.1 % (6.5 + the reintroduced 0.6 % sickness)."""
        emp, con = self._employee(
            "Pavel Novak 2024", wage=50000.0, date_start=date(2024, 1, 1),
            l10n_cz_tax_declaration=True)
        p = self._payslip(emp, con, date(2024, 6, 1), date(2024, 6, 30))
        self.assertEqual(self._t(p, "SOCIALEE"), -3550.0)
        self.assertEqual(self._t(p, "NET"), 39270.0)

    def test_tax_band_2023_and_2024(self):
        """140 000 a month: all at 15 % in 2023 (band from 161 296), 23 %
        above 131 901 in 2024: 0.15 x 131 901 + 0.23 x 8 099 = 21 647.92,
        rounded up to 21 648."""
        for year, tax in ((2023, 21000.0), (2024, 21648.0)):
            emp, con = self._employee(
                "Vysoky %s" % year, wage=140000.0, date_start=date(year, 1, 1),
                l10n_cz_tax_declaration=True)
            p = self._payslip(emp, con, date(year, 6, 1), date(year, 6, 30))
            self.assertEqual(self._t(p, "INCOMETAX"), -tax, year)

    def test_dpp_2023_insured_only_above_10000(self):
        """2023 and 2024: a DPP is insured when the income "přesáhl
        10 000 Kč" and withheld up to 10 000 (§ 6 odst. 4 písm. a) ZDP)."""
        for year in (2023, 2024):
            emp, con = self._employee(
                "Dohodar %s" % year, wage=10000.0, date_start=date(year, 1, 1),
                l10n_cz_agreement_type="dpp",
                resource_calendar_id=self._part_time_calendar(5).id)
            at = self._payslip(emp, con, date(year, 3, 1), date(year, 3, 31))
            self.assertEqual(self._t(at, "SOCIALEE"), 0.0, year)
            self.assertEqual(self._t(at, "WHTAX"), -1500.0, year)
            emp, con = self._employee(
                "Dohodar nad %s" % year, wage=10001.0, date_start=date(year, 1, 1),
                l10n_cz_agreement_type="dpp",
                resource_calendar_id=self._part_time_calendar(5).id)
            above = self._payslip(emp, con, date(year, 3, 1), date(year, 3, 31))
            self.assertTrue(self._t(above, "SOCIALEE"), year)
            self.assertEqual(self._t(above, "WHTAX"), 0.0, year)

    def test_social_discount_from_february_2023(self):
        """The sleva na pojistném exists from 1 February 2023 (zák. č.
        216/2022 Sb.): none for January 2023, 5 % from February."""
        cal = self._part_time_calendar(20)
        for month, last, discount in ((1, 31, 0.0), (2, 28, -1000.0)):
            emp, con = self._employee(
                "Sleva 2023 %s" % month, wage=20000.0, date_start=date(2023, 1, 1),
                l10n_cz_tax_declaration=True,
                l10n_cz_social_discount_category="over55",
                resource_calendar_id=cal.id)
            emp.resource_calendar_id = cal.id
            p = self._payslip(emp, con, date(2023, month, 1), date(2023, month, last))
            self.assertEqual(self._t(p, "SOCIAL_DISCOUNT"), discount, month)

    def test_garnishment_2024_two_thirds(self):
        """2024: the debtor keeps 2/3 of (4 860 + 14 197) = 12 704.67, a
        quarter of it per dependant; two dependants make 19 057 exactly. Net
        31 930 (40 000 - 2 840 - 1 800 - 3 430); zbytek 12 873; priority
        pool 2/3 = 8 582."""
        emp, con = self._employee(
            "Exekuce 2024", wage=40000.0, date_start=date(2024, 1, 1),
            l10n_cz_tax_declaration=True, l10n_cz_garnishment_dependents=2)
        p = self._payslip_with_inputs(
            emp, con,
            [{"code": "GARNISHMENT_PREF", "name": "Exekuce", "amount": 20000.0}],
            date(2024, 6, 1), date(2024, 6, 30))
        self.assertEqual(self._t(p, "GARNISHMENT"), -8582.0)

    def test_garnishment_2025_five_dependants_exact_crown(self):
        """2025: 2/3 of (4 860 + 14 680) is 13 026.67 and five dependants
        add a quarter of it each, 29 310 exactly, which binary floating
        point overshoots by a hair. Net 39 270 (50 000 - 3 550 - 2 250 -
        4 930) leaves 9 960; a non-priority claim takes a third, 3 320,
        not the 3 319 a crown rounded up from the hair would leave."""
        emp, con = self._employee(
            "Exekuce 2025", wage=50000.0, date_start=date(2025, 1, 1),
            l10n_cz_tax_declaration=True, l10n_cz_garnishment_dependents=5)
        p = self._payslip_with_inputs(
            emp, con,
            [{"code": "GARNISHMENT_NONPREF", "name": "Exekuce", "amount": 20000.0}],
            date(2025, 6, 1), date(2025, 6, 30))
        self.assertEqual(self._t(p, "NET") - self._t(p, "GARNISHMENT"), 39270.0)
        self.assertEqual(self._t(p, "GARNISHMENT"), -3320.0)

    def test_dpc_below_threshold_2027_taxed_by_advance(self):
        """DPČ 4000 (< rozhodný příjem), no declaration, January 2027: the
        advance, not srážková daň."""
        emp, con = self._employee(
            "Dana Dohodarka 2027",
            wage=4000.0,
            l10n_cz_agreement_type="dpc",
            l10n_cz_tax_declaration=False,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip(emp, con, date(2027, 1, 1), date(2027, 1, 31))
        self.assertEqual(self._t(p, "WHTAX"), 0.0)
        self.assertEqual(self._t(p, "INCOMETAX"), -600.0)  # 15 % of 4000
        self.assertEqual(self._t(p, "PAR6BASE"), 4000.0)

    def test_separate_base_2027_is_only_without_declaration_below_limit(self):
        """§ 6 odst. 4 písm. b) covers any employment below the rozhodný
        příjem, a pracovní poměr included; a declaration, or income at the
        limit, takes it out."""
        cases = (("standard", 4000.0, False, 4000.0),
                 ("standard", 4000.0, True, 0.0),
                 ("dpc", 5000.0, False, 0.0),
                 ("dpp", 12499.0, False, 12499.0))
        for agreement, wage, declared, expected in cases:
            emp, con = self._employee(
                "Par6 %s %s %s" % (agreement, wage, declared),
                wage=wage,
                l10n_cz_agreement_type=agreement,
                l10n_cz_tax_declaration=declared,
                resource_calendar_id=self._part_time_calendar(5).id,
            )
            p = self._payslip(emp, con, date(2027, 1, 1), date(2027, 1, 31))
            self.assertEqual(self._t(p, "PAR6BASE"), expected,
                             (agreement, wage, declared))

    def test_working_pensioner_discount(self):
        """Premium 7.1 % of 40 011 = 2 840.781 -> 2 841 (§ 7 odst. 3 zák.
        589/1992 Sb.); discount 6.5 % = 2 600.715 -> 2 601; withheld 240."""
        emp, con = self._employee(
            "Dana Duchodkyne", wage=40011.0, l10n_cz_pensioner_discount=True)
        p = self._payslip(emp, con, date(2026, 3, 1), date(2026, 3, 31))
        self.assertEqual(self._t(p, "SOCIAL_PENSIONER"), 2601.0)
        self.assertAlmostEqual(self._t(p, "SOCIALEETOT"), -240.0, 2)
        emp2, con2 = self._employee("Bez Slevy", wage=40011.0)
        q = self._payslip(emp2, con2, date(2026, 3, 1), date(2026, 3, 31))
        self.assertAlmostEqual(self._t(p, "NET") - self._t(q, "NET"), 2601.0, 2)

    def test_no_pensioner_discount_without_a_premium(self):
        emp, con = self._employee(
            "Dana Dohoda", wage=8000.0, l10n_cz_agreement_type="dpp",
            l10n_cz_pensioner_discount=True,
            resource_calendar_id=self._part_time_calendar(5).id)
        p = self._payslip(emp, con, date(2026, 3, 1), date(2026, 3, 31))
        self.assertEqual(self._t(p, "SOCIAL_PENSIONER"), 0.0)

    def _amt(self, slip, code):
        return sum(slip.line_ids.filtered(lambda l: l.code == code).mapped("total"))

    def _dpp(self, name, number):
        emp, con = self._employee(
            name, wage=8000.0, l10n_cz_agreement_type="dpp",
            resource_calendar_id=self._part_time_calendar(5).id)
        emp.identification_id = number
        return emp, con

    def test_agreements_of_one_person_add_up(self):
        """Two DPPs of 8 000 with one birth number: 16 000 is over the limit."""
        first = self._dpp("Prvni", "8001011234")
        second = self._dpp("Druhy", "800101/1234")
        slip1 = self._payslip(*first)
        slip2 = self._payslip(*second)
        self.assertTrue(self._amt(slip2, "SOCIALEE"))
        slip1.compute_sheet()
        self.assertTrue(self._amt(slip1, "SOCIALEE"))

    def test_a_different_person_is_not_added(self):
        first = self._dpp("Prvni", "8001011234")
        second = self._dpp("Jiny", "9001011234")
        self._payslip(*first)
        slip2 = self._payslip(*second)
        self.assertFalse(self._amt(slip2, "SOCIALEE"))

    def test_a_confirmed_payslip_made_wrong_blocks_the_next(self):
        first = self._dpp("Prvni", "8001011234")
        second = self._dpp("Druhy", "8001011234")
        slip1 = self._payslip(*first)
        slip1.action_payslip_done()
        slip2 = self._payslip(*second)
        with self.assertRaisesRegex(UserError, "recomputed or corrected"):
            slip2.action_payslip_done()

    def test_a_credit_note_does_not_block_the_month(self):
        first = self._dpp("Prvni", "8001011234")
        second = self._dpp("Druhy", "8001011234")
        slip1 = self._payslip(*first)
        slip1.action_payslip_done()
        slip2 = self._payslip(*second)
        slip2.credit_note = True
        slip2.action_payslip_done()

    def test_a_2028_meal_allowance_needs_a_2028_limit(self):
        emp, con = self._employee(
            "Stravenka", wage=40000.0, l10n_cz_meal_allowance=100.0)
        with self.assertRaisesRegex(UserError, "l10n_cz_meal_exempt"):
            self._payslip(emp, con, date(2028, 1, 1), date(2028, 1, 31))

    def test_a_2028_garnishment_needs_2028_amounts(self):
        """A garnishment fallback for a wage paid in 2028 refuses to compute
        on the 2027 amounts, the percentage included."""
        emp, con = self._employee(
            "Exekuce 2028", wage=50000.0, l10n_cz_tax_declaration=True)
        with self.assertRaisesRegex(UserError, "l10n_cz_garnish_"):
            self._payslip_with_inputs(
                emp, con,
                [{"code": "GARNISHMENT_NONPREF", "name": "Exekuce", "amount": 20000.0}],
                date(2027, 12, 1), date(2027, 12, 31))

    def test_garnishment_2027(self):
        """2027 (NV č. 297/2026 Sb.): the debtor keeps 90 % of 16 420,32 =
        14 778,29, rounded up 14 779. Net 39 270 leaves 24 491, down to
        24 489; a third is 8 163, a priority claim takes two."""
        emp, con = self._employee(
            "Exekuce 2027", wage=50000.0, date_start=date(2027, 1, 1),
            l10n_cz_tax_declaration=True)
        for code, expected in (("GARNISHMENT_NONPREF", -8163.0),
                               ("GARNISHMENT_PREF", -16326.0)):
            p = self._payslip_with_inputs(
                emp, con, [{"code": code, "name": "Exekuce", "amount": 90000.0}],
                date(2027, 3, 1), date(2027, 3, 31))
            self.assertEqual(self._t(p, "NET") - self._t(p, "GARNISHMENT"), 39270.0)
            self.assertEqual(self._t(p, "GARNISHMENT"), expected, code)

    def test_garnishment_2027_above_the_limit(self):
        """Net 75 970 (100 000 - 7 100 - 4 500 - 12 430) leaves 61 191,
        divisible by three. The limit 32 840,64 is used unrounded: 28 350,36
        is seized in full, a third is 10 946,88. Non-priority 39 297,24,
        priority 50 244,12, each floored to the crown."""
        emp, con = self._employee(
            "Exekuce 2027 nad", wage=100000.0, date_start=date(2027, 1, 1),
            l10n_cz_tax_declaration=True)
        for code, expected in (("GARNISHMENT_NONPREF", -39297.0),
                               ("GARNISHMENT_PREF", -50244.0)):
            p = self._payslip_with_inputs(
                emp, con, [{"code": code, "name": "Exekuce", "amount": 90000.0}],
                date(2027, 3, 1), date(2027, 3, 31))
            self.assertEqual(self._t(p, "NET") - self._t(p, "GARNISHMENT"), 75970.0)
            self.assertEqual(self._t(p, "GARNISHMENT"), expected, code)

    def test_garnishment_december_wage_takes_the_payment_year(self):
        """§ 4 NV č. 595/2006 Sb.: the amounts of 1 January of the year the
        wage is paid in. This engine records no payday, so a December 2026
        wage counts as paid in January 2027: 14 779 protected, third 8 163,
        not the 8 389 of the 2026 amounts. November stays on 2026."""
        emp, con = self._employee(
            "Exekuce prosinec", wage=50000.0, l10n_cz_tax_declaration=True)
        line = [{"code": "GARNISHMENT_NONPREF", "name": "Exekuce", "amount": 90000.0}]
        dec = self._payslip_with_inputs(
            emp, con, line, date(2026, 12, 1), date(2026, 12, 31))
        self.assertEqual(self._t(dec, "GARNISHMENT"), -8163.0)
        nov = self._payslip_with_inputs(
            emp, con, line, date(2026, 11, 1), date(2026, 11, 30))
        self.assertEqual(self._t(nov, "GARNISHMENT"), -8389.0)

    def test_dpp_at_threshold_insured(self):
        """DPP, wage exactly 12000 (2026), no declaration.

        § 7a odst. 1: insured once the income reaches "aspoň" the amount, so
        12000 itself is insured and taxed by the advance, not by WHTAX.
        """
        emp, con = self._employee(
            "Karel Dohodar Plny",
            wage=12000.0,
            l10n_cz_agreement_type="dpp",
            l10n_cz_tax_declaration=False,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "SOCIALEE"), -852.0)    # 7.1 % of 12000
        self.assertEqual(self._t(p, "HEALTHEE"), -540.0)    # 4.5 %, no top-up
        self.assertEqual(self._t(p, "INCOMETAX"), -1800.0)  # 15 % of 12000
        self.assertEqual(self._t(p, "WHTAX"), 0.0)

    def test_sick_reduction_thresholds_rounded_up(self):
        """§ 192 odst. 2 ZP: each sickness-insurance redukční hranice x 0.175,
        "a poté zaokrouhlí na haléře směrem nahoru". Daily thresholds from the
        sdělení MPSV (2025: 1552/2328/4656; 2026, č. 397/2025 Sb.:
        1633/2449/4897). 2026 used to be stored unrounded (285.775 ...)."""
        daily = {
            2025: (1552, 2328, 4656),
            2026: (1633, 2449, 4897),
        }
        for year, thresholds in daily.items():
            for idx, day_value in enumerate(thresholds, start=1):
                expected = math.ceil(round(day_value * 0.175 * 100, 6)) / 100
                actual = self.env['hr.rule.parameter']._get_parameter_value(
                    'l10n_cz_sick_rh%d' % idx, date(year, 6, 1))
                self.assertAlmostEqual(
                    actual, expected, places=6,
                    msg="l10n_cz_sick_rh%d for %d" % (idx, year))
        self.assertAlmostEqual(self.env['hr.rule.parameter']._get_parameter_value(
            'l10n_cz_sick_rh1', date(2026, 6, 1)), 285.78, places=6)

    def test_dpc_above_threshold_insured(self):
        """DPČ, wage 10000 >= 4500 threshold, no declaration, not state-insured.

        Above the small-scale threshold: full social + health insurance applies
        (no min-base top-up on a dohoda), taxed by the ordinary advance.
        """
        emp, con = self._employee(
            "Lucie Brigadnice",
            wage=10000.0,
            l10n_cz_agreement_type="dpc",
            l10n_cz_tax_declaration=False,
            resource_calendar_id=self._part_time_calendar(10).id,
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "GROSS"), 10000.0)
        self.assertEqual(self._t(p, "SOCIALEE"), -710.0)   # 7.1 %
        self.assertEqual(self._t(p, "HEALTHEE"), -450.0)   # 4.5 %, no top-up
        self.assertEqual(self._t(p, "INCOMETAX"), -1500.0)  # 15 % of 10000
        self.assertEqual(self._t(p, "WHTAX"), 0.0)
        self.assertEqual(self._t(p, "SOCIALER"), 2480.0)   # 24.8 %
        self.assertEqual(self._t(p, "HEALTHER"), 900.0)    # 9 %
        self.assertEqual(self._t(p, "NET"), 7340.0)

    def test_child_bonus_payout(self):
        """Wage 30000, declaration, children 1/1/2 -> benefit exceeds tax -> bonus."""
        emp, con = self._employee(
            "Petr Rodic",
            wage=30000.0,
            l10n_cz_tax_declaration=True,
            l10n_cz_children_t1=1,
            l10n_cz_children_t2=1,
            l10n_cz_children_t3=2,
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "INCOMETAX"), -4500.0)   # 15 % of 30000
        self.assertEqual(self._t(p, "TAXCREDIT"), 2570.0)
        self.assertEqual(self._t(p, "CHILDBEN"), 1930.0)     # capped by tax after credit
        self.assertEqual(self._t(p, "CHILDBONUS"), 5837.0)   # 7767 benefit - 1930

    def test_child_bonus_below_50_kc_is_not_paid(self):
        """§ 35d odst. 4: the monthly bonus is paid only from 50 Kč. 25 400 ->
        advance 3810 - 2570 credit = 1240 left; the 1267 benefit leaves a
        27 Kč bonus, which is not paid (it comes back in the annual
        reconciliation)."""
        emp, con = self._employee(
            "Maly Bonus", wage=25400.0, l10n_cz_tax_declaration=True,
            l10n_cz_children_t1=1,
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "CHILDBEN"), 1240.0)
        self.assertEqual(self._t(p, "CHILDBONUS"), 0.0)

    def test_ztpp_child_is_doubled_at_its_own_order(self):
        """§ 35c odst. 7: a ZTP/P second child adds the second child's amount
        again (1860), not the first child's (1267)."""
        emp, con = self._employee(
            "ZTP Rodic", wage=30000.0, l10n_cz_tax_declaration=True)
        Child = self.env["l10n.cz.employee.child"]
        Child.create({"employee_id": emp.id, "first_name": "Prvni",
                      "surname": "Dite", "birthday": date(2015, 1, 1)})
        Child.create({"employee_id": emp.id, "first_name": "Druhe",
                      "surname": "Dite", "birthday": date(2018, 1, 1),
                      "order": "2", "ztpp": True})
        p = self._payslip(emp, con)
        benefit = self._t(p, "CHILDBEN") + self._t(p, "CHILDBONUS")
        self.assertEqual(benefit, 1267.0 + 2 * 1860.0)

    # -- P3: worked-days proration of BASIC -------------------------------

    def test_basic_proration_half_month(self):
        """Mid-month hire (16 March): BASIC prorated by worked/scheduled time."""
        emp, con = self._employee(
            "Half Mesic", wage=50000.0, date_start=date(2026, 3, 16)
        )
        payslip = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "Payslip %s" % emp.name,
                    "employee_id": emp.id,
                    "contract_id": con.id,
                    "struct_id": self.structure.id,
                    "company_id": self.company.id,
                    "date_from": date(2026, 3, 1),
                    "date_to": date(2026, 3, 31),
                }
            )
        )
        # Populate the worked-day lines the way the UI onchange would.
        wd = payslip.get_worked_day_lines(con, date(2026, 3, 1), date(2026, 3, 31))
        payslip.write({"worked_days_line_ids": [(0, 0, line) for line in wd]})
        payslip.compute_sheet()

        scheduled = emp._get_work_days_data_batch(
            datetime(2026, 3, 1),
            datetime(2026, 3, 31, 23, 59, 59),
            calendar=self.calendar,
            compute_leaves=False,
        )[emp.id]["hours"]
        worked = emp._get_work_days_data_batch(
            datetime(2026, 3, 16),
            datetime(2026, 3, 31, 23, 59, 59),
            calendar=self.calendar,
            compute_leaves=False,
        )[emp.id]["hours"]
        self.assertTrue(0 < worked < scheduled)  # genuinely partial month
        expected = round(50000.0 * worked / scheduled, 2)
        self.assertEqual(self._t(payslip, "BASIC"), expected)
        self.assertTrue(0.0 < self._t(payslip, "BASIC") < 50000.0)

    # -- P3: wage garnishment (exekuční srážky) ---------------------------

    def test_garnishment_priority(self):
        """Priority claim capped by 2/3 of the remainder above the 2026
        nezabavitelná částka. Net 39270; neza ceil(14101.5)=14102; zbytek
        25168; thirds_base 25167; third 8389; priority pool 2*8389 = 16778."""
        emp, con = self._employee(
            "Exekuce Prio", wage=50000.0, l10n_cz_tax_declaration=True
        )
        p = self._payslip_with_inputs(
            emp,
            con,
            [{"code": "GARNISHMENT_PREF", "name": "Exekuce", "amount": 20000.0}],
        )
        self.assertEqual(self._t(p, "GARNISHMENT"), -16778.0)
        self.assertEqual(self._t(p, "NET"), 22492.0)  # 39270 - 16778

    def test_garnishment_nonpriority(self):
        """Non-priority claim capped by 1/3 of the remainder (8389)."""
        emp, con = self._employee(
            "Exekuce Neprio", wage=50000.0, l10n_cz_tax_declaration=True
        )
        p = self._payslip_with_inputs(
            emp,
            con,
            [{"code": "GARNISHMENT_NONPREF", "name": "Exekuce", "amount": 20000.0}],
        )
        self.assertEqual(self._t(p, "GARNISHMENT"), -8389.0)
        self.assertEqual(self._t(p, "NET"), 30881.0)  # 39270 - 8389

    def test_bonus_input_is_offered_and_names_the_line(self):
        """The payslip form offers an empty BONUS input. Left empty it makes
        no line; filled, the line takes the description typed on it, or the
        translated name of the rule."""
        self.env["res.lang"]._activate_lang("cs_CZ")
        self.env["ir.module.module"].search([
            ("name", "=", "l10n_cz_hr_payroll_oca")
        ])._update_translations(["cs_CZ"])
        emp, con = self._employee(
            "Odmena", wage=50000.0, l10n_cz_tax_declaration=True
        )
        offered = [
            i for i in self.env["hr.payslip"].new({
                "employee_id": emp.id, "struct_id": self.structure.id,
                "contract_id": con.id,
            }).get_inputs(con, date(2026, 3, 1), date(2026, 3, 31))
            if i["code"] == "BONUS"
        ]
        self.assertEqual([i["name"] for i in offered], ["Bonus"])

        empty = {"code": "BONUS", "name": "Bonus", "amount": 0.0}
        p = self._payslip_with_inputs(emp, con, [empty])
        self.assertFalse(p.line_ids.filtered(lambda l: l.code == "BONUS"))
        self.assertEqual(self._t(p, "NET"), 39270.0)

        p = self._payslip_with_inputs(emp, con, [
            empty, {"code": "BONUS", "name": "Christmas", "amount": 1000.0}])
        self.assertEqual(
            p.line_ids.filtered(lambda l: l.code == "BONUS").name, "Christmas")

        p = self._payslip_with_inputs(
            emp, con, [dict(empty, amount=1000.0)])
        p.with_context(lang="cs_CZ").compute_sheet()
        self.assertEqual(
            p.line_ids.filtered(lambda l: l.code == "BONUS").name, "Odměna")

    def test_garnishment_none_without_input(self):
        """No garnishment input -> no GARNISHMENT line, NET unchanged."""
        emp, con = self._employee(
            "Bez Exekuce", wage=50000.0, l10n_cz_tax_declaration=True
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "GARNISHMENT"), 0.0)
        self.assertEqual(self._t(p, "NET"), 39270.0)

    # -- P3: sickness compensation (náhrada mzdy) -------------------------

    def test_sick_nahrada(self):
        """Náhrada mzdy: PHV 200 (< RH1) reduced to 180; 60% x 180 x 40h = 4320,
        outside GROSS (no insurance) and outside TAXBASE (exempt, § 6 odst. 9
        písm. p) ZDP)."""
        emp, con = self._employee(
            "Nemocny",
            wage=50000.0,
            l10n_cz_tax_declaration=True,
            l10n_cz_avg_hourly_earnings=200.0,
        )
        p = self._payslip_with_inputs(
            emp,
            con,
            [{"code": "SICK_HOURS", "name": "Nemoc 1.-5. den", "amount": 40.0}],
        )
        self.assertEqual(self._t(p, "SICKNAHRADA"), 4320.0)
        self.assertEqual(self._t(p, "GROSS"), 50000.0)  # sick pay not in gross
        self.assertEqual(self._t(p, "SOCIALEE"), -3550.0)  # insurance on gross
        self.assertEqual(self._t(p, "HEALTHEE"), -2250.0)
        # ... and no tax: the base is the gross alone, 50000 x 15 % = 7500.
        self.assertEqual(self._t(p, "TAXBASE"), 50000.0)
        self.assertEqual(self._t(p, "INCOMETAX"), -7500.0)
        # 50000 + 4320 - 3550 - 2250 - (7500 - 2570)
        self.assertEqual(self._t(p, "NET"), 43590.0)

    def test_sick_pay_is_outside_the_child_bonus_income_test(self):
        """§ 35d odst. 4 ZDP: the half-minimum-wage test of the monthly bonus
        leaves exempt income out. Wage 9 000 (under 11 200) and 5 400 of sick
        pay (PHV 250 -> 225; 60 % x 225 x 40 h): no bonus, although the two
        together are over the limit."""
        emp, con = self._employee(
            "Nemocny Rodic",
            wage=9000.0,
            l10n_cz_tax_declaration=True,
            l10n_cz_children_t1=1,
            l10n_cz_avg_hourly_earnings=250.0,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip_with_inputs(
            emp, con, [{"code": "SICK_HOURS", "name": "Nemoc", "amount": 40.0}])
        self.assertEqual(self._t(p, "SICKNAHRADA"), 5400.0)
        self.assertEqual(self._t(p, "TAXBASE"), 9000.0)
        self.assertEqual(self._t(p, "INCOMETAX"), -1350.0)
        self.assertEqual(self._t(p, "CHILDBONUS"), 0.0)

    def test_sick_pay_counts_for_the_withholding_limit(self):
        """§ 6 odst. 4 ZDP speaks of "příjmy podle odstavce 1" and names no
        exception for exempt income: 4 000 of wage with 5 400 of sick pay is
        not an income under the rozhodný příjem (4 500), so it is taxed by
        the advance, on the 4 000 alone."""
        emp, con = self._employee(
            "Nemocny Bez Prohlaseni",
            wage=4000.0,
            l10n_cz_tax_declaration=False,
            l10n_cz_avg_hourly_earnings=250.0,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip_with_inputs(
            emp, con, [{"code": "SICK_HOURS", "name": "Nemoc", "amount": 40.0}])
        self.assertEqual(self._t(p, "TAXBASE"), 4000.0)
        self.assertEqual(self._t(p, "WHTAX"), 0.0)
        self.assertEqual(self._t(p, "INCOMETAX"), -600.0)

    def _gross_correction(self, amount):
        """A correction rule that takes *amount* off the gross of the month.
        It runs after the minimum wage top-up of the surcharges family (95),
        which would otherwise lift the corrected wage back to the minimum."""
        rule = self.env["hr.salary.rule"].create({
            "name": "Correction of an earlier month",
            "code": "CORRECTION",
            "sequence": 97,
            "company_id": False,
            "category_id": self.env.ref("l10n_cz_hr_payroll_oca.ALW").id,
            "condition_select": "none",
            "amount_select": "fix",
            "amount_fix": -amount,
        })
        self.structure.rule_ids = [(4, rule.id)]

    def test_negative_tax_base_charges_no_advance(self):
        """A correction month: wage 40 000 less 50 000 is a tax base of
        -10 000. The advance is 0, not a positive line of 1 500 (15 % of
        -10 000 with the sign turned), and no credit is set against it."""
        self._gross_correction(50000.0)
        emp, con = self._employee(
            "Zaporny Zaklad", wage=40000.0, l10n_cz_tax_declaration=True)
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "TAXBASE"), -10000.0)
        self.assertEqual(self._t(p, "INCOMETAX"), 0.0)
        self.assertEqual(self._t(p, "TAXCREDIT"), 0.0)

    def test_negative_tax_base_beside_sick_pay_charges_no_advance(self):
        """No declaration, wage 4 000 less 4 500 and 5 400 of sick pay: the
        limit of § 6 odst. 4 counts -500 + 5 400 = 4 900, not under 4 500, so
        the advance rule applies, on a base of -500. It charges 0, not +75."""
        self._gross_correction(4500.0)
        emp, con = self._employee(
            "Zaporny Zaklad S Nemoci",
            wage=4000.0,
            l10n_cz_tax_declaration=False,
            l10n_cz_avg_hourly_earnings=250.0,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip_with_inputs(
            emp, con, [{"code": "SICK_HOURS", "name": "Nemoc", "amount": 40.0}])
        self.assertEqual(self._t(p, "TAXBASE"), -500.0)
        self.assertEqual(self._t(p, "SICKNAHRADA"), 5400.0)
        self.assertFalse(p.line_ids.filtered(lambda line: line.code == "WHTAX"))
        self.assertEqual(self._t(p, "INCOMETAX"), 0.0)

    def test_negative_tax_base_withholds_nothing(self):
        """The same correction without sick pay stays under the limit: the
        withholding tax applies and is 0 on a base of -500."""
        self._gross_correction(4500.0)
        emp, con = self._employee(
            "Zaporny Zaklad Srazka",
            wage=4000.0,
            l10n_cz_tax_declaration=False,
            resource_calendar_id=self._part_time_calendar(5).id,
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "TAXBASE"), -500.0)
        self.assertTrue(p.line_ids.filtered(lambda line: line.code == "WHTAX"))
        self.assertEqual(self._t(p, "WHTAX"), 0.0)
        self.assertFalse(
            p.line_ids.filtered(lambda line: line.code == "INCOMETAX"))

    # -- P3: absence -> payroll (leave-driven) ----------------------------

    def _make_leave(self, employee, xmlid, d_from, d_to):
        """Create a CZ leave; returns the leave record.

        The CZ leave types use ``leave_validation_type='no_validation'``, so in
        19.0 the leave is auto-approved (state ``validate``) on create by
        ``hr.leave.create`` -> ``action_approve`` and no explicit validation
        call is needed.
        """
        lt = self.env.ref("l10n_cz_hr_payroll_oca.%s" % xmlid)
        leave = (
            self.env["hr.leave"]
            .with_company(self.company)
            .create(
                {
                    "name": lt.name,
                    "holiday_status_id": lt.id,
                    "employee_id": employee.id,
                    "request_date_from": d_from,
                    "request_date_to": d_to,
                }
            )
        )
        return leave

    def test_leave_starter_upgrade_preserves_approved_absence_and_configuration(self):
        """Reloading the starter leave types (a module update) must not touch
        approved absences or a company's own settings (cssk-public#40)."""
        checked = ["request_date_from", "request_date_to", "state", "number_of_days"]
        for data_file, xmlid in (("data/hr_leave_type_data.xml", "leave_type_cz_holiday"),
                                ("data/hr_leave_options_data.xml", "leave_type_cz_ocr_shortterm")):
            with self.subTest(leave_type=xmlid):
                employee, _contract = self._employee("Upgrade %s" % xmlid, wage=50000.0)
                leave_type = self.env.ref("l10n_cz_hr_payroll_oca.%s" % xmlid)
                if leave_type.requires_allocation:
                    self.env["hr.leave.allocation"].create({
                        "name": "Upgrade test", "holiday_status_id": leave_type.id,
                        "employee_id": employee.id, "number_of_days": 10,
                        "date_from": date(2026, 1, 1),
                    }).action_approve()
                leave = self._make_leave(employee, xmlid, date(2026, 6, 8), date(2026, 6, 10))
                self.assertEqual(leave.state, "validate")
                original = leave.read(checked)
                leave_type = leave.holiday_status_id.with_context(lang="en_US")
                leave_type.name = "Company reviewed absence type"
                convert_file(self.env, "l10n_cz_hr_payroll_oca", data_file, {}, mode="update")
                self.env.flush_all()
                leave.invalidate_recordset()
                leave_type.invalidate_recordset()
                self.assertEqual(leave.read(checked), original)
                self.assertEqual(leave_type.name, "Company reviewed absence type")

    def _payslip_march(self, employee, contract):
        """A March-2026 payslip with worked-day lines populated (incl. leaves)."""
        payslip = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "Payslip %s" % employee.name,
                    "employee_id": employee.id,
                    "contract_id": contract.id,
                    "struct_id": self.structure.id,
                    "company_id": self.company.id,
                    "date_from": date(2026, 3, 1),
                    "date_to": date(2026, 3, 31),
                }
            )
        )
        wd = payslip.get_worked_day_lines(
            contract, date(2026, 3, 1), date(2026, 3, 31)
        )
        payslip.write({"worked_days_line_ids": [(0, 0, line) for line in wd]})
        payslip.compute_sheet()
        return payslip

    def _seed_prior_quarter(self, employee, contract):
        """Seed a done Dec-2025 payslip (rozhodné období for a March slip).

        Returns (phv, counted_basic, worked_hours) computed from the seed so the
        expected průměrný výdělek can be cross-checked exactly.
        """
        seed = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "Seed %s" % employee.name,
                    "employee_id": employee.id,
                    "contract_id": contract.id,
                    "struct_id": self.structure.id,
                    "company_id": self.company.id,
                    "date_from": date(2025, 12, 1),
                    "date_to": date(2025, 12, 31),
                }
            )
        )
        wd = seed.get_worked_day_lines(
            contract, date(2025, 12, 1), date(2025, 12, 31)
        )
        seed.write({"worked_days_line_ids": [(0, 0, line) for line in wd]})
        seed.compute_sheet()
        seed.write({"state": "done"})
        counted = seed.get_salary_line_total("BASIC")
        hours = sum(
            line.number_of_hours
            for line in seed.worked_days_line_ids
            if line.code == "WORK100"
        )
        return counted / hours, counted, hours

    def test_refunded_payslip_leaves_the_average(self):
        """A refund is a confirmed copy with the same positive lines and
        worked days. The refunded month must leave the rozhodné období, not
        count twice: November at 30 000 is refunded, so the March average is
        December's alone."""
        emp, con = self._employee("Vraceny", wage=30000.0)
        november = self.env["hr.payslip"].with_company(self.company).create({
            "name": "November %s" % emp.name,
            "employee_id": emp.id,
            "contract_id": con.id,
            "struct_id": self.structure.id,
            "company_id": self.company.id,
            "date_from": date(2025, 11, 1),
            "date_to": date(2025, 11, 30),
        })
        november.write({"worked_days_line_ids": [(0, 0, line) for line in
            november.get_worked_day_lines(con, date(2025, 11, 1), date(2025, 11, 30))]})
        november.compute_sheet()
        november.write({"state": "done"})
        con.wage = 50000.0
        phv, _counted, _hours = self._seed_prior_quarter(emp, con)
        march = self._payslip_march(emp, con)
        self.assertNotAlmostEqual(march.l10n_cz_average_hourly_earnings(), phv, 2)
        november.refund_sheet()
        self.assertTrue(november.refunded_id.credit_note)
        self.assertEqual(november.refunded_id.state, "done")
        self.assertAlmostEqual(march.l10n_cz_average_hourly_earnings(), phv, 2)

    def test_holiday_nahrada_from_average_earnings(self):
        """Holiday (dovolená): BASIC prorated down, náhrada added at the computed
        průměrný výdělek (from a seeded prior-quarter payslip), GROSS keeps it."""
        emp, con = self._employee(
            "Dovolenkar", wage=50000.0, l10n_cz_tax_declaration=True
        )
        phv, counted, seed_hours = self._seed_prior_quarter(emp, con)
        self.assertGreater(phv, 134.40)  # above the 2026 hourly minimum floor
        # Holiday Mon 2 - Fri 6 March 2026 (5 working days).
        self._make_leave(emp, "leave_type_cz_holiday", date(2026, 3, 2), date(2026, 3, 6))
        p = self._payslip_march(emp, con)
        holiday_hours = sum(
            abs(line.number_of_hours)
            for line in p.worked_days_line_ids
            if line.code == "CZHOLIDAY"
        )
        self.assertGreater(holiday_hours, 0.0)
        expected_nahrada = round(holiday_hours * phv, 2)
        self.assertEqual(self._t(p, "HOLIDAYNAHRADA"), expected_nahrada)
        # BASIC prorated down by the holiday hours.
        self.assertLess(self._t(p, "BASIC"), 50000.0)
        # Holiday náhrada is insurable + taxable -> inside GROSS.
        self.assertAlmostEqual(
            self._t(p, "GROSS"),
            round(self._t(p, "BASIC") + expected_nahrada, 2),
            2,
        )

    def test_sick_leave_drives_nahrada(self):
        """A sickness leave drives SICKNAHRADA (hours read from the leave line)."""
        emp, con = self._employee(
            "NemocnyLeave",
            wage=50000.0,
            l10n_cz_tax_declaration=True,
            l10n_cz_avg_hourly_earnings=200.0,  # manual PHV override -> reduced 180
        )
        # Sickness Mon 2 - Fri 6 March 2026 (5 working days = 40h at 8h/day).
        self._make_leave(emp, "leave_type_cz_sick", date(2026, 3, 2), date(2026, 3, 6))
        p = self._payslip_march(emp, con)
        sick_hours = sum(
            abs(line.number_of_hours)
            for line in p.worked_days_line_ids
            if line.code == "CZSICK"
        )
        self.assertEqual(sick_hours, 40.0)
        # reduced = min(200,rh1)*0.9 = 180; 0.60 * 180 * 40 = 4320.
        self.assertEqual(self._t(p, "SICKNAHRADA"), 4320.0)
        # Sick absence prorates BASIC down; sick pay stays outside GROSS.
        self.assertLess(self._t(p, "BASIC"), 50000.0)
        self.assertEqual(self._t(p, "GROSS"), self._t(p, "BASIC"))

    def test_unpaid_leave_proration_and_health_topup(self):
        """Unpaid leave prorates BASIC below the minimum health base -> the
        employee bears the 13.5 % min-base top-up."""
        emp, con = self._employee(
            "Neplacene", wage=25000.0, l10n_cz_tax_declaration=False
        )
        # Unpaid Mon 2 - Fri 13 March 2026 (10 working days).
        self._make_leave(emp, "leave_type_cz_unpaid", date(2026, 3, 2), date(2026, 3, 13))
        p = self._payslip_march(emp, con)
        unpaid_hours = sum(
            abs(line.number_of_hours)
            for line in p.worked_days_line_ids
            if line.code == "CZUNPAID"
        )
        self.assertGreater(unpaid_hours, 0.0)
        basic = self._t(p, "BASIC")
        self.assertLess(basic, 25000.0)  # prorated down
        gross = self._t(p, "GROSS")
        self.assertEqual(gross, basic)  # no employer pay for unpaid leave
        self.assertLess(gross, 22400.0)  # below the 2026 min health base
        # Unpaid leave does not reduce the minimum base (§ 3 odst. 9 lists
        # only důležité osobní překážky), so the employee tops up to 22400.
        ee, er = self._expected_health(gross, 22400.0)
        self.assertEqual(self._t(p, "HEALTHEE"), -ee)
        self.assertEqual(self._t(p, "HEALTHER"), er)

    def test_full_month_with_leave_types_unchanged(self):
        """A full worked month (leave types installed, no leave taken) is
        identical to the standard payslip."""
        emp, con = self._employee(
            "PlnyMesic", wage=50000.0, l10n_cz_tax_declaration=True
        )
        p = self._payslip_march(emp, con)
        self.assertEqual(self._t(p, "BASIC"), 50000.0)
        self.assertEqual(self._t(p, "GROSS"), 50000.0)
        self.assertEqual(self._t(p, "SOCIALEE"), -3550.0)
        self.assertEqual(self._t(p, "HEALTHEE"), -2250.0)
        self.assertEqual(self._t(p, "NET"), 39270.0)
        self.assertEqual(self._t(p, "HOLIDAYNAHRADA"), 0.0)
        self.assertEqual(self._t(p, "SICKNAHRADA"), 0.0)

    # -- Annual tax reconciliation (roční zúčtování, §38ch/§38ča) ----------

    def _month_slip(self, employee, contract, month):
        d_from = date(2026, month, 1)
        d_to = d_from + relativedelta(day=31)
        slip = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "Slip %s/2026 %s" % (month, employee.name),
                    "employee_id": employee.id,
                    "contract_id": contract.id,
                    "struct_id": self.structure.id,
                    "company_id": self.company.id,
                    "date_from": d_from,
                    "date_to": d_to,
                }
            )
        )
        slip.compute_sheet()
        slip.write({"state": "done"})
        return slip

    def test_annual_refund_pension_deduction(self):
        """Golden case: wage 50 000, prohlášení, no children, 24 000 §15 pension.

        12 monthly slips: TAXBASE 50 000, INCOMETAX -7 500, TAXCREDIT 2 570 ->
        Σ net advance 59 160. Annual: base 600 000 - 24 000 = 576 000; tax
        86 400; minus poplatník 30 840 = 55 560. Přeplatek 3 600 (= 15 % of
        24 000).
        """
        emp, con = self._employee(
            "Rocni Zuctovani", wage=50000.0, l10n_cz_tax_declaration=True
        )
        for m in range(1, 13):
            self._month_slip(emp, con, m)

        recon = self.env["hr.payroll.cz.annual.tax.recon"].create(
            {
                "employee_id": emp.id,
                "company_id": self.company.id,
                "year": 2026,
                "l10n_cz_pension_contrib": 24000.0,
            }
        )
        recon.action_compute()

        self.assertEqual(recon.l10n_cz_annual_gross_base, 600000.0)
        self.assertEqual(recon.l10n_cz_nontaxable_total, 24000.0)
        self.assertEqual(recon.l10n_cz_annual_tax_base, 576000.0)
        self.assertEqual(recon.l10n_cz_annual_tax, 86400.0)
        self.assertEqual(recon.l10n_cz_annual_slevy, 30840.0)
        self.assertEqual(recon.l10n_cz_annual_final_tax, 55560.0)
        self.assertEqual(recon.l10n_cz_advances_withheld, 59160.0)
        self.assertEqual(recon.l10n_cz_overpayment, 3600.0)
        self.assertEqual(recon.l10n_cz_bonus_doplatek, 0.0)
        self.assertEqual(recon.l10n_cz_settlement_total, 3600.0)

        march = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "March Settlement",
                    "employee_id": emp.id,
                    "contract_id": con.id,
                    "struct_id": self.structure.id,
                    "company_id": self.company.id,
                    "date_from": date(2026, 3, 1),
                    "date_to": date(2026, 3, 31),
                }
            )
        )
        recon.action_post_to_payslip(march)
        self.assertEqual(self._t(march, "ANNUAL_TAX_SETTLEMENT"), 3600.0)
        # Standard monthly net 39 270 + 3 600 settlement.
        self.assertEqual(self._t(march, "NET"), 42870.0)
        self.assertEqual(recon.state, "done")

    def test_standard_payslip_has_no_settlement_line(self):
        """A monthly payslip without the reconciliation input is unchanged."""
        emp, con = self._employee(
            "Bez Zuctovani", wage=50000.0, l10n_cz_tax_declaration=True
        )
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "ANNUAL_TAX_SETTLEMENT"), 0.0)
        self.assertEqual(self._t(p, "NET"), 39270.0)
# -- Multi-company country scoping (config visible only per country) ---

    def test_country_scoping_config(self):
        """CZ salary structure and leave types are country-scoped: a payroll
        user working in a CZ company sees only CZ (and country-global) config,
        never another country's, mirroring the accounting localization."""
        cz = self.env.ref("base.cz")
        sk = self.env.ref("base.sk")
        # Our shipped config carries CZ and is company-global.
        self.assertEqual(self.structure.country_id, cz)
        self.assertFalse(self.structure.company_id)
        leave_cz = self.env.ref("l10n_cz_hr_payroll_oca.leave_type_cz_holiday")
        self.assertEqual(leave_cz.country_id, cz)
        self.assertFalse(leave_cz.company_id)
        # Foreign (SK) config created inline to prove isolation.
        sk_struct = self.env["hr.payroll.structure"].create(
            {"name": "SK Struct", "code": "SKX",
             "country_id": sk.id, "company_id": False}
        )
        sk_leave = self.env["hr.leave.type"].create(
            {"name": "SK Leave", "country_id": sk.id, "company_id": False}
        )
        # A payroll user who works in the CZ company only.
        gfield = "group_ids" if "group_ids" in self.env.user._fields else "groups_id"
        user = self.env["res.users"].create(
            {
                "name": "CZ Scope User",
                "login": "cz_scope_user",
                "company_id": self.company.id,
                "company_ids": [(6, 0, [self.company.id])],
                gfield: [
                    (4, self.env.ref("payroll.group_payroll_user").id),
                    (4, self.env.ref("hr_holidays.group_hr_holidays_user").id),
                ],
            }
        )
        structs = self.env["hr.payroll.structure"].with_user(user).search([])
        self.assertIn(self.structure, structs)
        self.assertNotIn(sk_struct, structs)
        leaves = self.env["hr.leave.type"].with_user(user).search([])
        self.assertIn(leave_cz, leaves)
        self.assertNotIn(sk_leave, leaves)
        # An explicit country-filtered search returns only CZ config too.
        cz_only = self.env["hr.payroll.structure"].search(
            ["|", ("country_id", "=", False), ("country_id", "=", cz.id)]
        )
        self.assertIn(self.structure, cz_only)
        self.assertNotIn(sk_struct, cz_only)

    # ------------------------------------------------------------------
    # §§ 207-209 — překážky na straně ZAMĚSTNAVATELE
    # ------------------------------------------------------------------
    def _employer_obstacle_hours(self, payslip, code):
        return sum(
            abs(line.number_of_hours)
            for line in payslip.worked_days_line_ids
            if line.code == code
        )

    def test_employer_obstacle_prostoj_is_paid_at_eighty_percent(self):
        """§ 207 a): prostoj is náhrada at 80 % of průměrný výdělek. Booked as
        the § 199 paid obstacle it would be paid in full — the only way to
        record it before, and a fifth too much."""
        emp, con = self._employee(
            "Prostojar", wage=50000.0, l10n_cz_tax_declaration=True
        )
        phv, _counted, _hours = self._seed_prior_quarter(emp, con)
        self._make_leave(
            emp, "leave_type_cz_employer_prostoj",
            date(2026, 3, 2), date(2026, 3, 6),
        )
        p = self._payslip_march(emp, con)
        hours = self._employer_obstacle_hours(p, "CZPROSTOJ")
        self.assertGreater(hours, 0.0)
        self.assertEqual(
            self._t(p, "PREKAZKANAHRADA"), round(hours * phv * 0.8, 2)
        )
        # and emphatically not the full-rate amount
        self.assertLess(self._t(p, "PREKAZKANAHRADA"), round(hours * phv, 2))

    def test_employer_obstacle_each_reason_has_its_own_rate(self):
        """All four §§ 207-209 reasons in one month, each at its own rate."""
        emp, con = self._employee(
            "Prekazkar", wage=50000.0, l10n_cz_tax_declaration=True
        )
        phv, _counted, _hours = self._seed_prior_quarter(emp, con)
        for xmlid, day in (
            ("leave_type_cz_employer_prostoj", 2),
            ("leave_type_cz_employer_povetrnost", 3),
            ("leave_type_cz_employer_jine", 4),
            ("leave_type_cz_employer_castecna", 5),
        ):
            self._make_leave(emp, xmlid, date(2026, 3, day), date(2026, 3, day))
        p = self._payslip_march(emp, con)
        rates = {
            "CZPROSTOJ": 0.8,
            "CZPOVETRNOST": 0.6,
            "CZJINEPREKAZKY": 1.0,
            # § 209 without an agreement or internal regulation is § 208:
            # 100 %, the company default.
            "CZCASTECNA": 1.0,
        }
        expected = 0.0
        for code, pct in rates.items():
            hours = self._employer_obstacle_hours(p, code)
            self.assertGreater(hours, 0.0, "%s must keep its own line" % code)
            expected += hours * phv * pct
        self.assertEqual(self._t(p, "PREKAZKANAHRADA"), round(expected, 2))

    def test_employer_obstacle_is_insurable_and_taxable(self):
        """§ 208 is the 100 % reason, so GROSS comes out whole — BASIC is cut by
        the absence hours and the náhrada pays exactly them back."""
        emp, con = self._employee(
            "Jinar", wage=50000.0, l10n_cz_tax_declaration=True
        )
        self._seed_prior_quarter(emp, con)
        self._make_leave(
            emp, "leave_type_cz_employer_jine",
            date(2026, 3, 2), date(2026, 3, 6),
        )
        p = self._payslip_march(emp, con)
        self.assertGreater(self._t(p, "PREKAZKANAHRADA"), 0.0)
        self.assertAlmostEqual(
            self._t(p, "GROSS"),
            round(self._t(p, "BASIC") + self._t(p, "PREKAZKANAHRADA"), 2),
            2,
        )

    def test_employer_obstacle_rates_are_data_not_code(self):
        """The percentages are dated rule parameters: change one and the
        payslip follows, with no edit to a rule body."""
        emp, con = self._employee(
            "Datar", wage=50000.0, l10n_cz_tax_declaration=True
        )
        phv, _counted, _hours = self._seed_prior_quarter(emp, con)
        param = self.env.ref(
            "l10n_cz_hr_payroll_oca.rule_parameter_prekazka_prostoj_pct"
        )
        self.env["hr.rule.parameter.value"].create(
            {
                "rule_parameter_id": param.id,
                "parameter_value": "95",
                "date_from": date(2026, 3, 1),
            }
        )
        self._make_leave(
            emp, "leave_type_cz_employer_prostoj",
            date(2026, 3, 2), date(2026, 3, 6),
        )
        p = self._payslip_march(emp, con)
        hours = self._employer_obstacle_hours(p, "CZPROSTOJ")
        self.assertEqual(
            self._t(p, "PREKAZKANAHRADA"), round(hours * phv * 0.95, 2)
        )

    # ------------------------------------------------------------------
    # §§ 195-196 — mateřská / rodičovská / otcovská
    # ------------------------------------------------------------------
    def test_family_leave_is_unpaid_by_the_employer(self):
        """PPM / rodičovský příspěvek / otcovská are dávky of ČSSZ: the employer
        records the absence, prorates BASIC down and pays nothing."""
        for xmlid, code in (
            ("leave_type_cz_materska", "CZMATERSKA"),
            ("leave_type_cz_rodicovska", "CZRODICOVSKA"),
            ("leave_type_cz_otcovska", "CZOTCOVSKA"),
        ):
            with self.subTest(code=code):
                emp, con = self._employee(
                    "Rodic %s" % code, wage=50000.0,
                    l10n_cz_tax_declaration=True,
                )
                self._make_leave(emp, xmlid, date(2026, 3, 2), date(2026, 3, 6))
                p = self._payslip_march(emp, con)
                hours = sum(
                    abs(line.number_of_hours)
                    for line in p.worked_days_line_ids
                    if line.code == code
                )
                self.assertGreater(hours, 0.0, "%s must keep its own line" % code)
                self.assertLess(self._t(p, "BASIC"), 50000.0)
                self.assertAlmostEqual(self._t(p, "HOLIDAYNAHRADA"), 0.0, 2)
                self.assertAlmostEqual(self._t(p, "PREKAZKANAHRADA"), 0.0, 2)
                self.assertAlmostEqual(
                    self._t(p, "GROSS"), self._t(p, "BASIC"), places=2
                )

    def test_general_interest_absences_ride_the_obstacle_bucket(self):
        """§§ 201-203 are paid at průměrný výdělek, so they carry CZOBSTACLE.
        Dárcovství krve is here because the Slovak § 138 counterpart was added
        first and the two must not drift apart."""
        for xmlid in ("leave_type_cz_darovani_krve",
                      "leave_type_cz_verejna_funkce",
                      "leave_type_cz_obecny_zajem"):
            with self.subTest(xmlid=xmlid):
                ltype = self.env.ref("l10n_cz_hr_payroll_oca." + xmlid)
                self.assertEqual(ltype.l10n_cz_payroll_code, "CZOBSTACLE")
                self.assertFalse(ltype.requires_allocation)

    def test_blood_donation_is_paid_at_average_earnings(self):
        """§ 203: paid, so it must reach OBSTACLENAHRADA and keep GROSS whole."""
        emp, con = self._employee(
            "Darce", wage=50000.0, l10n_cz_tax_declaration=True)
        self._seed_prior_quarter(emp, con)
        self._make_leave(emp, "leave_type_cz_darovani_krve",
                         date(2026, 3, 2), date(2026, 3, 3))
        p = self._payslip_march(emp, con)
        self.assertGreater(self._t(p, "OBSTACLENAHRADA"), 0.0)
        self.assertLess(self._t(p, "BASIC"), 50000.0)
        self.assertAlmostEqual(
            self._t(p, "GROSS"),
            round(self._t(p, "BASIC") + self._t(p, "OBSTACLENAHRADA"), 2), 2)

    def test_cz_absence_set_matches_the_slovak_one(self):
        """Study leave and quarantine went into the Slovak module first. The
        two countries must not drift apart on absences that exist in both
        labour codes — the blood-donation gap was exactly this, one day
        earlier."""
        for xmlid, code in (
            ("leave_type_cz_vzdelavani", "CZOBSTACLE"),
            ("leave_type_cz_vzdelavani_unpaid", "CZUNPAID"),
            ("leave_type_cz_karantena", "CZSICK"),
        ):
            with self.subTest(xmlid=xmlid):
                ltype = self.env.ref("l10n_cz_hr_payroll_oca." + xmlid)
                self.assertEqual(ltype.l10n_cz_payroll_code, code)
                self.assertFalse(ltype.requires_allocation)

    # ------------------------------------------------------------------
    # § 192 ZP — sickness compensation: first 14 calendar days only
    # ------------------------------------------------------------------
    def test_sick_compensation_stops_after_fourteen_days(self):
        """A DPN lasting all March: the employer pays only 1-14 March
        (10 working days = 80 h); from day 15 ČSSZ pays nemocenské.
        0.60 x 180 x 80 = 8640, not 0.60 x 180 x 176 = 19008."""
        emp, con = self._employee(
            "Dlouhodobe Nemocny", wage=50000.0, l10n_cz_tax_declaration=False,
            l10n_cz_avg_hourly_earnings=200.0)
        self._make_leave(emp, "leave_type_cz_sick", date(2026, 3, 1), date(2026, 3, 31))
        p = self._payslip_march(emp, con)
        self.assertEqual(p.l10n_cz_leave_hours("CZSICK"), 176.0)
        self.assertEqual(p.l10n_cz_sick_compensated_hours(), 80.0)
        self.assertEqual(self._t(p, "SICKNAHRADA"), 8640.0)
        # Exempt from tax (§ 6 odst. 9 písm. p) ZDP), no insurance, no minimum
        # health base left: the whole compensation is paid out.
        self.assertEqual(self._t(p, "TAXBASE"), 0.0)
        self.assertEqual(self._t(p, "INCOMETAX"), 0.0)
        self.assertEqual(self._t(p, "WHTAX"), 0.0)
        self.assertEqual(self._t(p, "HEALTHEE"), 0.0)
        self.assertEqual(self._t(p, "NET"), 8640.0)

    def test_sick_fourteen_days_run_across_requests(self):
        """The 14 days count from the first day of an uninterrupted DPN, even
        across a second time-off request: 23 Feb + 13 days = 8 March, so
        March pays only 2-6 March (40 h)."""
        emp, con = self._employee(
            "Prodlouzena Nemoc", wage=50000.0, l10n_cz_tax_declaration=True,
            l10n_cz_avg_hourly_earnings=200.0)
        self._make_leave(emp, "leave_type_cz_sick", date(2026, 2, 23), date(2026, 2, 28))
        self._make_leave(emp, "leave_type_cz_sick", date(2026, 3, 1), date(2026, 3, 13))
        p = self._payslip_march(emp, con)
        self.assertEqual(p.l10n_cz_leave_hours("CZSICK"), 80.0)
        self.assertEqual(self._t(p, "SICKNAHRADA"), 4320.0)

    # ------------------------------------------------------------------
    # Health insurance (zák. 592/1992, § 9 zák. 48/1997)
    # ------------------------------------------------------------------
    def test_health_premium_rounded_up_per_employee(self):
        """§ 2 odst. 2: 13.5 % of 30001 = 4050.135 -> 4051; the employee's
        third rounded up -> 1351; the employer pays the rest, 2700."""
        emp, con = self._employee(
            "Zaokrouhleni", wage=30001.0, l10n_cz_tax_declaration=True)
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "HEALTHEE"), -1351.0)
        self.assertEqual(self._t(p, "HEALTHER"), 2700.0)

    def test_health_min_base_prorated_for_a_partial_month(self):
        """§ 3 odst. 9 písm. a): hired on 16 March, the minimum base is 16/31
        of 22400, not the whole 22400."""
        emp, con = self._employee(
            "Pulmesicni", wage=15000.0, date_start=date(2026, 3, 16),
            resource_calendar_id=self._part_time_calendar(20).id)
        p = self._payslip_march(emp, con)
        gross = self._t(p, "GROSS")
        self.assertLess(gross, 22400.0 * 16 / 31)
        ee, er = self._expected_health(gross, 22400.0 * 16 / 31)
        self.assertEqual(self._t(p, "HEALTHEE"), -ee)
        self.assertEqual(self._t(p, "HEALTHER"), er)

    def test_health_min_base_reduced_by_sick_days(self):
        """§ 3 odst. 9 písm. b): DPN calendar days come off the minimum base -
        1-14 March sick leaves 17/31 of 22400."""
        emp, con = self._employee(
            "Nemocny Zaklad", wage=15000.0, l10n_cz_avg_hourly_earnings=200.0,
            resource_calendar_id=self._part_time_calendar(20).id)
        self._make_leave(emp, "leave_type_cz_sick", date(2026, 3, 1), date(2026, 3, 14))
        p = self._payslip_march(emp, con)
        ee, er = self._expected_health(self._t(p, "GROSS"), 22400.0 * 17 / 31)
        self.assertEqual(self._t(p, "HEALTHEE"), -ee)
        self.assertEqual(self._t(p, "HEALTHER"), er)

    def test_health_min_base_topped_up_at_another_employer(self):
        """§ 3 odst. 10: an employee with more than one employer pays the
        top-up through the one they choose. Here they chose another, so this
        payslip carries 4.5 % of the actual wage only."""
        emp, con = self._employee(
            "Druhy Zamestnavatel", wage=15000.0,
            l10n_cz_health_min_base_elsewhere=True,
            resource_calendar_id=self._part_time_calendar(20).id)
        p = self._payslip_march(emp, con)
        gross = self._t(p, "GROSS")
        self.assertLess(gross, 22400.0)
        ee, er = self._expected_health(gross, 0.0)
        self.assertEqual(self._t(p, "HEALTHEE"), -ee)
        self.assertEqual(self._t(p, "HEALTHER"), er)

    def test_health_topup_paid_by_employer_for_employer_obstacle(self):
        """§ 3 odst. 10: a base below the minimum because of an obstacle on
        the employer's side is topped up by the EMPLOYER (weather stoppage all
        March at 60 %)."""
        emp, con = self._employee(
            "Povetrnost", wage=30000.0, l10n_cz_tax_declaration=True)
        self._seed_prior_quarter(emp, con)
        self._make_leave(
            emp, "leave_type_cz_employer_povetrnost",
            date(2026, 3, 1), date(2026, 3, 31))
        p = self._payslip_march(emp, con)
        gross = self._t(p, "GROSS")
        self.assertLess(gross, 22400.0)
        ee, er = self._expected_health(gross, 22400.0, employer_pays=True)
        self.assertEqual(self._t(p, "HEALTHEE"), -ee)
        self.assertEqual(self._t(p, "HEALTHER"), er)
        # The employee pays only a third of the premium on the actual base.
        self.assertEqual(ee, math.ceil(math.ceil(round(gross * 0.135, 6)) / 3.0))

    # ------------------------------------------------------------------
    # § 209 ZP — short-time work is 100 % unless agreed
    # ------------------------------------------------------------------
    def test_partial_unemployment_rate_is_a_company_agreement(self):
        """§ 209 odst. 2: below 100 % only under an agreement with the union
        or an internal regulation (the company setting), never below 60 %."""
        emp, con = self._employee(
            "Castecna", wage=50000.0, l10n_cz_tax_declaration=True)
        phv, _counted, _hours = self._seed_prior_quarter(emp, con)
        self._make_leave(
            emp, "leave_type_cz_employer_castecna",
            date(2026, 3, 2), date(2026, 3, 2))
        for setting, paid in ((100.0, 1.0), (70.0, 0.7), (50.0, 0.6)):
            with self.subTest(setting=setting):
                self.company.l10n_cz_partial_unemployment_pct = setting
                p = self._payslip_march(emp, con)
                hours = self._employer_obstacle_hours(p, "CZCASTECNA")
                self.assertEqual(
                    self._t(p, "PREKAZKANAHRADA"), round(hours * phv * paid, 2))

    # ------------------------------------------------------------------
    # § 7a zák. 589/1992 — social insurance discount, the remaining tests
    # ------------------------------------------------------------------
    def test_social_discount_not_for_an_agreement(self):
        """§ 7a odst. 1: only a pracovní poměr - never a DPČ."""
        emp, con = self._employee(
            "Sleva DPC", wage=20000.0, l10n_cz_agreement_type="dpc",
            l10n_cz_social_discount_category="over55",
            resource_calendar_id=self._part_time_calendar(20).id)
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "SOCIAL_DISCOUNT"), 0.0)

    def test_social_discount_hourly_base_cap(self):
        """§ 7a odst. 3 písm. b): base per hour above 1.15 % of the average
        wage (564) - 60000 over 88 h is 682 an hour."""
        emp, con = self._employee(
            "Sleva Hodina", wage=60000.0, l10n_cz_tax_declaration=True,
            l10n_cz_social_discount_category="over55",
            resource_calendar_id=self._part_time_calendar(20).id)
        p = self._payslip(emp, con)
        self.assertEqual(self._t(p, "SOCIAL_DISCOUNT"), 0.0)

    # ------------------------------------------------------------------
    # User interface
    # ------------------------------------------------------------------
    def test_czech_fields_on_the_employee_form(self):
        """The Czech data is per employee: editable on the employee form, not
        only on the contract template."""
        arch = self.env["hr.employee"].get_views(
            [(False, "form")])["views"]["form"]["arch"]
        for field in ("l10n_cz_agreement_type", "l10n_cz_tax_declaration",
                      "l10n_cz_children_t1", "l10n_cz_social_discount_category"):
            self.assertIn('name="%s"' % field, arch)

    def test_payroll_code_on_the_leave_type_form(self):
        arch = self.env["hr.leave.type"].get_views(
            [(False, "form")])["views"]["form"]["arch"]
        self.assertIn('name="l10n_cz_payroll_code"', arch)

    def test_rule_parameters_have_a_menu(self):
        menu = self.env.ref("l10n_cssk_hr_rule_parameter_oca.hr_rule_parameter_menu")
        self.assertEqual(menu.action.res_model, "hr.rule.parameter")
        arch = self.env["hr.rule.parameter"].get_views(
            [(False, "form")])["views"]["form"]["arch"]
        self.assertIn('name="parameter_value_ids"', arch)
