# Copyright 2026 Data Dance s.r.o.
# Copyright 2026 votrelec
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
#
# These tests assert the Slovak payroll behaviour on the 19.0 engine, where a
# contract is an ``hr.version`` record owned by the employee:
#   * TAXBASE = gross − employee social − employee health
#   * NČZD applied (and gated on the signed declaration)
#   * income tax matches a hand-computed monthly advance
#   * CHILD_BONUS credited for an employee with children
#   * dated parameters exercised by one 2025-dated and one 2026-dated payslip
#     (health rate 4% -> 5%, NČZD 479.48 -> 497.23).

from copy import deepcopy
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import patch

from psycopg2 import IntegrityError

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger
from odoo.tools.convert import convert_file
from odoo.addons.payroll.models.base_browsable import WorkedDays


@tagged("post_install", "-at_install")
class TestSkPayroll(TransactionCase):
    def setUp(self):
        super().setUp()
        # These tests compute the engine with synthetic wages (100, 500) below
        # the statutory minimum wage claim. With l10n_sk_hr_payroll_surcharges
        # installed, its MIN_WAGE_TOPUP rule would raise them to the claim and
        # change every figure; the top-up is that module's to test, not this
        # one's. Switch it off here, and only when the module is present.
        Payslip = type(self.env["hr.payslip"])
        if hasattr(Payslip, "_l10n_sk_min_wage_claim_applies"):
            patcher = patch.object(
                Payslip, "_l10n_sk_min_wage_claim_applies", return_value=False)
            patcher.start()
            self.addCleanup(patcher.stop)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang='en_US'))
        cls.company = cls.env["res.company"].create(
            {
                "name": "SK Test Co",
                "country_id": cls.env.ref("base.sk").id,
            }
        )
        cls.env.user.company_ids |= cls.company
        cls.calendar = cls.env["resource.calendar"].create(
            {
                "name": "SK 40h/week",
                "company_id": cls.company.id,
            }
        )
        cls.structure = cls.env.ref(
            "l10n_sk_hr_payroll_oca.hr_payroll_structure_sk_employee_salary"
        )
        # Declaration signed, 2 children < 15, standard (non-ZŤP), no meal.
        cls.contract, cls.employee = cls._make_contract(
            "Jozko Mrkvicka",
            2000.0,
            date(2024, 1, 1),
            cls.calendar,
            l10n_sk_tax_declaration_signed=True,
            l10n_sk_children_under_15=2,
        )
        # Employee without a signed declaration (to prove NČZD gating).
        cls.contract_nodecl, cls.employee_nodecl = cls._make_contract(
            "Anna Bezvyhlasenia",
            2000.0,
            date(2024, 1, 1),
            cls.calendar,
            l10n_sk_tax_declaration_signed=False,
        )

    @classmethod
    def _structure_for(cls, agreement_type):
        """The structure representing a Slovak employment form.

        The structure decides the form now, and a contract may not disagree
        with it, so a fixture asking for a dohoda has to sit on the matching
        structure rather than setting the agreement type underneath one that
        says "employment".
        """
        by_form = {
            "dovp": "l10n_sk_hr_payroll_oca.hr_payroll_structure_sk_dovp",
            "dopc": "l10n_sk_hr_payroll_oca.hr_payroll_structure_sk_dopc",
            "dobps": "l10n_sk_hr_payroll_oca.hr_payroll_structure_sk_dobps",
        }
        xmlid = by_form.get(agreement_type)
        return cls.env.ref(xmlid) if xmlid else cls.structure

    @classmethod
    def _make_contract(cls, name, wage, date_start, calendar, struct=None, **l10n):
        if struct is None and l10n.get("l10n_sk_agreement_type"):
            struct = cls._structure_for(l10n["l10n_sk_agreement_type"])
        """Create an employee and populate its current version (the "contract").

        On 19.0 the payslip ``contract_id`` is an ``hr.version``; the Slovak
        payroll fields live on that version.  Returns ``(version, employee)`` to
        keep the ``(contract, employee)`` call sites unchanged.
        """
        employee = cls.env["hr.employee"].create(
            {
                "name": name,
                "company_id": cls.company.id,
                "resource_calendar_id": calendar.id,
            }
        )
        version = employee.version_id
        vals = {
            "contract_date_start": date_start,
            "date_version": date_start,
            "wage": wage,
            "resource_calendar_id": calendar.id,
            "struct_id": (struct or cls.structure).id,
        }
        vals.update(l10n)
        version.write(vals)
        return version, employee

    def _make_payslip(self, contract, employee, date_from, date_to):
        payslip = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "Payslip %s" % date_from,
                    "employee_id": employee.id,
                    "contract_id": contract.id,
                    # The contract's own structure, so a dohoda fixture is paid
                    # through the structure that declares its form.
                    "struct_id": (contract.struct_id or self.structure).id,
                    "company_id": self.company.id,
                    "date_from": date_from,
                    "date_to": date_to,
                }
            )
        )
        payslip.compute_sheet()
        return payslip

    def test_basic_salary_rule_calls_cooperative_country_hook(self):
        payslip = self._make_payslip(
            self.contract_nodecl,
            self.employee_nodecl,
            date(2026, 6, 1),
            date(2026, 6, 30),
        )
        with patch.object(
            type(payslip), "l10n_sk_basic_salary", return_value=1234.56
        ) as hook:
            payslip.compute_sheet()
        hook.assert_called_once()
        self.assertEqual(payslip.get_salary_line_total("BASIC"), 1234.56)
        self.assertEqual(payslip.get_salary_line_total("GROSS"), 1234.56)

    def test_monthly_cash_wage_input_runs_native_insurance_and_tax(self):
        payslip = self._make_payslip(
            self.contract_nodecl, self.employee_nodecl,
            date(2026, 6, 1), date(2026, 6, 30),
        )
        before = self.contract_nodecl.wage
        with patch.object(type(payslip), "_l10n_sk_monthly_cash_wage", return_value=2500):
            payslip.compute_sheet()
        self.assertEqual(self.contract_nodecl.wage, before)
        self.assertEqual(payslip.contract_id, self.contract_nodecl)
        self.assertEqual(payslip.get_salary_line_total("BASIC"), 2500)
        self.assertEqual(payslip.get_salary_line_total("GROSS"), 2500)
        self.assertAlmostEqual(payslip.get_salary_line_total("SOCIALEMPLOYEETOTAL"), -360)
        self.assertAlmostEqual(payslip.get_salary_line_total("HEALTH"), -125)
        self.assertAlmostEqual(payslip.get_salary_line_total("TAXBASE"), 2140)
        self.assertAlmostEqual(payslip.get_salary_line_total("INCOMETAX"), -406.60)
        self.assertAlmostEqual(payslip.get_salary_line_total("NET"), 1733.40)

    def test_monthly_cash_wage_input_preserves_proration(self):
        payslip = self._make_payslip(
            self.contract_nodecl, self.employee_nodecl,
            date(2026, 6, 1), date(2026, 6, 30),
        )
        with patch.object(type(payslip), "_l10n_sk_monthly_cash_wage", return_value=2500):
            for sign in (-1, 1):
                worked = WorkedDays(self.employee_nodecl.id, {
                    "WORK100": SimpleNamespace(number_of_hours=88),
                    "DOVOLENKA": SimpleNamespace(number_of_hours=sign * 8),
                }, self.env)
                self.assertAlmostEqual(payslip.l10n_sk_basic_salary(
                    self.contract_nodecl, worked, scheduled_hours=176,
                ), 2500 * 80 / 176)
            empty = WorkedDays(self.employee_nodecl.id, {}, self.env)
            self.assertEqual(payslip.l10n_sk_basic_salary(self.contract_nodecl, empty), 2500)

    def test_monthly_cash_wage_input_is_not_used_for_hourly_pay(self):
        self.contract_nodecl.l10n_sk_hourly_wage = 20
        payslip = self._make_payslip(
            self.contract_nodecl, self.employee_nodecl,
            date(2026, 6, 1), date(2026, 6, 30),
        )
        worked = WorkedDays(self.employee_nodecl.id, {
            "WORK100": SimpleNamespace(number_of_hours=2.5),
        }, self.env)
        with patch.object(type(payslip), "_l10n_sk_monthly_cash_wage",
                          side_effect=AssertionError("A monthly input cannot replace hourly pay")):
            self.assertEqual(payslip.l10n_sk_basic_salary(self.contract_nodecl, worked), 50)

    def test_basic_salary_hook_preserves_segment_divisor_and_absence_signs(self):
        payslip = self._make_payslip(
            self.contract_nodecl,
            self.employee_nodecl,
            date(2026, 6, 1),
            date(2026, 6, 30),
        )
        for sign in (-1, 1):
            worked = WorkedDays(
                self.employee_nodecl.id,
                {
                    "WORK100": SimpleNamespace(number_of_hours=88),
                    "DOVOLENKA": SimpleNamespace(number_of_hours=sign * 8),
                },
                self.env,
            )
            self.assertAlmostEqual(
                payslip.l10n_sk_basic_salary(
                    self.contract_nodecl, worked, scheduled_hours=176
                ),
                2000 * 80 / 176,
            )
        empty = WorkedDays(self.employee_nodecl.id, {}, self.env)
        self.assertEqual(
            payslip.l10n_sk_basic_salary(self.contract_nodecl, empty), 2000
        )

    def test_basic_salary_hook_preserves_hourly_wage(self):
        payslip = self._make_payslip(
            self.contract_nodecl,
            self.employee_nodecl,
            date(2026, 6, 1),
            date(2026, 6, 30),
        )
        self.contract_nodecl.l10n_sk_hourly_wage = 20
        worked = WorkedDays(
            self.employee_nodecl.id,
            {
                "WORK100": SimpleNamespace(number_of_hours=2.5),
            },
            self.env,
        )
        self.assertEqual(payslip.l10n_sk_basic_salary(self.contract_nodecl, worked), 50)
        missing_work = WorkedDays(self.employee_nodecl.id, {
            "DOVOLENKA": SimpleNamespace(number_of_hours=8),
        }, self.env)
        self.assertEqual(
            payslip.l10n_sk_basic_salary(self.contract_nodecl, missing_work), 0)
        excess = WorkedDays(self.employee_nodecl.id, {
            "WORK100": SimpleNamespace(number_of_hours=8),
            "DOVOLENKA": SimpleNamespace(number_of_hours=-16),
        }, self.env)
        self.assertEqual(
            payslip.l10n_sk_basic_salary(self.contract_nodecl, excess), 0)

    def test_hourly_wage_excludes_approved_leave_from_basic(self):
        contract, employee, _calendar = self._abs_setup()
        contract.write({"wage": 3520, "l10n_sk_hourly_wage": 20})
        self._seed_prior_quarter(contract, employee)
        self._make_leave(
            employee, "l10n_sk_leave_type_dovolenka", date(2026, 6, 8), date(2026, 6, 8)
        )
        for positive in (False, True):
            with self.subTest(leaves_positive=positive):
                self.env["ir.config_parameter"].sudo().set_param(
                    "payroll.leaves_positive", positive
                )
                payslip = self._worked_payslip(
                    contract, employee, date(2026, 6, 1), date(2026, 6, 30)
                )
                self.assertEqual(payslip.get_salary_line_total("BASIC"), 3360)
                self.assertEqual(
                    payslip.get_salary_line_total("DOVOLENKA_NAHRADA"), 160
                )
                self.assertEqual(payslip.get_salary_line_total("GROSS"), 3520)

    def test_2026_payslip(self):
        """2026: health ee 5%, NČZD 497.23, bonus for 2 children."""
        p = self._make_payslip(
            self.contract, self.employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        line = p.get_salary_line_total

        # gross = full monthly wage (meal excluded)
        self.assertAlmostEqual(line("GROSS"), 2000.0, places=2)
        # SOCIALEMPLOYEE category holds BOTH social funds (9.4% = 188) and the
        # employee health premium (5% = 100), so the total is -288.00.
        self.assertAlmostEqual(line("SOCIALEMPLOYEETOTAL"), -288.0, places=2)
        # health ee 5% (2026) -> -100.00
        self.assertAlmostEqual(line("HEALTH"), -100.0, places=2)
        # TAXBASE = 2000 - 188 - 100 = 1712.00
        self.assertAlmostEqual(line("TAXBASE"), 1712.0, places=2)
        # tax = 19% × (1712 − 497.23 NČZD) = 19% × 1214.77 = -230.81
        self.assertAlmostEqual(line("INCOMETAX"), -230.81, places=2)
        # child bonus: 2 × €100 = 200 (< 36% of 1712 cap; no taper) -> +200.00
        self.assertAlmostEqual(line("CHILD_BONUS"), 200.0, places=2)
        # net = 2000 − 288 − 230.81 + 200 = 1681.19
        self.assertAlmostEqual(line("NET"), 1681.19, places=2)
        # employer health 11% -> +220.00
        self.assertAlmostEqual(line("HEALTHEMPLOYER"), 220.0, places=2)

    def test_2025_payslip(self):
        """2025: health ee 4%, NČZD 479.48 (dated params differ from 2026)."""
        p = self._make_payslip(
            self.contract, self.employee, date(2025, 6, 1), date(2025, 6, 30)
        )
        line = p.get_salary_line_total

        self.assertAlmostEqual(line("GROSS"), 2000.0, places=2)
        # health ee 4% (2025) -> -80.00 (proves the dated health rate)
        self.assertAlmostEqual(line("HEALTH"), -80.0, places=2)
        # TAXBASE = 2000 - 188 - 80 = 1732.00
        self.assertAlmostEqual(line("TAXBASE"), 1732.0, places=2)
        # tax = 19% × (1732 − 479.48 NČZD) = 19% × 1252.52 = -237.98
        self.assertAlmostEqual(line("INCOMETAX"), -237.98, places=2)
        self.assertAlmostEqual(line("CHILD_BONUS"), 200.0, places=2)
        # net = 2000 − 268 − 237.98 + 200 = 1694.02
        self.assertAlmostEqual(line("NET"), 1694.02, places=2)

    def test_nczd_gating_and_bonus_gating(self):
        """No signed declaration -> no NČZD, no child bonus -> higher tax."""
        p = self._make_payslip(
            self.contract_nodecl,
            self.employee_nodecl,
            date(2026, 6, 1),
            date(2026, 6, 30),
        )
        line = p.get_salary_line_total

        self.assertAlmostEqual(line("TAXBASE"), 1712.0, places=2)
        # No NČZD: tax = 19% × 1712 = -325.28
        self.assertAlmostEqual(line("INCOMETAX"), -325.28, places=2)
        # No declaration => no child bonus even if children were set
        self.assertAlmostEqual(line("CHILD_BONUS"), 0.0, places=2)
        # net = 2000 − 288 − 325.28 = 1386.72
        self.assertAlmostEqual(line("NET"), 1386.72, places=2)

    def test_ztp_halved_health(self):
        """ZŤP employee: health ee halved to 2.5% (2026)."""
        self.contract.l10n_sk_ztp = True
        p = self._make_payslip(
            self.contract, self.employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        self.contract.l10n_sk_ztp = False
        # 2.5% of 2000 -> -50.00
        self.assertAlmostEqual(p.get_salary_line_total("HEALTH"), -50.0, places=2)

    # ---- Feature: Health OOP (odvodová odpočítateľná položka) --------------
    def _make_low_earner(self, **vals):
        """A €500 earner, on a HALF-TIME calendar.

        €500 a month is below the Slovak minimum wage for a full-time job, so
        a full-time fixture would be an unlawful contract — and
        ``l10n_sk_hr_payroll_surcharges``, where installed, correctly tops it
        up and shifts every figure below. Half time makes the same €500 gross
        a lawful wage without touching any of the OOP arithmetic, which is
        computed on the monthly gross and not on hours.
        """
        calendar = self.env["resource.calendar"].create(
            {
                "name": "SK 20h/week",
                "company_id": self.company.id,
                "hours_per_day": 4.0,
                "attendance_ids": [
                    (0, 0, {
                        "name": day_name,
                        "dayofweek": str(day),
                        "hour_from": 8.0,
                        "hour_to": 12.0,
                        "day_period": "morning",
                    })
                    for day, day_name in enumerate(
                        ["Mon", "Tue", "Wed", "Thu", "Fri"]
                    )
                ],
            }
        )
        return self._make_contract(
            "Maly Zarobok", 500.0, date(2024, 1, 1), calendar, **vals
        )

    def test_health_oop_low_earner(self):
        """Health OOP for a €500 earner (2025): base reduced, employer intact."""
        contract, employee = self._make_low_earner(l10n_sk_health_oop_claim=True)
        p = self._make_payslip(
            contract, employee, date(2025, 6, 1), date(2025, 6, 30)
        )
        line = p.get_salary_line_total
        # OOP = 380 - 2*(500-380) = 140 -> health base = 500 - 140 = 360.
        # employee health 4% (2025) of 360 -> -14.40 (vs -20.00 without OOP)
        self.assertAlmostEqual(line("HEALTH"), -14.40, places=2)
        # employer health is charged on the FULL 500 -> +55.00 (not reduced)
        self.assertAlmostEqual(line("HEALTHEMPLOYER"), 55.0, places=2)
        # tax base subtracts the ACTUAL (reduced) health: 500 - 47 social - 14.40
        self.assertAlmostEqual(line("TAXBASE"), 438.60, places=2)

    def test_health_oop_off_matches_full_base(self):
        """Without the claim the €500 earner pays health on the full base."""
        contract, employee = self._make_low_earner(l10n_sk_health_oop_claim=False)
        p = self._make_payslip(
            contract, employee, date(2025, 6, 1), date(2025, 6, 30)
        )
        # 4% of the full 500 -> -20.00
        self.assertAlmostEqual(p.get_salary_line_total("HEALTH"), -20.0, places=2)

    # ---- Feature: Agreements (dohody) DoVP / DoPČ -------------------------
    def _make_dohodar(self, **vals):
        return self._make_contract(
            "Dohodar Peter", 1000.0, date(2024, 1, 1), self.calendar, **vals
        )

    def test_dovp_reduced_contributions(self):
        """DoVP (irregular income): no sickness/unemployment; only 7% social."""
        contract, employee = self._make_dohodar(l10n_sk_agreement_type="dovp")
        p = self._make_payslip(
            contract, employee, date(2025, 6, 1), date(2025, 6, 30)
        )
        line = p.get_salary_line_total
        # Skipped funds -> no line -> 0.0
        self.assertAlmostEqual(line("SICK"), 0.0, places=2)
        self.assertAlmostEqual(line("UNEMPLOYMENT"), 0.0, places=2)
        self.assertAlmostEqual(line("SHORTTIMEEMPLOYER"), 0.0, places=2)
        # Employee pays only pension 4% + disability 3% = 7% of 1000
        self.assertAlmostEqual(line("PENSION"), -40.0, places=2)
        self.assertAlmostEqual(line("DISABILITY"), -30.0, places=2)
        # Health still applies (regular dohodár), 4% (2025) -> -40.00
        self.assertAlmostEqual(line("HEALTH"), -40.0, places=2)
        # Employer pension 14%, reserve 4.75%, guarantee 0.25%, accident 0.8%
        self.assertAlmostEqual(line("PENSIONEMPLOYER"), 140.0, places=2)
        self.assertAlmostEqual(line("RESERVEFUNDEMPLOYER"), 47.5, places=2)

    def test_dovp_pension_oop(self):
        """DoVP with pension OOP: pension/disability base reduced by €200."""
        contract, employee = self._make_dohodar(
            l10n_sk_agreement_type="dovp", l10n_sk_agreement_oop=True
        )
        p = self._make_payslip(
            contract, employee, date(2025, 6, 1), date(2025, 6, 30)
        )
        line = p.get_salary_line_total
        # base = 1000 - 200 = 800 -> pension 4% -> -32.00, disability 3% -> -24.00
        self.assertAlmostEqual(line("PENSION"), -32.0, places=2)
        self.assertAlmostEqual(line("DISABILITY"), -24.0, places=2)
        # employer reserve fund on the reduced base 800 -> 4.75% -> +38.00
        self.assertAlmostEqual(line("RESERVEFUNDEMPLOYER"), 38.0, places=2)
        # informational OOP line shows the €200 applied
        self.assertAlmostEqual(line("OOP_PENSION"), 200.0, places=2)

    # ---- Agreement OOP on the ground of parental leave (from 2027) ---------
    def _make_parent_dohodar(self, **vals):
        values = dict(
            l10n_sk_agreement_type="dopc", l10n_sk_income_regular=True,
            l10n_sk_agreement_oop=True,
            l10n_sk_agreement_oop_reason="parental",
            l10n_sk_agreement_oop_notified=date(2026, 12, 15),
        )
        values.update(vals)
        contract, employee = self._make_dohodar(**values)
        contract.wage = 500.0
        return contract, employee

    def test_parental_oop_2027_matches_the_authority_example(self):
        """§ 227a zákona 461/2003 from 1. 1. 2027: a parent on leave claims
        the OOP on a DoPČ. Figures are the Sociálna poisťovňa's own example
        (base 500, regular income): sickness and unemployment on 500,
        old-age, disability and the reserve fund on 500 - 300 = 200."""
        contract, employee = self._make_parent_dohodar()
        p = self._make_payslip(
            contract, employee, date(2027, 1, 1), date(2027, 1, 31))
        for code, expected in (
            ("SICK", -7.0), ("PENSION", -8.0), ("DISABILITY", -6.0),
            ("UNEMPLOYMENT", -5.0), ("PENSIONEMPLOYER", 28.0),
            ("DISABILITYEMPLOYER", 6.0), ("RESERVEFUNDEMPLOYER", 9.5),
            ("OOP_PENSION", 300.0),
        ):
            with self.subTest(code=code):
                self.assertAlmostEqual(
                    p.get_salary_line_total(code), expected, places=2)

    def test_parental_oop_does_not_exist_before_2027(self):
        contract, employee = self._make_parent_dohodar()
        p = self._make_payslip(
            contract, employee, date(2026, 12, 1), date(2026, 12, 31))
        self.assertAlmostEqual(p.get_salary_line_total("PENSION"), -20.0, places=2)
        self.assertAlmostEqual(p.get_salary_line_total("OOP_PENSION"), 0.0, places=2)

    def test_parental_oop_late_notice_starts_the_following_month(self):
        """§ 227a ods. 3 písm. a): notified after the agreement began, the
        claim takes effect on the first day of the next month."""
        contract, employee = self._make_parent_dohodar(
            l10n_sk_agreement_oop_notified=date(2027, 2, 10))
        february = self._make_payslip(
            contract, employee, date(2027, 2, 1), date(2027, 2, 28))
        self.assertAlmostEqual(
            february.get_salary_line_total("PENSION"), -20.0, places=2)
        march = self._make_payslip(
            contract, employee, date(2027, 3, 1), date(2027, 3, 31))
        self.assertAlmostEqual(
            march.get_salary_line_total("PENSION"), -8.0, places=2)

    def test_parental_oop_notice_on_the_first_day_applies_at_once(self):
        contract, employee = self._make_parent_dohodar(
            l10n_sk_agreement_oop_notified=date(2027, 3, 15))
        contract.write({"contract_date_start": date(2027, 3, 15),
                        "date_version": date(2027, 3, 15)})
        self.assertTrue(
            contract.l10n_sk_agreement_oop_applies(date(2027, 3, 1)))

    def test_parental_oop_ends_with_the_month_the_leave_ends(self):
        """§ 227a ods. 4."""
        contract, employee = self._make_parent_dohodar(
            l10n_sk_agreement_oop_leave_end=date(2027, 4, 15))
        april = self._make_payslip(
            contract, employee, date(2027, 4, 1), date(2027, 4, 30))
        self.assertAlmostEqual(
            april.get_salary_line_total("PENSION"), -8.0, places=2)
        may = self._make_payslip(
            contract, employee, date(2027, 5, 1), date(2027, 5, 31))
        self.assertAlmostEqual(
            may.get_salary_line_total("PENSION"), -20.0, places=2)
        self.assertAlmostEqual(
            may.get_salary_line_total("OOP_PENSION"), 0.0, places=2)

    def test_parental_oop_needs_a_dovp_or_dopc_and_a_notice(self):
        with self.assertRaises(UserError):
            self._make_parent_dohodar(l10n_sk_agreement_type="dobps")
        with self.assertRaises(UserError):
            self._make_parent_dohodar(l10n_sk_agreement_oop_notified=False)

    def test_pensioner_oop_is_not_dated(self):
        """The existing claim keeps working with no notice date."""
        contract, _employee = self._make_dohodar(
            l10n_sk_agreement_type="dovp", l10n_sk_agreement_oop=True)
        self.assertEqual(
            contract.l10n_sk_agreement_oop_reason, "pension_student")
        self.assertTrue(
            contract.l10n_sk_agreement_oop_applies(date(2025, 6, 1)))
        contract.l10n_sk_agreement_oop = False
        self.assertFalse(
            contract.l10n_sk_agreement_oop_applies(date(2025, 6, 1)))

    def test_dated_pensioner_claim_follows_the_notice(self):
        """§ 227a ods. 3 písm. a) on any ground, once a notice date is kept;
        the 2027 floor belongs to the ground of leave only."""
        contract, _employee = self._make_dohodar(
            l10n_sk_agreement_type="dovp", l10n_sk_agreement_oop=True,
            l10n_sk_agreement_oop_notified=date(2025, 6, 10))
        self.assertFalse(
            contract.l10n_sk_agreement_oop_applies(date(2025, 6, 1)))
        self.assertTrue(
            contract.l10n_sk_agreement_oop_applies(date(2025, 7, 1)))

    def test_dopc_matches_standard_social(self):
        """DoPČ (regular income): full social set, unchanged from employment."""
        contract, employee = self._make_dohodar(l10n_sk_agreement_type="dopc")
        p = self._make_payslip(
            contract, employee, date(2025, 6, 1), date(2025, 6, 30)
        )
        line = p.get_salary_line_total
        # sickness + unemployment still charged (9.4% social of 1000)
        self.assertAlmostEqual(line("SICK"), -14.0, places=2)
        self.assertAlmostEqual(line("UNEMPLOYMENT"), -10.0, places=2)
        self.assertAlmostEqual(line("SOCIALEMPLOYEETOTAL"), -134.0, places=2)

    # ---- Feature: partial-month proration of the basic wage ----------------
    def _make_mon_fri_calendar(self):
        Att = self.env["resource.calendar.attendance"]
        calendar = self.env["resource.calendar"].create(
            {
                "name": "SK Mon-Fri 40h",
                "company_id": self.company.id,
                "hours_per_day": 8.0,
            }
        )
        atts = []
        for dow in range(5):  # Monday..Friday
            atts.append(
                Att.create(
                    {
                        "name": "Morning",
                        "dayofweek": str(dow),
                        "hour_from": 8.0,
                        "hour_to": 12.0,
                        "day_period": "morning",
                        "calendar_id": calendar.id,
                    }
                ).id
            )
            atts.append(
                Att.create(
                    {
                        "name": "Afternoon",
                        "dayofweek": str(dow),
                        "hour_from": 13.0,
                        "hour_to": 17.0,
                        "day_period": "afternoon",
                        "calendar_id": calendar.id,
                    }
                ).id
            )
        return calendar

    def test_basic_proration_half_month(self):
        """Mid-month hire prorates BASIC by worked / scheduled working days."""
        calendar = self._make_mon_fri_calendar()
        # Hired mid-month (16 June 2026), so ~half the working days are worked.
        contract, employee = self._make_contract(
            "Novy Zamestnanec", 2000.0, date(2026, 6, 16), calendar
        )
        p = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "Proration slip",
                    "employee_id": employee.id,
                    "contract_id": contract.id,
                    # The contract's own structure, so a dohoda fixture is paid
                    # through the structure that declares its form.
                    "struct_id": (contract.struct_id or self.structure).id,
                    "company_id": self.company.id,
                    "date_from": date(2026, 6, 1),
                    "date_to": date(2026, 6, 30),
                }
            )
        )
        # Populate worked-day lines (WORK100), clamped by the engine to the
        # 16 June contract start.
        wd = p.get_worked_day_lines(contract, date(2026, 6, 1), date(2026, 6, 30))
        p.worked_days_line_ids = [(0, 0, line) for line in wd]
        p.compute_sheet()

        worked = sum(
            line.number_of_days
            for line in p.worked_days_line_ids
            if line.code == "WORK100"
        )
        scheduled = p.l10n_sk_scheduled_days()
        self.assertGreater(worked, 0.0)
        self.assertGreater(scheduled, worked)  # partial month
        # BASIC prorated exactly; ~half the month (11 of 22 working days).
        self.assertAlmostEqual(
            p.get_salary_line_total("BASIC"), 2000.0 * worked / scheduled, places=2
        )
        self.assertAlmostEqual(p.get_salary_line_total("BASIC"), 1000.0, places=2)

    # ---- Feature: wage garnishment (exekučné zrážky) ----------------------
    def _make_plain_worker(self, wage, **vals):
        return self._make_contract(
            "Dlznik Pavol", wage, date(2024, 1, 1), self.calendar, **vals
        )

    def _payslip_with_inputs(self, contract, employee, date_from, date_to, inputs):
        p = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "Slip %s" % date_from,
                    "employee_id": employee.id,
                    "contract_id": contract.id,
                    # The contract's own structure, so a dohoda fixture is paid
                    # through the structure that declares its form.
                    "struct_id": (contract.struct_id or self.structure).id,
                    "company_id": self.company.id,
                    "date_from": date_from,
                    "date_to": date_to,
                }
            )
        )
        for code, amount in inputs:
            self.env["hr.payslip.input"].create(
                {
                    "payslip_id": p.id,
                    "contract_id": contract.id,
                    "name": code,
                    "code": code,
                    "amount": amount,
                    "sequence": 10,
                }
            )
        p.compute_sheet()
        return p

    # ---- Feature: a one-off bonus (odmena) ---------------------------------
    def test_bonus_is_wage_in_gross(self):
        """Two BONUS inputs make one line of their sum, named after the
        description typed on them; it is wage, so GROSS and the insurance
        follow it. Social 9.4 % and health 5 % of 1250 = 180.00."""
        contract, employee = self._make_plain_worker(1000.0)
        p = self._payslip_with_inputs(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30),
            [("BONUS", 200.0), ("BONUS", 50.0)],
        )
        line = p.get_salary_line_total
        bonus = p.line_ids.filtered(lambda l: l.code == "BONUS")
        self.assertEqual(len(bonus), 1)
        self.assertAlmostEqual(bonus.total, 250.0, places=2)
        self.assertAlmostEqual(line("GROSS"), 1250.0, places=2)
        self.assertAlmostEqual(line("TAXBASE"), 1070.0, places=2)

    def test_bonus_input_is_offered_and_names_the_line(self):
        """The payslip offers an empty BONUS input. Left empty it makes no
        line; filled, the line takes the description typed on it, or the
        name of the rule."""
        contract, employee = self._make_plain_worker(1000.0)
        offered = [
            i for i in self.env["hr.payslip"].new({
                "employee_id": employee.id, "struct_id": self.structure.id,
                "contract_id": contract.id,
            }).get_inputs(contract, date(2026, 6, 1), date(2026, 6, 30))
            if i["code"] == "BONUS"
        ]
        self.assertEqual([i["name"] for i in offered], ["Bonus"])
        empty = self._payslip_with_inputs(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30),
            [("BONUS", 0.0)],
        )
        self.assertFalse(empty.line_ids.filtered(lambda l: l.code == "BONUS"))
        p = self._payslip_with_inputs(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30), [])
        self.env["hr.payslip.input"].create({
            "payslip_id": p.id, "contract_id": contract.id,
            "name": "Vianočná odmena", "code": "BONUS", "amount": 300.0,
        })
        p.compute_sheet()
        self.assertEqual(
            p.line_ids.filtered(lambda l: l.code == "BONUS").name,
            "Vianočná odmena")

    def test_garnishment_ordinary(self):
        """Neprednostná exekúcia: 1/3 of the rounded net-wage remainder.

        Net wage (€1000 gross, no declaration, 2026) = 1000 − 144 − 162.64
        = 693.36. Non-seizable (140% ŽM, 0 dependants) = 397.78. Remainder
        295.58 → rounded down to divisible by three = 295.56 → 1/3 = 98.52.
        """
        contract, employee = self._make_plain_worker(1000.0)
        p = self._payslip_with_inputs(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            [("GARNISHMENT", 500.0)],
        )
        line = p.get_salary_line_total
        self.assertAlmostEqual(line("GARNISHMENT"), -98.52, places=2)
        # NET = net wage − garnishment = 693.36 − 98.52 = 594.84
        self.assertAlmostEqual(line("NET"), 594.84, places=2)

    def test_garnishment_priority_two_thirds(self):
        """Prednostná exekúcia (výživné/dane): 2/3 of the remainder.

        A priority creditor reaches deeper than an ordinary one: under
        § 2 ods. 2 NV 268/2006 the base that must be left to the debtor is
        100 % ŽM (284.13), not the ordinary 140 % (397.78). Remainder
        693.36 − 284.13 = 409.23, already divisible by three → 1/3 = 136.41
        → 2/3 = 272.82.
        """
        contract, employee = self._make_plain_worker(1000.0)
        p = self._payslip_with_inputs(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            [("GARNISHMENT_PRIORITY", 500.0)],
        )
        self.assertAlmostEqual(p.get_salary_line_total("GARNISHMENT"), -272.82, places=2)

    def test_garnishment_capped_by_debt(self):
        """The deduction never exceeds the outstanding debt."""
        contract, employee = self._make_plain_worker(1000.0)
        p = self._payslip_with_inputs(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            [("GARNISHMENT", 40.0)],
        )
        self.assertAlmostEqual(p.get_salary_line_total("GARNISHMENT"), -40.0, places=2)

    def test_garnishment_inactive_without_input(self):
        """No garnishment input -> no deduction line."""
        contract, employee = self._make_plain_worker(1000.0)
        p = self._make_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        self.assertAlmostEqual(p.get_salary_line_total("GARNISHMENT"), 0.0, places=2)

    def test_garnishment_dependents_raise_non_seizable(self):
        """Each dependant raises the non-seizable amount (25% of the basic)."""
        contract, employee = self._make_plain_worker(
            1000.0, l10n_sk_garnishment_dependents=1
        )
        p = self._payslip_with_inputs(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            [("GARNISHMENT", 500.0)],
        )
        # Non-seizable = 397.78 + ~99.44/99.45 = ~497.22/497.23. Remainder
        # ~196.13 → 1/3 ~= 65.37/65.38. The dependant raises protection, so
        # strictly less is seized than the 0-dependant case (−98.52).
        seized = p.get_salary_line_total("GARNISHMENT")
        self.assertGreater(seized, -98.52)  # less seized (more protected)
        self.assertLess(seized, -65.0)
        self.assertGreater(seized, -66.0)

    # ---- Feature: sickness compensation (náhrada príjmu pri PN) ------------
    def test_sickness_compensation_2026(self):
        """14 employer-paid days (2026): 3 × 25% + 11 × 55% of the DVZ."""
        contract, employee = self._make_plain_worker(1500.0)
        p = self._payslip_with_inputs(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            [("PN_DAYS", 14.0), ("PN_DVZ", 20.0)],
        )
        # 20 × (3 × 0.25 + 11 × 0.55) = 20 × 6.80 = 136.00
        self.assertAlmostEqual(p.get_salary_line_total("SICK_COMP"), 136.0, places=2)

    def test_sickness_compensation_day_cap(self):
        """Only the first 14 days (2026) are employer-paid, extra days ignored."""
        contract, employee = self._make_plain_worker(1500.0)
        p = self._payslip_with_inputs(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            [("PN_DAYS", 30.0), ("PN_DVZ", 20.0)],
        )
        # capped at 14 days -> same 136.00 (SP pays from day 15)
        self.assertAlmostEqual(p.get_salary_line_total("SICK_COMP"), 136.0, places=2)

    # ---- Feature: absence -> payroll + priemerný zárobok (average earnings) -
    # Mon-Fri 8h calendar; June 2026 & March 2026 both have 22 working days,
    # June 1 2026 is a Monday so June 8-12 is a full working week (5 days).
    def _abs_setup(self, wage=2000.0):
        calendar = self._make_mon_fri_calendar()
        contract, employee = self._make_contract(
            "Absenter Adam", wage, date(2024, 1, 1), calendar
        )
        return contract, employee, calendar

    def _worked_payslip(self, contract, employee, date_from, date_to, inputs=None):
        p = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "Slip %s" % date_from,
                    "employee_id": employee.id,
                    "contract_id": contract.id,
                    # The contract's own structure, so a dohoda fixture is paid
                    # through the structure that declares its form.
                    "struct_id": (contract.struct_id or self.structure).id,
                    "company_id": self.company.id,
                    "date_from": date_from,
                    "date_to": date_to,
                }
            )
        )
        wd = p.get_worked_day_lines(contract, date_from, date_to)
        p.worked_days_line_ids = [(0, 0, line) for line in wd]
        for code, amount in inputs or []:
            self.env["hr.payslip.input"].create(
                {
                    "payslip_id": p.id,
                    "contract_id": contract.id,
                    "name": code,
                    "code": code,
                    "amount": amount,
                    "sequence": 10,
                }
            )
        p.compute_sheet()
        return p

    def _make_leave(self, employee, xmlid, d_from, d_to):
        ltype = self.env.ref("l10n_sk_hr_payroll_oca." + xmlid)
        leave = (
            self.env["hr.leave"]
            .with_company(self.company)
            .create(
                {
                    "name": ltype.name,
                    "employee_id": employee.id,
                    "holiday_status_id": ltype.id,
                    "request_date_from": d_from,
                    "request_date_to": d_to,
                }
            )
        )
        leave.action_approve()
        return leave

    def _seed_prior_quarter(self, contract, employee, bonus=0.0):
        """A full worked March 2026 (Q1): GROSS 2000 over 176 worked hours.

        priemerný hodinový zárobok = 2000 / 176 = 11.3636 — which is also what
        the pravdepodobný-zárobok fallback produces for this contract, so a
        test that needs to prove the SEEDED quarter was used must pass a
        ``bonus`` to move the two apart.
        """
        # A higher wage for the seeded month only, restored afterwards: it
        # moves the counted gross without needing an input rule the base
        # structure does not have.
        original = contract.wage
        if bonus:
            contract.wage = original + bonus
        p = self._worked_payslip(
            contract, employee, date(2026, 3, 1), date(2026, 3, 31)
        )
        self.assertAlmostEqual(
            p.get_salary_line_total("GROSS"), original + bonus, places=2)
        # CONFIRM it. §134 counts the wage "zúčtovaná" in the determining
        # period, and compute_sheet leaves the payslip in the engine's
        # "verify" (Waiting) state — computed, not confirmed. A seed left
        # there is not a filed month and must not feed the average.
        #
        # Before restoring the wage, because action_payslip_done recomputes
        # the sheet: confirming after the restore would quietly recompute the
        # seed at the ORIGINAL wage and undo the whole point of the bonus.
        p.action_payslip_done()
        contract.wage = original
        hours = sum(
            l.number_of_hours
            for l in p.worked_days_line_ids
            if l.code == "WORK100"
        )
        self.assertAlmostEqual(hours, 176.0, places=2)
        return p

    def _check_average_source_with_approved_leave(self, positive):
        self.env["ir.config_parameter"].sudo().set_param(
            "payroll.leaves_positive", "1" if positive else False
        )
        contract, employee, _cal = self._abs_setup()
        self._make_leave(
            employee, "l10n_sk_leave_type_dovolenka", date(2026, 3, 9), date(2026, 3, 9)
        )
        source = self._worked_payslip(
            contract, employee, date(2026, 3, 1), date(2026, 3, 31)
        )
        source.action_payslip_done()
        self.assertEqual(source._l10n_sk_average_worked_time(), (21.0, 168.0))
        # 2 000 x 168 / 176 = 1 909.0909, a wage component, rounded up.
        self.assertAlmostEqual(
            source._l10n_sk_average_counted_wage(), 1909.10, places=2
        )
        target = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        # 1 909.10 / 168 = 11.36369
        self.assertAlmostEqual(
            target.l10n_sk_average_hourly_earnings(), 11.3637, places=4
        )

    def test_average_source_excludes_approved_negative_leave(self):
        self._check_average_source_with_approved_leave(False)

    def test_average_source_excludes_approved_positive_leave(self):
        self._check_average_source_with_approved_leave(True)

    def test_virtual_average_assessment_uses_confirmed_sources(self):
        contract, employee, _cal = self._abs_setup()
        source = self._seed_prior_quarter(contract, employee, bonus=400.0)
        preview = self.env["hr.payslip"].new(
            {
                "company_id": self.company.id,
                "employee_id": employee.id,
                "contract_id": contract.id,
                "struct_id": contract.struct_id.id,
                "date_from": date(2026, 6, 1),
                "date_to": date(2026, 6, 30),
            }
        )
        self.assertEqual(preview._l10n_sk_average_payslips(), source)
        self.assertAlmostEqual(
            preview.l10n_sk_average_hourly_earnings(), 13.6364, places=4
        )

    def test_average_hourly_earnings_from_prior_quarter(self):
        """PHZ comes from the SEEDED quarter, not the fallback.

        The seed is paid at 2400 rather than 2000, so the counted gross is
        2400 over 176 hours = 13.6364 — deliberately DIFFERENT from
        the pravdepodobný-zárobok fallback of 2000/176 = 11.3636. Without the
        bonus the two branches produce the same number and the test cannot
        tell them apart: it passed with the payslip-state filter set to
        "cancel", which selects nothing at all.
        """
        contract, employee, _cal = self._abs_setup()
        self._seed_prior_quarter(contract, employee, bonus=400.0)
        june = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "June",
                    "employee_id": employee.id,
                    "contract_id": contract.id,
                    # The contract's own structure, so a dohoda fixture is paid
                    # through the structure that declares its form.
                    "struct_id": (contract.struct_id or self.structure).id,
                    "company_id": self.company.id,
                    "date_from": date(2026, 6, 1),
                    "date_to": date(2026, 6, 30),
                }
            )
        )
        self.assertAlmostEqual(
            june.l10n_sk_average_hourly_earnings(), 13.6364, places=4
        )

    def test_unconfirmed_payslips_do_not_feed_the_average(self):
        """§134 counts the wage *zúčtovaná* in the determining period.

        compute_sheet leaves an OCA payslip in "verify" (Waiting) — computed
        but not confirmed. Until 2026-08-06 the search counted it, so a
        half-finished month moved every náhrada in the next quarter; the
        Czech side had always filtered on "done" alone. This is the guard: a
        seeded quarter left unconfirmed must fall back to the pravdepodobný
        zárobok, not be treated as a filed month.
        """
        contract, employee, _cal = self._abs_setup()
        original = contract.wage
        contract.wage = original + 400.0
        self._worked_payslip(
            contract, employee, date(2026, 3, 1), date(2026, 3, 31)
        )  # deliberately NOT confirmed
        contract.wage = original
        june = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        # The fallback (2000/176), not the unconfirmed seed (2400/176).
        self.assertAlmostEqual(
            june.l10n_sk_average_hourly_earnings(), 11.3636, places=4
        )

    def test_average_earnings_min_wage_floor(self):
        """No prior quarter + tiny wage -> probable earnings floored to min wage."""
        contract, employee, _cal = self._abs_setup(wage=100.0)
        june = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "June",
                    "employee_id": employee.id,
                    "contract_id": contract.id,
                    # The contract's own structure, so a dohoda fixture is paid
                    # through the structure that declares its form.
                    "struct_id": (contract.struct_id or self.structure).id,
                    "company_id": self.company.id,
                    "date_from": date(2026, 6, 1),
                    "date_to": date(2026, 6, 30),
                }
            )
        )
        # 100/176 = 0.568 < 5.259 (2026 min hourly) -> raised to 5.259
        self.assertAlmostEqual(
            june.l10n_sk_average_hourly_earnings(), 5.259, places=3
        )

    def test_holiday_nahrada_no_proration_cut(self):
        """5 dovolenka days: BASIC cut, náhrada at PHZ, GROSS made whole."""
        contract, employee, _cal = self._abs_setup()
        self._seed_prior_quarter(contract, employee)
        self._make_leave(
            employee,
            "l10n_sk_leave_type_dovolenka",
            date(2026, 6, 8),
            date(2026, 6, 12),
        )
        p = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        line = p.get_salary_line_total
        dov_days = sum(
            abs(l.number_of_days)
            for l in p.worked_days_line_ids
            if l.code == "DOVOLENKA"
        )
        self.assertAlmostEqual(dov_days, 5.0, places=2)
        # BASIC prorated: 2000 * 17/22 = 1545.4545, rounded up
        self.assertAlmostEqual(line("BASIC"), 1545.46, places=2)
        # náhrada = 40h * PHZ(11.3636, rounded to 4 dp per §134) = 454.544,
        # rounded up
        self.assertAlmostEqual(line("DOVOLENKA_NAHRADA"), 454.55, places=2)
        # GROSS made whole (no cut); each of the two components is rounded up
        self.assertAlmostEqual(line("GROSS"), 2000.01, places=2)

    def test_probable_holiday_earnings_use_reviewed_monthly_wage(self):
        contract, employee, _calendar = self._abs_setup()
        self._make_leave(employee, "l10n_sk_leave_type_dovolenka",
                         date(2026, 6, 8), date(2026, 6, 12))
        with patch.object(type(self.env["hr.payslip"]),
                          "_l10n_sk_monthly_cash_wage", return_value=2500):
            payslip = self._worked_payslip(
                contract, employee, date(2026, 6, 1), date(2026, 6, 30))
            self.assertAlmostEqual(payslip.l10n_sk_average_hourly_earnings(), 14.2045)
        self.assertEqual(contract.wage, 2000)
        self.assertAlmostEqual(payslip.get_salary_line_total("BASIC"), 1931.82, places=2)
        self.assertAlmostEqual(payslip.get_salary_line_total("DOVOLENKA_NAHRADA"), 568.18, places=2)
        self.assertAlmostEqual(payslip.get_salary_line_total("GROSS"), 2500, places=2)

    def test_reviewed_monthly_wage_keeps_actual_quarter_average(self):
        contract, employee, _calendar = self._abs_setup()
        self._seed_prior_quarter(contract, employee)
        self._make_leave(employee, "l10n_sk_leave_type_dovolenka",
                         date(2026, 6, 8), date(2026, 6, 12))
        with patch.object(type(self.env["hr.payslip"]),
                          "_l10n_sk_monthly_cash_wage", return_value=2500):
            payslip = self._worked_payslip(
                contract, employee, date(2026, 6, 1), date(2026, 6, 30))
            self.assertAlmostEqual(payslip.l10n_sk_average_hourly_earnings(), 11.3636)
        self.assertEqual(contract.wage, 2000)
        # 2 500 x 17 / 22 = 1 931.8182 and 40 h x 11.3636 = 454.544, each up.
        self.assertAlmostEqual(payslip.get_salary_line_total("BASIC"), 1931.82, places=2)
        self.assertAlmostEqual(payslip.get_salary_line_total("DOVOLENKA_NAHRADA"), 454.55, places=2)
        self.assertAlmostEqual(payslip.get_salary_line_total("GROSS"), 2386.37, places=2)

    def test_unpaid_leave_prorates_basic(self):
        """5 unpaid-leave days: BASIC prorated, no náhrada, GROSS follows."""
        contract, employee, _cal = self._abs_setup()
        self._make_leave(
            employee,
            "l10n_sk_leave_type_neplatene",
            date(2026, 6, 8),
            date(2026, 6, 12),
        )
        p = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        line = p.get_salary_line_total
        # 2 000 x 17 / 22 = 1 545.4545, rounded up
        self.assertAlmostEqual(line("BASIC"), 1545.46, places=2)
        self.assertAlmostEqual(line("DOVOLENKA_NAHRADA"), 0.0, places=2)
        # GROSS = prorated BASIC only (no náhrada)
        self.assertAlmostEqual(line("GROSS"), 1545.46, places=2)

    def test_pn_leave_drives_sick_comp(self):
        """3 PN working days from the leave drive SICK_COMP (3 x 25% of DVZ)."""
        contract, employee, _cal = self._abs_setup(wage=1500.0)
        self._make_leave(
            employee,
            "l10n_sk_leave_type_pn",
            date(2026, 6, 8),
            date(2026, 6, 10),
        )
        p = self._worked_payslip(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            inputs=[("PN_DVZ", 20.0)],
        )
        pn_days = sum(
            abs(l.number_of_days) for l in p.worked_days_line_ids if l.code == "PN"
        )
        self.assertAlmostEqual(pn_days, 3.0, places=2)
        # days 1-3 at 25%: 20 * 3 * 0.25 = 15.00
        self.assertAlmostEqual(p.get_salary_line_total("SICK_COMP"), 15.0, places=2)
        # BASIC prorated for the 3 absent days: 1500 * 19/22 = 1295.4545,
        # rounded up
        self.assertAlmostEqual(p.get_salary_line_total("BASIC"), 1295.46, places=2)

    # ---- Daily assessment base from the payslips (§ 8 zákona 462/2003) -----
    def _dvz_worker(self, months=5):
        """An employment from 1 January 2026 with confirmed monthly payslips."""
        contract, employee = self._make_contract(
            "DVZ Dana", 1500.0, date(2026, 1, 1), self._make_mon_fri_calendar())
        for month in range(1, months + 1):
            last = date(2026, month + 1, 1) - timedelta(days=1)
            self._worked_payslip(
                contract, employee, date(2026, month, 1), last,
            ).action_payslip_done()
        return contract, employee

    def _june_pn_slip(self, contract, employee, inputs=None):
        self._make_leave(
            employee, "l10n_sk_leave_type_pn", date(2026, 6, 8), date(2026, 6, 10))
        return self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30), inputs=inputs)

    def test_dvz_is_determined_from_the_decisive_period(self):
        """Insured since 1 January, sick on 8 June: January to May, 151 days.
        7500 / 151 = 49.6688 (cut); three days at 25 % = 37.2516 -> 37.26."""
        contract, employee = self._dvz_worker()
        slip = self._june_pn_slip(contract, employee)
        self.assertEqual(
            slip.l10n_sk_pn_determined_daily_base(date(2026, 6, 8)), 49.6688)
        self.assertAlmostEqual(
            slip.get_salary_line_total("SICK_COMP"), 37.26, places=2)

    def test_dvz_input_overrides_the_determined_base(self):
        contract, employee = self._dvz_worker()
        slip = self._june_pn_slip(contract, employee, inputs=[("PN_DVZ", 20.0)])
        self.assertAlmostEqual(
            slip.get_salary_line_total("SICK_COMP"), 15.0, places=2)

    def test_dvz_is_not_guessed_from_an_incomplete_history(self):
        """A month without a confirmed payslip: no base, and no sick pay
        without the typed-in one — as before."""
        contract, employee = self._dvz_worker(months=4)
        slip = self._june_pn_slip(contract, employee)
        self.assertFalse(slip.l10n_sk_pn_determined_daily_base(date(2026, 6, 8)))
        self.assertFalse(slip.l10n_sk_pn_base_determinable())
        self.assertAlmostEqual(
            slip.get_salary_line_total("SICK_COMP"), 0.0, places=2)

    def test_dvz_needs_one_whole_payslip_a_month(self):
        contract, employee = self._dvz_worker(months=4)
        self._worked_payslip(
            contract, employee, date(2026, 5, 1), date(2026, 5, 15),
        ).action_payslip_done()
        slip = self._june_pn_slip(contract, employee)
        self.assertFalse(slip.l10n_sk_pn_determined_daily_base(date(2026, 6, 8)))

    def test_dvz_excludes_an_earlier_incapacity(self):
        """§ 54 ods. 10 písm. a): the days of an earlier PN leave the period,
        and its month still counts with the base it had."""
        contract, employee = self._make_contract(
            "DVZ Eva", 1500.0, date(2026, 1, 1), self._make_mon_fri_calendar())
        self._make_leave(
            employee, "l10n_sk_leave_type_pn", date(2026, 2, 2), date(2026, 2, 6))
        total = 0.0
        for month in range(1, 6):
            last = date(2026, month + 1, 1) - timedelta(days=1)
            done = self._worked_payslip(
                contract, employee, date(2026, month, 1), last,
                inputs=[("PN_DVZ", 20.0)] if month == 2 else None)
            done.action_payslip_done()
            total += done.get_salary_line_total("GROSS")
        self.assertLess(total, 7500.0)
        slip = self._june_pn_slip(contract, employee)
        expected = int(total / (151 - 5) * 10000) / 10000.0
        self.assertAlmostEqual(
            slip.l10n_sk_pn_determined_daily_base(date(2026, 6, 8)),
            expected, places=4)

    def test_full_worked_month_unchanged_with_calendar(self):
        """Full Mon-Fri month, no leave: BASIC and GROSS stay the full wage."""
        contract, employee, _cal = self._abs_setup()
        p = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        self.assertAlmostEqual(p.get_salary_line_total("BASIC"), 2000.0, places=2)
        self.assertAlmostEqual(p.get_salary_line_total("GROSS"), 2000.0, places=2)

    # ---- Feature: annual tax reconciliation (ročné zúčtovanie dane) --------
    def test_rz_taper_nedoplatok_manual(self):
        """Hand-computed NČZD taper true-up -> nedoplatok (2025 figures).

        Annual base 30000 > 25 426,27 taper threshold, so NČZD na daňovníka
        = 12 110,36 − ¼×30000 = 4 610,36 (vs 5 753,79 full). Taxable
        25 389,64; tax 19% (< 48 441,43) = 4 824,03. With only 4000 withheld
        the settlement is 4000 − 4824,03 = −824,03 (nedoplatok).
        """
        rz = self.env["l10n.sk.tax.reconciliation"].create(
            {
                "employee_id": self.employee_nodecl.id,
                "company_id": self.company.id,
                "year": 2025,
                "gather_from_payslips": False,
                "annual_tax_base": 30000.0,
                "annual_advance_tax": 4000.0,
            }
        )
        self.assertAlmostEqual(rz.nczd_taxpayer, 4610.36, places=2)
        self.assertAlmostEqual(rz.taxable_base, 25389.64, places=2)
        self.assertAlmostEqual(rz.annual_tax, 4824.03, places=2)
        self.assertAlmostEqual(rz.result_amount, -824.03, places=2)
        self.assertEqual(rz.result_type, "nedoplatok")

    def test_rz_full_nczd_preplatok_manual(self):
        """Below the taper threshold: full NČZD 5 753,79, preplatok (2025)."""
        rz = self.env["l10n.sk.tax.reconciliation"].create(
            {
                "employee_id": self.employee_nodecl.id,
                "company_id": self.company.id,
                "year": 2025,
                "gather_from_payslips": False,
                "annual_tax_base": 20000.0,
                "annual_advance_tax": 3000.0,
            }
        )
        # NČZD 5 753,79 -> taxable 14 246,21 -> tax 19% = 2 706,78.
        self.assertAlmostEqual(rz.nczd_taxpayer, 5753.79, places=2)
        self.assertAlmostEqual(rz.annual_tax, 2706.78, places=2)
        # 3000 − 2706,78 = 293,22 preplatok
        self.assertAlmostEqual(rz.result_amount, 293.22, places=2)
        self.assertEqual(rz.result_type, "preplatok")

    # ---- § 11 ods. 6: a pension at 1 January reduces the taxpayer's NČZD ----
    def _rz_2025(self, **vals):
        values = {
            "employee_id": self.employee_nodecl.id,
            "company_id": self.company.id,
            "year": 2025,
            "gather_from_payslips": False,
            "annual_tax_base": 20000.0,
            "annual_advance_tax": 3000.0,
        }
        values.update(vals)
        return self.env["l10n.sk.tax.reconciliation"].create(values)

    def test_rz_pension_below_nczd_reduces_it(self):
        """A 3 000 pension leaves 5 753,79 − 3 000 = 2 753,79 of NČZD (2025)."""
        rz = self._rz_2025(pension_annual=3000.0)
        self.assertAlmostEqual(rz.nczd_taxpayer, 2753.79, places=2)
        # taxable 17 246,21 -> 19 % = 3 276,78
        self.assertAlmostEqual(rz.taxable_base, 17246.21, places=2)
        self.assertAlmostEqual(rz.annual_tax, 3276.78, places=2)

    def test_rz_pension_above_nczd_removes_it(self):
        """A pension higher than the NČZD removes it altogether (2025)."""
        rz = self._rz_2025(pension_annual=6000.0)
        self.assertAlmostEqual(rz.nczd_taxpayer, 0.0, places=2)
        self.assertAlmostEqual(rz.annual_tax, 3800.0, places=2)

    def test_rz_pension_reduces_the_tapered_nczd(self):
        """The pension comes off the amount after the § 11 ods. 2 taper."""
        rz = self._rz_2025(annual_tax_base=30000.0, pension_annual=3000.0)
        # tapered 4 610,36 − 3 000 = 1 610,36
        self.assertAlmostEqual(rz.nczd_taxpayer, 1610.36, places=2)

    def test_rz_pension_comes_from_the_version_on_1_january(self):
        """The RZD reads the version in force on 1 January, not a later one,
        and an amount corrected on the RZD is kept."""
        version = self.employee_nodecl.version_id
        version.write({"l10n_sk_tax_pensioner": True, "l10n_sk_nczd_pension_annual": 3000.0})
        self.employee_nodecl.create_version({
            "date_version": date(2025, 7, 1),
            "l10n_sk_nczd_pension_annual": 9000.0,
        })
        rz = self._rz_2025()
        self.assertAlmostEqual(rz.pension_annual, 3000.0, places=2)
        self.assertAlmostEqual(rz.nczd_taxpayer, 2753.79, places=2)
        rz.pension_annual = 1000.0
        rz.annual_advance_tax = 2900.0
        self.assertAlmostEqual(rz.pension_annual, 1000.0, places=2)
        self.assertAlmostEqual(rz.nczd_taxpayer, 4753.79, places=2)

    def test_rz_negative_pension_is_refused(self):
        with self.assertRaises(UserError):
            self._rz_2025(pension_annual=-6000.0)
        with self.assertRaises(UserError):
            self.employee_nodecl.version_id.l10n_sk_nczd_pension_annual = -1.0

    def test_rz_no_pension_keeps_the_full_nczd(self):
        rz = self._rz_2025()
        self.assertEqual(rz.pension_annual, 0.0)
        self.assertAlmostEqual(rz.nczd_taxpayer, 5753.79, places=2)

    def test_rz_dds_cap_and_spouse(self):
        """DDS is capped at 180; spouse NČZD adds to the total (2025)."""
        rz = self.env["l10n.sk.tax.reconciliation"].create(
            {
                "employee_id": self.employee_nodecl.id,
                "company_id": self.company.id,
                "year": 2025,
                "gather_from_payslips": False,
                "annual_tax_base": 20000.0,
                "annual_advance_tax": 3000.0,
                "dds_contributions": 500.0,  # capped to 180
                "nczd_spouse": 1000.0,
            }
        )
        # NČZD total = 5 753,79 + 1000 spouse + 180 DDS = 6 933,79
        self.assertAlmostEqual(rz.nczd_total, 6933.79, places=2)

    def test_rz_refunded_payslip_is_taken_back(self):
        """A refund is a confirmed copy with the same positive lines: the
        refunded month must leave the annual figures, not count twice."""
        slips = self.env["hr.payslip"]
        for month in range(1, 13):
            last = 28 if month == 2 else 30
            slips |= self._make_payslip(
                self.contract, self.employee,
                date(2026, month, 1), date(2026, month, last))
        for slip in slips:
            slip.action_payslip_done()
        # The engine's copy takes the active company: refund from the
        # payslip's own, as its user would.
        slips[2].with_company(self.company).refund_sheet()
        refund = slips[2].refunded_id
        self.assertEqual(refund.company_id, self.company)
        self.assertTrue(refund.credit_note)
        self.assertEqual(refund.state, "done")
        rz = self.env["l10n.sk.tax.reconciliation"].create({
            "employee_id": self.employee.id,
            "company_id": self.company.id,
            "year": 2026,
        })
        rz.action_compute()
        # 11 months: Σ TAXBASE = 11 × 1712 ; Σ child bonus = 11 × 200.
        self.assertAlmostEqual(rz.annual_tax_base, 18832.0, places=2)
        self.assertAlmostEqual(rz.annual_child_bonus_paid, 2200.0, places=2)
        advance = -sum(
            line.total for slip in slips - slips[2] for line in slip.line_ids
            if line.code in ("INCOMETAX", "INCOMETAX19", "INCOMETAX25"))
        self.assertGreater(advance, 0.0)
        self.assertAlmostEqual(rz.annual_advance_tax, advance, places=2)

    def test_rz_from_payslips_and_posting(self):
        """Seed 12 monthly payslips, gather, and post the settlement (2026)."""
        for month in range(1, 13):
            last = 28 if month == 2 else 30
            source = self._make_payslip(
                self.contract,
                self.employee,
                date(2026, month, 1),
                date(2026, month, last),
            )
            source.action_payslip_done()
        rz = self.env["l10n.sk.tax.reconciliation"].create(
            {
                "employee_id": self.employee.id,
                "company_id": self.company.id,
                "year": 2026,
            }
        )
        rz.action_compute()
        # Σ TAXBASE = 12 × 1712 = 20544 ; Σ child bonus = 12 × 200 = 2400.
        self.assertAlmostEqual(rz.annual_tax_base, 20544.0, places=2)
        self.assertAlmostEqual(rz.annual_child_bonus_paid, 2400.0, places=2)
        # Constant income -> annual computation trues up to ~0 (only rounding).
        self.assertLess(abs(rz.result_amount), 1.0)
        self.assertEqual(rz.state, "computed")

        # Post the settlement onto a February-2027 reconciliation payslip.
        settlement_slip = (
            self.env["hr.payslip"]
            .with_company(self.company)
            .create(
                {
                    "name": "RZ settlement",
                    "employee_id": self.employee.id,
                    "contract_id": self.contract.id,
                    "struct_id": self.structure.id,
                    "company_id": self.company.id,
                    "date_from": date(2027, 2, 1),
                    "date_to": date(2027, 2, 28),
                }
            )
        )
        # Force a non-trivial result to prove the line posts with the sign.
        rz.gather_from_payslips = False
        rz.annual_advance_tax = rz.annual_advance_tax + 50.0
        rz.settlement_payslip_id = settlement_slip.id
        rz.action_compute()
        rz.action_post_settlement()
        self.assertTrue(rz.settlement_line_posted)
        self.assertEqual(rz.state, "posted")
        self.assertAlmostEqual(
            settlement_slip.get_salary_line_total("ANNUAL_TAX_SETTLEMENT"),
            rz.result_amount,
            places=2,
        )

    def test_rz_no_settlement_on_plain_payslip(self):
        """A standard monthly payslip has no settlement line (input-driven)."""
        p = self._make_payslip(
            self.contract, self.employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        self.assertAlmostEqual(
            p.get_salary_line_total("ANNUAL_TAX_SETTLEMENT"), 0.0, places=2
        )
# -- Multi-company country scoping (config visible only per country) ---

    def test_country_scoping_config(self):
        """SK salary structure and leave types are country-scoped: a payroll
        user working in an SK company sees only SK (and country-global) config,
        never another country's, mirroring the accounting localization."""
        sk = self.env.ref("base.sk")
        cz = self.env.ref("base.cz")
        # Our shipped config carries SK and is company-global.
        self.assertEqual(self.structure.country_id, sk)
        self.assertFalse(self.structure.company_id)
        leave_sk = self.env.ref(
            "l10n_sk_hr_payroll_oca.l10n_sk_leave_type_dovolenka"
        )
        self.assertEqual(leave_sk.country_id, sk)
        self.assertFalse(leave_sk.company_id)
        # Foreign (CZ) config created inline to prove isolation.
        cz_struct = self.env["hr.payroll.structure"].create(
            {"name": "CZ Struct", "code": "CZX",
             "country_id": cz.id, "company_id": False}
        )
        cz_leave = self.env["hr.leave.type"].create(
            {"name": "CZ Leave", "country_id": cz.id, "company_id": False}
        )
        # A payroll user who works in the SK company only.
        gfield = "group_ids" if "group_ids" in self.env.user._fields else "groups_id"
        user = self.env["res.users"].create(
            {
                "name": "SK Scope User",
                "login": "sk_scope_user",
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
        self.assertNotIn(cz_struct, structs)
        leaves = self.env["hr.leave.type"].with_user(user).search([])
        self.assertIn(leave_sk, leaves)
        self.assertNotIn(cz_leave, leaves)
        # An explicit country-filtered search returns only SK config too.
        sk_only = self.env["hr.payroll.structure"].search(
            ["|", ("country_id", "=", False), ("country_id", "=", sk.id)]
        )
        self.assertIn(self.structure, sk_only)
        self.assertNotIn(cz_struct, sk_only)

    # ---- Feature: income regularity drives the fund set -------------------
    def test_dovp_with_regular_income_pays_the_full_set(self):
        """The fund set follows income regularity, not the agreement kind.

        A DoVP agreed as a regular monthly income is a zamestnanec s
        pravidelným príjmom and owes sickness and unemployment insurance like
        anyone else. Keying the fund set off the agreement TYPE — which this
        module did until now — under-charged every such worker.
        """
        contract, employee = self._make_dohodar(
            l10n_sk_agreement_type="dovp", l10n_sk_income_regular=True
        )
        p = self._make_payslip(
            contract, employee, date(2025, 6, 1), date(2025, 6, 30)
        )
        line = p.get_salary_line_total
        self.assertAlmostEqual(line("SICK"), -14.0, places=2)
        self.assertAlmostEqual(line("UNEMPLOYMENT"), -10.0, places=2)
        # § 128 ods. 1 písm. g): no short-time financing for a dohoda, so the
        # employer pays the full 1 % unemployment rate (§ 136 písm. b) bod 2).
        self.assertAlmostEqual(line("SHORTTIMEEMPLOYER"), 0.0, places=2)
        self.assertAlmostEqual(line("UNEMPLOYMENTEMPLOYER"), 10.0, places=2)

    def test_dopc_with_irregular_income_pays_the_reduced_set(self):
        """...and the converse: a DoPČ paid once on completion."""
        contract, employee = self._make_dohodar(
            l10n_sk_agreement_type="dopc", l10n_sk_income_regular=False
        )
        p = self._make_payslip(
            contract, employee, date(2025, 6, 1), date(2025, 6, 30)
        )
        line = p.get_salary_line_total
        self.assertAlmostEqual(line("SICK"), 0.0, places=2)
        self.assertAlmostEqual(line("UNEMPLOYMENT"), 0.0, places=2)
        self.assertAlmostEqual(line("PENSION"), -40.0, places=2)

    def test_regularity_defaults_from_the_agreement_kind(self):
        """Programmatic creation must get the usual treatment for its kind."""
        dovp, _e1 = self._make_dohodar(l10n_sk_agreement_type="dovp")
        dopc, _e2 = self._make_dohodar(l10n_sk_agreement_type="dopc")
        self.assertFalse(dovp.l10n_sk_income_regular)
        self.assertTrue(dopc.l10n_sk_income_regular)

    def test_employment_is_always_regular(self):
        contract, _employee = self._make_dohodar(l10n_sk_agreement_type="none")
        self.assertTrue(contract.l10n_sk_income_regular)

    # ------------------------------------------------------------------
    # § 142 — prekážky na strane ZAMESTNÁVATEĽA
    # ------------------------------------------------------------------
    def test_employer_obstacle_weather_is_paid_at_half(self):
        """§ 142 ods. 2: adverse weather is náhrada at 50 % of priemerný
        zárobok. Booked against the generic § 141 obstacle it would be paid in
        full — which is exactly what used to happen, overpaying by half."""
        contract, employee, _cal = self._abs_setup()
        self._seed_prior_quarter(contract, employee)
        self._make_leave(
            employee,
            "l10n_sk_leave_type_employer_pocasie",
            date(2026, 6, 8),
            date(2026, 6, 12),
        )
        p = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        line = p.get_salary_line_total
        # BASIC prorated for the 5 absent days exactly as for any other
        # absence: 1 545.4545, rounded up
        self.assertAlmostEqual(line("BASIC"), 1545.46, places=2)
        # 40 h x PHZ 11.3636 x 50 % = 227.272, rounded up, NOT the 454.55 a
        # full-rate obstacle would have paid.
        self.assertAlmostEqual(line("PREKAZKA_NAHRADA"), 227.28, places=2)

    def test_employer_obstacle_each_reason_has_its_own_rate(self):
        """All four § 142 reasons in one month, each at its own statutory
        percentage, summed by the one rule."""
        contract, employee, _cal = self._abs_setup()
        self._seed_prior_quarter(contract, employee)
        for xmlid, day in (
            ("l10n_sk_leave_type_employer_prestoj", 2),
            ("l10n_sk_leave_type_employer_pocasie", 9),
            ("l10n_sk_leave_type_employer_ine", 16),
            ("l10n_sk_leave_type_employer_vazne", 23),
        ):
            self._make_leave(employee, xmlid, date(2026, 6, day), date(2026, 6, day))
        p = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        line = p.get_salary_line_total
        # 8 h x 11.3636 x (100 % prestoj + 50 % weather + 100 % other
        # + 60 % serious operational reasons) = 281.81728. The four parts
        # are summed and rounded up once; rounded one by one (90.91 + 45.46
        # + 90.91 + 54.55) they would give 281.83.
        self.assertAlmostEqual(line("PREKAZKA_NAHRADA"), 281.82, places=2)
        # 4 absent days out of 22: 1 636.3636, rounded up
        self.assertAlmostEqual(line("BASIC"), 1636.37, places=2)

    def test_employer_obstacle_is_insurable_and_taxable(self):
        """Náhrada mzdy is regular wage income: it must reach GROSS, so it is
        assessed for contributions and tax like the holiday náhrada."""
        contract, employee, _cal = self._abs_setup()
        self._seed_prior_quarter(contract, employee)
        self._make_leave(
            employee,
            "l10n_sk_leave_type_employer_prestoj",
            date(2026, 6, 8),
            date(2026, 6, 12),
        )
        p = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        line = p.get_salary_line_total
        # 40 h x 11.3636 = 454.544, rounded up
        self.assertAlmostEqual(line("PREKAZKA_NAHRADA"), 454.55, places=2)
        # prestoj is the 100 % reason, so GROSS is made whole like a holiday:
        # 1 545.46 + 454.55
        self.assertAlmostEqual(line("GROSS"), 2000.01, places=2)

    def test_employer_obstacle_rates_are_data_not_code(self):
        """The percentages come from dated rule parameters: change one and the
        payslip follows, without touching a rule body."""
        contract, employee, _cal = self._abs_setup()
        self._seed_prior_quarter(contract, employee)
        param = self.env.ref(
            "l10n_sk_hr_payroll_oca.rule_parameter_prekazka_pocasie_pct"
        )
        self.env["hr.rule.parameter.value"].create(
            {
                "rule_parameter_id": param.id,
                "parameter_value": "80",
                "date_from": date(2026, 6, 1),
            }
        )
        self._make_leave(
            employee,
            "l10n_sk_leave_type_employer_pocasie",
            date(2026, 6, 8),
            date(2026, 6, 12),
        )
        p = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        # 40 h x 11.3636 x 80 % = 363.64
        self.assertAlmostEqual(p.get_salary_line_total("PREKAZKA_NAHRADA"),
                               363.64, places=2)

    # ------------------------------------------------------------------
    # § 166 — materská / rodičovská / otcovská
    # ------------------------------------------------------------------
    def test_family_leave_is_unpaid_by_the_employer(self):
        """Materské / rodičovský príspevok / otcovské are dávky of the Sociálna
        poisťovňa. The employer records the absence, prorates the wage down and
        pays nothing — no náhrada of any kind."""
        for xmlid, code in (
            ("l10n_sk_leave_type_materska", "MATERSKA"),
            ("l10n_sk_leave_type_rodicovska", "RODICOVSKA"),
            ("l10n_sk_leave_type_otcovska", "OTCOVSKA"),
        ):
            with self.subTest(code=code):
                contract, employee, _cal = self._abs_setup()
                self._make_leave(
                    employee, xmlid, date(2026, 6, 8), date(2026, 6, 12)
                )
                p = self._worked_payslip(
                    contract, employee, date(2026, 6, 1), date(2026, 6, 30)
                )
                hours = sum(
                    abs(w.number_of_hours)
                    for w in p.worked_days_line_ids
                    if w.code == code
                )
                self.assertEqual(hours, 40.0, "%s must keep its own line" % code)
                line = p.get_salary_line_total
                # BASIC prorated exactly like any other absence: 1 545.4545,
                # rounded up
                self.assertAlmostEqual(line("BASIC"), 1545.46, places=2)
                # ... and nothing paid back
                self.assertAlmostEqual(line("DOVOLENKA_NAHRADA"), 0.0, places=2)
                self.assertAlmostEqual(line("OBSTACLE_NAHRADA"), 0.0, places=2)
                self.assertAlmostEqual(line("PREKAZKA_NAHRADA"), 0.0, places=2)
                self.assertAlmostEqual(line("GROSS"), 1545.46, places=2)

    def test_family_leave_is_not_folded_into_ocr(self):
        """The SP filings must tell them apart — rodičovská drives a prerušenie
        poistenia — so they may not share OČR's code."""
        for xmlid, code in (
            ("l10n_sk_leave_type_materska", "MATERSKA"),
            ("l10n_sk_leave_type_rodicovska", "RODICOVSKA"),
            ("l10n_sk_leave_type_otcovska", "OTCOVSKA"),
        ):
            ltype = self.env.ref("l10n_sk_hr_payroll_oca." + xmlid)
            self.assertEqual(ltype.l10n_sk_payroll_code, code)
            self.assertFalse(ltype.requires_allocation)

    # ------------------------------------------------------------------
    # Further statutory absences riding existing payroll codes
    # ------------------------------------------------------------------
    def test_further_absences_use_the_right_bucket(self):
        """Each new type carries an EXISTING code, so the money is whatever
        that bucket already pays. The separate type is for recording."""
        for xmlid, code in (
            ("l10n_sk_leave_type_darovanie_krvi", "OBSTACLE"),
            ("l10n_sk_leave_type_vzdelavanie", "OBSTACLE"),
            ("l10n_sk_leave_type_vzdelavanie_unpaid", "NEPLATENE"),
            ("l10n_sk_leave_type_karantena", "PN"),
        ):
            with self.subTest(xmlid=xmlid):
                ltype = self.env.ref("l10n_sk_hr_payroll_oca." + xmlid)
                self.assertEqual(ltype.l10n_sk_payroll_code, code)
                self.assertFalse(ltype.requires_allocation)

    def test_blood_donation_is_paid_at_average_earnings(self):
        """§ 138 is a paid obstacle, so it must reach OBSTACLE_NAHRADA and
        leave GROSS whole — the same treatment as a doctor's visit."""
        contract, employee, _cal = self._abs_setup()
        self._seed_prior_quarter(contract, employee)
        self._make_leave(
            employee, "l10n_sk_leave_type_darovanie_krvi",
            date(2026, 6, 8), date(2026, 6, 12),
        )
        p = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        line = p.get_salary_line_total
        # 2 000 x 17 / 22 = 1 545.4545, rounded up
        self.assertAlmostEqual(line("BASIC"), 1545.46, places=2)
        # 40 h x PHZ 11.3636 = 454.544, rounded up
        self.assertAlmostEqual(line("OBSTACLE_NAHRADA"), 454.55, places=2)
        self.assertAlmostEqual(
            line("GROSS"), line("BASIC") + line("OBSTACLE_NAHRADA"), places=2)

    def test_unpaid_study_leave_pays_nothing(self):
        """§ 140 leaves paid study leave to the employer, so the unpaid
        variant must prorate the wage and add nothing back."""
        contract, employee, _cal = self._abs_setup()
        self._make_leave(
            employee, "l10n_sk_leave_type_vzdelavanie_unpaid",
            date(2026, 6, 8), date(2026, 6, 12),
        )
        p = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        line = p.get_salary_line_total
        # 2 000 x 17 / 22 = 1 545.4545, rounded up
        self.assertAlmostEqual(line("BASIC"), 1545.46, places=2)
        self.assertAlmostEqual(line("OBSTACLE_NAHRADA"), 0.0, places=2)
        self.assertAlmostEqual(line("GROSS"), line("BASIC"), places=2)

    def test_quarantine_is_paid_as_a_sickness(self):
        """Karanténa carries the PN code, so it drives the employer sick-pay
        náhrada exactly as a DPN does."""
        contract, employee, _cal = self._abs_setup()
        self._make_leave(
            employee, "l10n_sk_leave_type_karantena",
            date(2026, 6, 8), date(2026, 6, 12),
        )
        p = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30),
            inputs=[("PN_DVZ", 50.0)],
        )
        pn_days = sum(
            abs(w.number_of_days) for w in p.worked_days_line_ids
            if w.code == "PN"
        )
        self.assertAlmostEqual(pn_days, 5.0, places=2)
        self.assertGreater(p.get_salary_line_total("SICK_COMP"), 0.0)

    def test_general_interest_absences_ride_the_obstacle_bucket(self):
        """§§ 136-138 are paid at priemerný zárobok, so they carry OBSTACLE.
        The separate types exist because the legal reason differs and an
        employer has to record which it was."""
        for xmlid in ("l10n_sk_leave_type_verejna_funkcia",
                      "l10n_sk_leave_type_obcianska_povinnost",
                      "l10n_sk_leave_type_darovanie_krvi"):
            with self.subTest(xmlid=xmlid):
                ltype = self.env.ref("l10n_sk_hr_payroll_oca." + xmlid)
                self.assertEqual(ltype.l10n_sk_payroll_code, "OBSTACLE")
                self.assertFalse(ltype.requires_allocation)

    # ------------------------------------------------------------------
    # 2026-10-27 docs-findings fixes
    # ------------------------------------------------------------------
    def test_rz_2026_nczd_taper_is_a_third(self):
        """§ 11 ods. 2 písm. b) ZDP as of 1. 1. 2026: 51,6 × ŽM − ⅓ base.

        Base 40 000 > 26 083,13: NČZD = 14 661,11 − 40 000/3 = 1 327,78.
        The 2025 shape carried over (12 487,51 − ¼ base) gave 2 487,51.
        Taxable 38 672,22 × 19 % = 7 347,72.
        """
        rz = self.env["l10n.sk.tax.reconciliation"].create(
            {
                "employee_id": self.employee_nodecl.id,
                "company_id": self.company.id,
                "year": 2026,
                "gather_from_payslips": False,
                "annual_tax_base": 40000.0,
                "annual_advance_tax": 7000.0,
            }
        )
        self.assertAlmostEqual(rz.nczd_taxpayer, 1327.78, places=2)
        self.assertAlmostEqual(rz.annual_tax, 7347.72, places=2)
        self.assertAlmostEqual(rz.result_amount, -347.72, places=2)
        # ...and it reaches zero at 3 × 14 661,11 = 43 983,33.
        rz.annual_tax_base = 43983.33
        self.assertAlmostEqual(rz.nczd_taxpayer, 0.0, places=2)
        # 2025 keeps the quarter: 12 110,36 − 30 000/4 = 4 610,36.
        rz.write({"year": 2025, "annual_tax_base": 30000.0})
        self.assertAlmostEqual(rz.nczd_taxpayer, 4610.36, places=2)

    def test_2026_annual_bands_are_the_zm_multiples(self):
        """§ 15 písm. a) bod 1: 154,8× / 212,4× / 264× ŽM 284,13."""
        bands = self.env["hr.rule.parameter"]._get_parameter_value(
            "l10n_sk_income_tax_bands_annual", date(2026, 12, 31)
        )
        self.assertEqual(
            [c for _r, c in bands[:3]], [43983.32, 60349.21, 75010.32]
        )

    def test_child_bonus_taper_applies_per_child(self):
        """§ 33 ods. 11: the 1/10 reduction is taken from EACH child.

        2026, wage 3 500: TAXBASE = 3 500 − 329 − 175 = 2 996, monthly
        threshold 27 432 / 12 = 2 286, reduction 0,1 × 710 = 71 per child,
        so 2 × (100 − 71) = 58 — not 200 − 71 = 129.
        """
        contract, employee = self._make_contract(
            "Vysoky Prijem", 3500.0, date(2024, 1, 1), self.calendar,
            l10n_sk_tax_declaration_signed=True,
            l10n_sk_children_under_15=2,
        )
        p = self._make_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        self.assertAlmostEqual(p.get_salary_line_total("TAXBASE"), 2996.0, 2)
        self.assertAlmostEqual(p.get_salary_line_total("CHILD_BONUS"), 58.0, 2)

    def test_rz_child_bonus_taper_applies_per_child(self):
        """Annual: base 35 000, two children < 15 (2026).

        Reduction 0,1 × (35 000 − 27 432) = 756,80 per child:
        2 × (1 200 − 756,80) = 886,40 (once in total gave 1 643,20).
        """
        rz = self.env["l10n.sk.tax.reconciliation"].create(
            {
                "employee_id": self.employee.id,
                "company_id": self.company.id,
                "year": 2026,
                "gather_from_payslips": False,
                "annual_tax_base": 35000.0,
            }
        )
        self.assertAlmostEqual(rz.child_bonus_entitlement, 886.40, places=2)

    def test_dobps_student_owes_no_sickness_or_unemployment(self):
        """§ 4 ods. 1 písm. a) zákona 461/2003 excludes the DoBPŠ outright.

        Even with a regular monthly income the student is a zamestnanec for
        pension insurance only (§ 4 ods. 2 písm. b) bod 1).
        """
        contract, employee = self._make_dohodar(
            l10n_sk_agreement_type="dobps", l10n_sk_income_regular=True
        )
        p = self._make_payslip(
            contract, employee, date(2025, 6, 1), date(2025, 6, 30)
        )
        line = p.get_salary_line_total
        self.assertAlmostEqual(line("SICK"), 0.0, places=2)
        self.assertAlmostEqual(line("SICKEMPLOYER"), 0.0, places=2)
        self.assertAlmostEqual(line("UNEMPLOYMENT"), 0.0, places=2)
        self.assertAlmostEqual(line("UNEMPLOYMENTEMPLOYER"), 0.0, places=2)
        self.assertAlmostEqual(line("SHORTTIMEEMPLOYER"), 0.0, places=2)
        self.assertAlmostEqual(line("PENSION"), -40.0, places=2)

    def _tiny_part_timer(self, **vals):
        """€100 a month on two hours a week — below the životné minimum,
        yet above the pro-rated minimum wage (≈ 8,7 h × 5,259 €)."""
        calendar = self.env["resource.calendar"].create(
            {
                "name": "SK 2h/week",
                "company_id": self.company.id,
                "hours_per_day": 2.0,
                "attendance_ids": [
                    (0, 0, {
                        "name": "Mon",
                        "dayofweek": "0",
                        "hour_from": 8.0,
                        "hour_to": 10.0,
                        "day_period": "morning",
                    })
                ],
            }
        )
        return self._make_contract(
            "Minimalny Preddavok", 100.0, date(2024, 1, 1), calendar, **vals
        )

    def test_health_minimum_preddavok(self):
        """§ 16a zákona 580/2004 (2026, ŽM 284,13).

        Minimum = ⌊284,13 × 5 %⌋ + ⌊284,13 × 11 %⌋ = 14,20 + 31,25 = 45,45;
        actual 5,00 + 11,00 → top-up 29,45.
        """
        contract, employee = self._tiny_part_timer()
        p = self._make_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        self.assertAlmostEqual(p.get_salary_line_total("HEALTH"), -5.0, 2)
        self.assertAlmostEqual(
            p.get_salary_line_total("HEALTHDOPLATOK"), -29.45, 2)

    def test_health_minimum_preddavok_not_for_ztp(self):
        """§ 16a ods. 2 písm. c): every ZP day removes its share — a ZŤP
        employee for the whole month owes no minimum at all."""
        contract, employee = self._tiny_part_timer(l10n_sk_ztp=True)
        p = self._make_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        self.assertAlmostEqual(
            p.get_salary_line_total("HEALTHDOPLATOK"), 0.0, 2)

    def test_health_minimum_preddavok_reduced_by_pn_days(self):
        """§ 16a ods. 2 + § 11 ods. 7: PN days are poistenec-štátu days.

        10 of 30 calendar days: 45,45 × 20/30 = 30,30 − 16,00 = 14,30.
        """
        contract, employee = self._tiny_part_timer()
        p = self._payslip_with_inputs(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30),
            [("PN_DAYS", 10.0)],
        )
        self.assertAlmostEqual(
            p.get_salary_line_total("HEALTHDOPLATOK"), -14.30, 2)

    # ------------------------------------------------------------------
    # Pension status (zákon 461/2003 § 4 ods. 1 písm. b), § 19, § 128)
    # ------------------------------------------------------------------
    def test_oop_2027_uses_300_and_preserves_2026(self):
        """z.461/2003 §138a: OOP300 from2027; historical2026 remains200."""
        contract, employee = self._make_dohodar(
            l10n_sk_agreement_type="dopc", l10n_sk_income_regular=True,
            l10n_sk_pension_type="old_age", l10n_sk_agreement_oop=True,
            l10n_sk_health_exempt=True,
        )
        contract.wage = 250.0
        future = self._make_payslip(
            contract, employee, date(2027, 1, 1), date(2027, 1, 31))
        self.assertEqual(future.rule_parameter("l10n_sk_dohoda_oop"), 300)
        for code in ("PENSION", "PENSIONEMPLOYER", "RESERVEFUNDEMPLOYER"):
            self.assertAlmostEqual(future.get_salary_line_total(code), 0.0, places=2)

        historical = self._make_payslip(
            contract, employee, date(2026, 12, 1), date(2026, 12, 31))
        self.assertEqual(historical.rule_parameter("l10n_sk_dohoda_oop"), 200)
        for code, expected in (("PENSION", -2), ("PENSIONEMPLOYER", 7),
                               ("RESERVEFUNDEMPLOYER", 2.37)):
            self.assertAlmostEqual(historical.get_salary_line_total(code), expected, places=2)

    def test_old_age_pensioner_on_dopc_is_pension_insured_only(self):
        """§ 4 ods. 1 písm. b): no sickness, no unemployment, regular income
        or not; § 128 ods. 3: no disability premium either side."""
        contract, employee = self._make_dohodar(
            l10n_sk_agreement_type="dopc", l10n_sk_income_regular=True,
            l10n_sk_pension_type="old_age",
        )
        p = self._make_payslip(contract, employee, date(2025, 6, 1), date(2025, 6, 30))
        line = p.get_salary_line_total
        for code in ("SICK", "SICKEMPLOYER", "UNEMPLOYMENT",
                     "UNEMPLOYMENTEMPLOYER", "SHORTTIMEEMPLOYER",
                     "DISABILITY", "DISABILITYEMPLOYER"):
            self.assertAlmostEqual(line(code), 0.0, places=2, msg=code)
        self.assertAlmostEqual(line("PENSION"), -40.0, places=2)
        self.assertAlmostEqual(line("PENSIONEMPLOYER"), 140.0, places=2)
        self.assertAlmostEqual(line("RESERVEFUNDEMPLOYER"), 47.5, places=2)

    def test_disability_pensioner_on_dopc_still_pays_disability(self):
        """An invalidný pensioner is out of sickness and unemployment on a
        dohoda (§ 4 ods. 1 písm. b) bod 3) but § 128 ods. 3 does not spare
        the disability premium."""
        contract, employee = self._make_dohodar(
            l10n_sk_agreement_type="dopc", l10n_sk_income_regular=True,
            l10n_sk_pension_type="disability",
        )
        p = self._make_payslip(contract, employee, date(2025, 6, 1), date(2025, 6, 30))
        line = p.get_salary_line_total
        self.assertAlmostEqual(line("SICK"), 0.0, places=2)
        self.assertAlmostEqual(line("UNEMPLOYMENT"), 0.0, places=2)
        self.assertAlmostEqual(line("DISABILITY"), -30.0, places=2)
        self.assertAlmostEqual(line("DISABILITYEMPLOYER"), 30.0, places=2)

    def test_old_age_pensioner_in_employment(self):
        """A pracovný pomer stays sickness-insured; § 19 ods. 3 písm. b)
        removes unemployment and § 128 ods. 3 the disability premium; the
        short-time financing is owed for every pracovný pomer (§ 128 ods. 1
        písm. g))."""
        contract, employee = self._make_dohodar(
            l10n_sk_agreement_type="none", l10n_sk_pension_type="old_age",
        )
        p = self._make_payslip(contract, employee, date(2025, 6, 1), date(2025, 6, 30))
        line = p.get_salary_line_total
        self.assertAlmostEqual(line("SICK"), -14.0, places=2)
        self.assertAlmostEqual(line("UNEMPLOYMENT"), 0.0, places=2)
        self.assertAlmostEqual(line("UNEMPLOYMENTEMPLOYER"), 0.0, places=2)
        self.assertAlmostEqual(line("DISABILITY"), 0.0, places=2)
        self.assertAlmostEqual(line("SHORTTIMEEMPLOYER"), 5.0, places=2)

    # ------------------------------------------------------------------
    # Minimum hourly wage on a dohoda (§ 119 ods. 1 + § 223 ods. 2 ZP)
    # ------------------------------------------------------------------
    def test_agreement_below_minimum_hourly_wage_warns(self):
        contract, _employee = self._make_dohodar(
            l10n_sk_agreement_type="dopc", l10n_sk_hourly_wage=4.50,
            contract_date_end=date(2026, 6, 30),
        )
        self.assertIn("5.259", contract.l10n_sk_agreement_wage_warning or "")
        contract.l10n_sk_hourly_wage = 5.30
        self.assertFalse(contract.l10n_sk_agreement_wage_warning)

    def test_employment_is_not_measured_against_the_hourly_minimum(self):
        """§ 120 minimum wage claims cover a pracovný pomer (surcharges)."""
        contract, _employee = self._make_dohodar(
            l10n_sk_agreement_type="none", l10n_sk_hourly_wage=4.50,
            contract_date_end=date(2026, 6, 30),
        )
        self.assertFalse(contract.l10n_sk_agreement_wage_warning)

    # ------------------------------------------------------------------
    # Unique keys (Odoo 19 ignored the _sql_constraints that held them)
    # ------------------------------------------------------------------
    def test_rule_parameter_code_is_unique(self):
        Param = self.env["hr.rule.parameter"]
        Param.create({"name": "Dup A", "code": "l10n_sk_test_dup"})
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), \
                self.env.cr.savepoint():
            Param.create({"name": "Dup B", "code": "l10n_sk_test_dup"})

    def test_one_tax_reconciliation_per_employee_and_year(self):
        vals = {
            "employee_id": self.employee.id,
            "company_id": self.company.id,
            "year": 2025,
            "gather_from_payslips": False,
        }
        Rz = self.env["l10n.sk.tax.reconciliation"]
        Rz.create(vals)
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), \
                self.env.cr.savepoint():
            Rz.create(vals)

    # ------------------------------------------------------------------
    # Screens
    # ------------------------------------------------------------------
    def test_slovak_fields_are_on_the_employee_form(self):
        """They used to be on contract TEMPLATES only."""
        arch = self.env["hr.employee"].get_views([(False, "form")])["views"]["form"]["arch"]
        for name in ("l10n_sk_agreement_type", "l10n_sk_hourly_wage",
                     "l10n_sk_pension_type", "l10n_sk_tax_declaration_signed"):
            self.assertIn('name="%s"' % name, arch)

    def test_rule_parameters_have_a_menu(self):
        menu = self.env.ref("l10n_cssk_hr_rule_parameter_oca.hr_rule_parameter_menu")
        self.assertEqual(menu.action.res_model, "hr.rule.parameter")
        arch = self.env["hr.rule.parameter"].get_views([(False, "form")])["views"]["form"]["arch"]
        self.assertIn('name="parameter_value_ids"', arch)

    # -- § 138 ods. 13: part-month employee cap ----------------------------

    def test_employee_cap_prorated_for_part_month_hire(self):
        """Hired on the 16th of a 30-day month: half the ods. 9 cap."""
        contract, employee = self._make_contract(
            "Part-month high earner", 20000.0, date(2026, 11, 16), self.calendar
        )
        self.assertEqual(
            contract.l10n_sk_employee_social_cap(16764.0, date(2026, 11, 1)), 8382.0
        )
        self.assertEqual(
            contract.l10n_sk_employee_social_cap(16764.0, date(2026, 12, 1)), 16764.0
        )
        contract.contract_date_end = date(2026, 12, 10)
        self.assertEqual(
            contract.l10n_sk_employee_social_cap(16764.0, date(2026, 12, 1)), 5407.70
        )

    def test_part_month_cap_reaches_the_employee_premium(self):
        contract, employee = self._make_contract(
            "Part-month premium", 20000.0, date(2026, 11, 16), self.calendar
        )
        p = self._make_payslip(contract, employee, date(2026, 11, 1), date(2026, 11, 30))
        self.assertGreater(p.get_salary_line_total("GROSS"), 8382.0)
        # 1.4 % of the halved cap, floored to the cent.
        self.assertAlmostEqual(p.get_salary_line_total("SICK"), -117.34, places=2)

    def test_daily_cap_rounding_reaches_the_actual_disability_premium(self):
        contract, employee = self._make_contract(
            "Daily rounded premium", 50000.0, date(2026, 1, 16), self.calendar
        )
        slip = self._make_payslip(contract, employee, date(2026, 1, 1), date(2026, 1, 31))
        self.assertGreater(slip.get_salary_line_total("GROSS"), 16764)
        # § 138(13): floor(16764 / 31, 2) x 16 = 8652.32.
        # Employee disability: floor(8652.32 x 3%, 2) = 259.56.
        self.assertAlmostEqual(slip.get_salary_line_total("DISABILITY"), -259.56, places=2)
        self.assertAlmostEqual(slip.get_salary_line_total("DISABILITYEMPLOYER"), 502.92, places=2)

    def test_sick_pay_counts_calendar_days(self):
        """Fourteen calendar days span two weekends and still pay 3 + 11 days."""
        contract, employee, _cal = self._abs_setup(wage=1500.0)
        self._make_leave(
            employee, "l10n_sk_leave_type_pn", date(2026, 6, 8), date(2026, 6, 21)
        )
        p = self._worked_payslip(
            contract, employee, date(2026, 6, 1), date(2026, 6, 30),
            inputs=[("PN_DVZ", 60.0)],
        )
        self.assertAlmostEqual(p.get_salary_line_total("SICK_COMP"), 408.0, places=2)

    def test_health_allowance_reduced_for_a_part_month(self):
        """§ 16 ods. 18: half the month employed halves the allowance."""
        contract, employee = self._make_contract(
            "Part-month allowance", 400.0, date(2026, 11, 16), self.calendar,
            l10n_sk_health_oop_claim=True,
        )
        p = self._make_payslip(contract, employee, date(2026, 11, 1), date(2026, 11, 30))
        # Allowance at 400: 380 - 2 x 20 = 340; halved 170; base 230; 5 %.
        self.assertAlmostEqual(p.get_salary_line_total("HEALTH"), -11.5, places=2)

    def _monthly_pension_profile(self, **values):
        facts = {
            "l10n_sk_pension_type": "old_age", "l10n_sk_tax_declaration_signed": True,
            "l10n_sk_tax_pensioner": True,
        }
        facts.update(values)
        return self._make_contract("January tax profile", 500, date(2024, 1, 1), self.calendar, **facts)

    def test_monthly_january_small_pension_excludes_allowance(self):
        """FS FAQ 7: a small annual pension leaves a difference for RZD only."""
        version, employee = self._monthly_pension_profile(l10n_sk_nczd_pension_annual=3600)
        slip = self._make_payslip(version, employee, date(2026, 6, 1), date(2026, 6, 30))
        self.assertEqual(slip.l10n_sk_monthly_nczd(version), 0)
        # Gross 500 - social 27 - health 25 = 448; monthly tax 19% = 85.12.
        self.assertAlmostEqual(slip.get_salary_line_total("INCOMETAX"), -85.12, 2)

    def test_monthly_midyear_pension_preserves_allowance(self):
        """FS FAQ 3: May award preserves June-December monthly NČZD."""
        original, employee = self._monthly_pension_profile(l10n_sk_pension_type=False, l10n_sk_tax_pensioner=False)
        employee.create_version({"date_version": date(2026, 5, 1), "l10n_sk_pension_type": "old_age",
                                 "l10n_sk_tax_pensioner": True})
        version = employee._get_version(date(2026, 6, 1))
        slip = self._make_payslip(version, employee, date(2026, 6, 1), date(2026, 6, 30))
        self.assertEqual(slip.l10n_sk_monthly_nczd(version), 497.23)
        self.assertEqual(slip.get_salary_line_total("INCOMETAX"), 0)

    def test_monthly_contradictory_january_pension_has_plain_error(self):
        version, employee = self._monthly_pension_profile(l10n_sk_tax_pensioner=False)
        with self.assertRaisesRegex(UserError, '^The 1 January version indicates a pension'):
            self._make_payslip(version, employee, date(2026, 6, 1), date(2026, 6, 30))

    def test_monthly_may_award_rolls_year_without_mutating_december(self):
        original, employee = self._monthly_pension_profile(l10n_sk_pension_type=False, l10n_sk_tax_pensioner=False)
        employee.create_version({"date_version": date(2026, 5, 1), "l10n_sk_pension_type": "old_age",
                                 "l10n_sk_tax_pensioner": True})
        may = employee._get_version(date(2026, 12, 1))
        december = self._make_payslip(may, employee, date(2026, 12, 1), date(2026, 12, 31))
        january = self._make_payslip(may, employee, date(2027, 1, 1), date(2027, 1, 31))
        self.assertEqual(january.l10n_sk_monthly_nczd(may), 0)
        december.compute_sheet()
        self.assertEqual(december.l10n_sk_monthly_nczd(may), 497.23)
        self.assertFalse(original.l10n_sk_tax_pensioner)

    def test_monthly_disability_does_not_imply_tax_pension(self):
        version, employee = self._monthly_pension_profile(
            l10n_sk_pension_type="disability", l10n_sk_tax_pensioner=False)
        slip = self._make_payslip(version, employee, date(2026, 6, 1), date(2026, 6, 30))
        self.assertEqual(slip.get_salary_line_total("INCOMETAX"), 0)

    def test_monthly_foreign_tax_pension_independent_of_insurance_type(self):
        version, employee = self._monthly_pension_profile(l10n_sk_pension_type=False)
        slip = self._make_payslip(version, employee, date(2026, 6, 1), date(2026, 6, 30))
        self.assertEqual(slip.l10n_sk_monthly_nczd(version), 0)
        self.assertLess(slip.get_salary_line_total("INCOMETAX"), -70)

    def test_monthly_unsigned_checkbox_no_allowance_even_unknown(self):
        version, employee = self._monthly_pension_profile(
            l10n_sk_tax_pensioner=False, l10n_sk_tax_declaration_signed=False)
        slip = self._make_payslip(version, employee, date(2026, 6, 1), date(2026, 6, 30))
        self.assertEqual(slip.l10n_sk_monthly_nczd(version), 0)

    def test_monthly_cross_employee_version_is_rejected(self):
        version, employee = self._monthly_pension_profile()
        slip = self._make_payslip(version, employee, date(2026, 6, 1), date(2026, 6, 30))
        with self.assertRaises(UserError):
            slip.l10n_sk_monthly_nczd(self.contract)

    def test_monthly_annual_pension_amount_requires_tax_flag(self):
        with self.assertRaisesRegex(UserError, 'yearly pension amount requires'):
            self._monthly_pension_profile(l10n_sk_tax_pensioner=False,
                l10n_sk_pension_type=False, l10n_sk_nczd_pension_annual=3600)

    def test_rzd_flag_without_yearly_amount_is_refused(self):
        version, employee = self._monthly_pension_profile()
        rz = self.env['l10n.sk.tax.reconciliation'].create({
            'employee_id': employee.id, 'company_id': self.company.id, 'year': 2026,
            'gather_from_payslips': False, 'annual_tax_base': 20000})
        with self.assertRaisesRegex(UserError, 'Reconcile the 1 January tax pension flag'):
            rz.action_compute()

    def test_rzd_amount_without_january_flag_is_refused(self):
        version, employee = self._monthly_pension_profile(l10n_sk_tax_pensioner=False, l10n_sk_pension_type=False)
        rz = self.env['l10n.sk.tax.reconciliation'].create({
            'employee_id': employee.id, 'company_id': self.company.id, 'year': 2026,
            'gather_from_payslips': False, 'annual_tax_base': 20000, 'pension_annual': 3000})
        with self.assertRaisesRegex(UserError, 'Reconcile the 1 January tax pension flag'):
            rz.action_compute()

    def test_rzd_consistent_small_pension_keeps_annual_difference(self):
        version, employee = self._monthly_pension_profile(l10n_sk_nczd_pension_annual=3000)
        rz = self.env['l10n.sk.tax.reconciliation'].create({
            'employee_id': employee.id, 'company_id': self.company.id, 'year': 2026,
            'gather_from_payslips': False, 'annual_tax_base': 20000})
        rz.action_compute()
        self.assertAlmostEqual(rz.nczd_taxpayer, 2966.73)

    def test_retroactive_january_award_changes_monthly_eligibility(self):
        version, employee = self._monthly_pension_profile(l10n_sk_tax_pensioner=False, l10n_sk_pension_type=False)
        slip = self._make_payslip(version, employee, date(2026, 6, 1), date(2026, 6, 30))
        self.assertEqual(slip.l10n_sk_monthly_nczd(version), 497.23)
        version.write({'l10n_sk_tax_pensioner': True})
        slip.compute_sheet()
        self.assertEqual(slip.l10n_sk_monthly_nczd(version), 0)

    def test_monthly_future_version_cannot_establish_january_pension(self):
        version, employee = self._monthly_pension_profile()
        version.date_version = date(2026, 5, 1)
        with self.assertRaisesRegex(UserError, 'version effective at 1 January'):
            self._make_payslip(version, employee, date(2026, 6, 1), date(2026, 6, 30))

    def _midyear_hire(self, pension=True):
        return self._make_contract('May hire with declared January status', 500,
            date(2026, 5, 1), self.calendar, l10n_sk_tax_declaration_signed=True,
            l10n_sk_tax_pensioner=pension, l10n_sk_pension_type='old_age' if pension else False,
            l10n_sk_nczd_pension_annual=3000 if pension else 0)

    def test_midyear_hire_already_pensioner_is_paid_without_allowance(self):
        version, employee = self._midyear_hire()
        slip = self._make_payslip(version, employee, date(2026, 6, 1), date(2026, 6, 30))
        self.assertEqual(slip.l10n_sk_monthly_nczd(version), 0)
        self.assertAlmostEqual(slip.get_salary_line_total('INCOMETAX'), -85.12, 2)
        self.assertEqual(version.date_version, date(2026, 5, 1))
        self.assertEqual(len(employee.version_ids), 1)

    def test_midyear_hire_rzd_uses_declared_january_status(self):
        version, employee = self._midyear_hire()
        rz = self.env['l10n.sk.tax.reconciliation'].create({
            'employee_id': employee.id, 'company_id': self.company.id, 'year': 2026,
            'gather_from_payslips': False, 'annual_tax_base': 20000})
        rz.action_compute()
        self.assertAlmostEqual(rz.nczd_taxpayer, 2966.73)
        self.assertEqual(version.date_version, date(2026, 5, 1))

    def test_midyear_hire_later_award_preserves_first_declared_status(self):
        first, employee = self._midyear_hire(pension=False)
        employee.create_version({'date_version': date(2026, 8, 1),
            'l10n_sk_pension_type': 'old_age', 'l10n_sk_tax_pensioner': True})
        later = employee._get_version(date(2026, 9, 1))
        slip = self._make_payslip(later, employee, date(2026, 9, 1), date(2026, 9, 30))
        self.assertEqual(slip.l10n_sk_monthly_nczd(later), 497.23)
        rz = self.env['l10n.sk.tax.reconciliation'].create({
            'employee_id': employee.id, 'company_id': self.company.id, 'year': 2026,
            'gather_from_payslips': False, 'annual_tax_base': 20000})
        rz.action_compute()
        self.assertAlmostEqual(rz.nczd_taxpayer, 5966.73)
        january = self._make_payslip(later, employee, date(2027, 1, 1), date(2027, 1, 31))
        self.assertEqual(january.l10n_sk_monthly_nczd(later), 0)
        slip.compute_sheet()
        self.assertFalse(first.l10n_sk_tax_pensioner)

    def test_rehire_reads_the_new_employment_not_the_ended_one(self):
        """A pensioner rehired in 2026 after an employment that ended in 2023."""
        old, employee = self._make_contract('Rehired pensioner', 500, date(2020, 1, 1),
            self.calendar, l10n_sk_tax_declaration_signed=True)
        old.contract_date_end = date(2023, 6, 30)
        employee.create_version({'date_version': date(2026, 5, 1),
            'contract_date_start': date(2026, 5, 1), 'contract_date_end': False,
            'l10n_sk_pension_type': 'old_age', 'l10n_sk_tax_pensioner': True,
            'l10n_sk_nczd_pension_annual': 3000})
        new = employee._get_version(date(2026, 6, 1))
        self.assertNotEqual(new, old)
        slip = self._make_payslip(new, employee, date(2026, 6, 1), date(2026, 6, 30))
        self.assertEqual(slip.l10n_sk_monthly_nczd(new), 0)
        rz = self.env['l10n.sk.tax.reconciliation'].create({
            'employee_id': employee.id, 'company_id': self.company.id, 'year': 2026,
            'gather_from_payslips': False, 'annual_tax_base': 20000})
        self.assertEqual(rz.pension_annual, 3000)
        rz.action_compute()
        self.assertAlmostEqual(rz.nczd_taxpayer, 2966.73)

    def test_midyear_hire_future_first_version_refused(self):
        version, employee = self._midyear_hire()
        with self.assertRaisesRegex(UserError, '^Record the employee'):
            self._make_payslip(version, employee, date(2026, 4, 1), date(2026, 4, 30))
        rz = self.env['l10n.sk.tax.reconciliation'].create({
            'employee_id': employee.id, 'company_id': self.company.id, 'year': 2025,
            'gather_from_payslips': False, 'annual_tax_base': 20000})
        with self.assertRaisesRegex(UserError, '^Record the employee'):
            rz.action_compute()

    def test_monthly_actual_slip_structure_runs_plain_precheck(self):
        version, employee = self._monthly_pension_profile(l10n_sk_tax_pensioner=False)
        version.struct_id = False
        with self.assertRaisesRegex(UserError, '^The 1 January version indicates a pension'):
            self._make_payslip(version, employee, date(2026, 6, 1), date(2026, 6, 30))

    def _average_short_day_fixture(self, days=21, daily_hours=4):
        calendar = self.env['resource.calendar'].create({'name': 'Average short working days',
            'company_id': self.company.id, 'tz': 'Europe/Bratislava',
            'attendance_ids': [(5, 0, 0)] + [(0, 0, {'name': str(day), 'dayofweek': str(day),
                'hour_from': 8, 'hour_to': 8+daily_hours, 'day_period': 'morning'}) for day in range(5)]})
        contract, employee = self._make_contract('Average part-time employee', 2400,
            date(2026, 1, 1), calendar)
        # March 3–31 has exactly 21 working days; March 4–31 has 20.
        source = self._worked_payslip(contract, employee, date(2026, 3, 24-days), date(2026, 3, 31))
        source.action_payslip_done()
        self.assertAlmostEqual(source.get_salary_line_total('GROSS'), 2400)
        worked = source.worked_days_line_ids.filtered(lambda line: line.code == 'WORK100')
        self.assertAlmostEqual(sum(worked.mapped('number_of_days')), days)
        self.assertAlmostEqual(sum(worked.mapped('number_of_hours')), days*daily_hours)
        contract.wage = 2000
        target = self._make_payslip(contract, employee, date(2026, 6, 1), date(2026, 6, 30))
        return source, target

    def test_average_21_short_days_uses_actual_wage_with_fewer_than_168_hours(self):
        source, target = self._average_short_day_fixture()
        self.assertAlmostEqual(target.l10n_sk_average_hourly_earnings(), 28.5714, places=4)

    def test_average_20_short_days_uses_probable_earnings(self):
        source, target = self._average_short_day_fixture(days=20)
        self.assertAlmostEqual(target.l10n_sk_average_hourly_earnings(),
            round(2000/target.l10n_sk_scheduled_hours(), 4), places=4)
        self.assertNotAlmostEqual(target.l10n_sk_average_hourly_earnings(), 30, places=4)

    def test_average_168_hours_counts_even_with_fewer_than_21_days(self):
        source, target = self._average_short_day_fixture(days=20, daily_hours=8.4)
        self.assertAlmostEqual(target.l10n_sk_average_hourly_earnings(), 14.2857, places=4)

    def test_average_other_company_history_is_excluded(self):
        source, target = self._average_short_day_fixture()
        other = self.env['res.company'].create({'name': 'Other average company'})
        self.env.user.company_ids |= other
        foreign = self.env['hr.payslip'].create({'name': 'Foreign-company average source',
            'company_id': other.id, 'employee_id': source.employee_id.id,
            'date_from': source.date_from, 'date_to': source.date_to, 'state': 'done'})
        rule = source.line_ids.filtered(lambda line: line.code == 'GROSS').salary_rule_id
        self.env['hr.payslip.line'].create({'name': 'Foreign gross', 'slip_id': foreign.id,
            'company_id': other.id, 'employee_id': source.employee_id.id, 'contract_id': source.contract_id.id,
            'salary_rule_id': rule.id, 'code': 'GROSS', 'category_id': rule.category_id.id,
            'amount': 99999, 'quantity': 1, 'rate': 100})
        self.assertNotIn(foreign, target._l10n_sk_average_payslips())
        self.assertAlmostEqual(target.l10n_sk_average_hourly_earnings(), 28.5714, places=4)

    def test_average_native_refund_cancels_wage_and_worked_time(self):
        source, target = self._average_short_day_fixture()
        contract = source.contract_id
        contract.wage = 2400
        refund = source.copy({'credit_note': True})
        refund.compute_sheet()
        refund.action_payslip_done()
        contract.wage = 2000
        self.assertAlmostEqual(refund.get_salary_line_total('GROSS'), 2400)
        self.assertAlmostEqual(target.l10n_sk_average_hourly_earnings(),
            round(2000/target.l10n_sk_scheduled_hours(), 4), places=4)
        # An actual replacement then supplies only its own wage and time.
        contract.wage = 2800
        replacement = source.copy({'credit_note': False})
        replacement.compute_sheet()
        replacement.action_payslip_done()
        contract.wage = 2000
        self.assertAlmostEqual(target.l10n_sk_average_hourly_earnings(), 33.3333, places=4)

    def test_average_rehire_does_not_reuse_previous_employment(self):
        source, target = self._average_short_day_fixture()
        source.contract_id.contract_date_end = date(2026, 3, 31)
        target.employee_id.create_version({'date_version': date(2026, 4, 1),
            'contract_date_start': date(2026, 4, 1), 'contract_date_end': False, 'wage': 2000})
        target.contract_id = target.employee_id._get_version(date(2026, 6, 1))
        self.assertNotIn(source, target._l10n_sk_average_payslips())
        self.assertAlmostEqual(target.l10n_sk_average_hourly_earnings(),
            round(2000/target.l10n_sk_scheduled_hours(), 4), places=4)

    def test_average_wage_version_change_preserves_same_employment(self):
        source, target = self._average_short_day_fixture()
        target.employee_id.create_version({'date_version': date(2026, 4, 1), 'wage': 1800})
        target.contract_id = target.employee_id._get_version(date(2026, 6, 1))
        self.assertIn(source, target._l10n_sk_average_payslips())
        self.assertAlmostEqual(target.l10n_sk_average_hourly_earnings(), 28.5714, places=4)

    def test_leave_starter_upgrade_preserves_approved_absence_and_configuration(self):
        checked_fields = ["date_from", "date_to", "state", "number_of_days"]
        for data_file, xmlid in (
                ("data/hr_leave_type_data.xml", "l10n_sk_leave_type_pn"),
                ("data/hr_leave_type_data.xml", "l10n_sk_leave_type_dovolenka"),
                ("data/hr_leave_options_data.xml", "l10n_sk_leave_type_obstacle_exam")):
            with self.subTest(leave_type=xmlid):
                _contract, employee, _calendar = self._abs_setup(wage=1500)
                leave_type = self.env.ref("l10n_sk_hr_payroll_oca.%s" % xmlid)
                if leave_type.requires_allocation:
                    self.env["hr.leave.allocation"].create({
                        "name": "Upgrade test", "holiday_status_id": leave_type.id,
                        "employee_id": employee.id, "number_of_days": 10,
                        "date_from": date(2026, 1, 1),
                    }).action_approve()
                leave = self._make_leave(
                    employee, xmlid, date(2026, 6, 5), date(2026, 6, 9)
                )
                original = leave.read(checked_fields)
                leave_type = leave.holiday_status_id.with_context(lang="en_US")
                leave_type.name = "Company reviewed absence type"
                convert_file(
                    self.env,
                    "l10n_sk_hr_payroll_oca",
                    data_file,
                    {},
                    mode="update",
                )
                self.env.flush_all()
                leave.invalidate_recordset()
                self.assertEqual(leave.read(checked_fields), original)
                self.assertEqual(leave_type.name, "Company reviewed absence type")

    def test_sickness_calendar_weekend_is_paid_for_five_calendar_days(self):
        contract, employee, _calendar = self._abs_setup(wage=1500)
        leave = self._make_leave(
            employee, "l10n_sk_leave_type_pn", date(2026, 6, 5), date(2026, 6, 9)
        )
        self.assertEqual(leave.state, "validate")
        self.assertEqual(leave.request_date_to, date(2026, 6, 9))
        slip = self._worked_payslip(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            inputs=[("PN_DVZ", 20)],
        )
        # Fri-Sun 3 x25%, Mon-Tue 2 x55%; calendar days, not three workdays.
        self.assertEqual(slip.get_salary_line_total("SICK_COMP"), 37)

    def test_sickness_calendar_employer_stops_at_employment_end(self):
        contract, employee, _calendar = self._abs_setup(wage=1500)
        contract.contract_date_end = date(2026, 6, 9)
        self._make_leave(
            employee, "l10n_sk_leave_type_pn", date(2026, 6, 5), date(2026, 6, 18)
        )
        slip = self._worked_payslip(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            inputs=[("PN_DVZ", 20)],
        )
        # Employer pays only June5-9. SP pays from the day after termination.
        self.assertEqual(slip.get_salary_line_total("SICK_COMP"), 37)

    def test_sickness_calendar_2025_claim_keeps_ten_day_limit_in_2026(self):
        contract, employee, _calendar = self._abs_setup(wage=1500)
        self._make_leave(
            employee, "l10n_sk_leave_type_pn", date(2025, 12, 30), date(2026, 1, 12)
        )
        slip = self._worked_payslip(
            contract,
            employee,
            date(2026, 1, 1),
            date(2026, 1, 31),
            inputs=[("PN_DVZ", 20)],
        )
        # January1 is day3; only January2-8 (days4-10) use the second rate.
        self.assertEqual(slip.get_salary_line_total("SICK_COMP"), 82)

    def test_sickness_calendar_2025_claim_keeps_its_daily_cap_and_rounds_up(self):
        contract, employee, _calendar = self._abs_setup(wage=1500)
        self._make_leave(
            employee, "l10n_sk_leave_type_pn", date(2025, 12, 30), date(2026, 1, 12)
        )
        slip = self._worked_payslip(
            contract,
            employee,
            date(2026, 1, 1),
            date(2026, 1, 31),
            inputs=[("PN_DVZ", 100)],
        )
        # 2025 cap 94.0273 x (one day 25% + seven days 55%) = 385.51193.
        # Section 10(2) requires upward rounding, hence 385.52.
        self.assertEqual(slip.get_salary_line_total("SICK_COMP"), 385.52)

    def test_sickness_calendar_zero_after_termination_does_not_use_manual_fallback(
        self,
    ):
        contract, employee, _calendar = self._abs_setup(wage=1500)
        contract.contract_date_end = date(2026, 6, 9)
        self._make_leave(
            employee, "l10n_sk_leave_type_pn", date(2026, 6, 10), date(2026, 6, 23)
        )
        slip = self._worked_payslip(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            inputs=[("PN_DVZ", 20), ("PN_DAYS", 14)],
        )
        self.assertEqual(slip.get_salary_line_total("SICK_COMP"), 0)

    def test_sickness_manual_compensation_uses_statutory_upward_rounding(self):
        contract, employee = self._make_plain_worker(1500)
        slip = self._payslip_with_inputs(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            [("PN_DAYS", 1), ("PN_DVZ", 20.00019)],
        )
        self.assertEqual(slip.get_salary_line_total("SICK_COMP"), 5.01)

    def test_sickness_calendar_month_boundary_does_not_restart_first_tier(self):
        contract, employee, _calendar = self._abs_setup(wage=1500)
        leave = self._make_leave(
            employee, "l10n_sk_leave_type_pn", date(2026, 6, 29), date(2026, 7, 12)
        )
        self.assertEqual(leave.state, "validate")
        june = self._worked_payslip(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            inputs=[("PN_DVZ", 20)],
        )
        july = self._worked_payslip(
            contract,
            employee,
            date(2026, 7, 1),
            date(2026, 7, 31),
            inputs=[("PN_DVZ", 20)],
        )
        self.assertEqual(june.get_salary_line_total("SICK_COMP"), 10)
        # July1 is day3; July2-12 are days4-14, including both weekends.
        self.assertEqual(july.get_salary_line_total("SICK_COMP"), 126)

    def test_sickness_calendar_uninsured_old_age_agreement_has_no_employer_pay(self):
        calendar = self._make_mon_fri_calendar()
        contract, employee = self._make_contract(
            "Synthetic uninsured pensioner",
            200,
            date(2024, 1, 1),
            calendar,
            l10n_sk_agreement_type="dopc",
            l10n_sk_income_regular=True,
            l10n_sk_pension_type="old_age",
        )
        leave = self._make_leave(
            employee, "l10n_sk_leave_type_pn", date(2026, 6, 5), date(2026, 6, 9)
        )
        self.assertEqual(leave.state, "validate")
        slip = self._worked_payslip(
            contract,
            employee,
            date(2026, 6, 1),
            date(2026, 6, 30),
            inputs=[("PN_DVZ", 20)],
        )
        self.assertEqual(slip.get_salary_line_total("SICK_COMP"), 0)

    def test_sickness_calendar_entitlement_matrix_uses_the_actual_salary_rule(self):
        cases = [
            ("none", True, False, 136),
            ("none", True, "old_age", 136),
            ("dopc", True, False, 136),
            ("dovp", True, False, 136),
            ("dopc", False, False, 0),
            ("dovp", False, False, 0),
            ("dobps", True, False, 0),
            ("dobps", False, False, 0),
        ]
        pensions = (
            "old_age",
            "early_old_age",
            "disability_over_70",
            "disability",
            "disability_at_age",
            "service_at_age",
            "disability_service",
        )
        cases += [
            (form, True, pension, 0)
            for form in ("dopc", "dovp")
            for pension in pensions
        ]
        calendar = self._make_mon_fri_calendar()
        calendar.attendance_ids.filtered(
            lambda row: row.day_period == "afternoon"
        ).unlink()
        calendar.attendance_ids.write({"hour_from": 8, "hour_to": 8.5})
        for form, regular, pension, expected in cases:
            with self.subTest(form=form, regular=regular, pension=pension):
                contract, employee = self._make_contract(
                    "Synthetic sickness entitlement",
                    200,
                    date(2024, 1, 1),
                    calendar,
                    l10n_sk_agreement_type=form,
                    l10n_sk_income_regular=regular,
                    l10n_sk_pension_type=pension,
                )
                leave = self._make_leave(
                    employee,
                    "l10n_sk_leave_type_pn",
                    date(2026, 6, 1),
                    date(2026, 6, 14),
                )
                self.assertEqual(leave.state, "validate")
                slip = self._worked_payslip(
                    contract,
                    employee,
                    date(2026, 6, 1),
                    date(2026, 6, 30),
                    inputs=[("PN_DVZ", 20)],
                )
                self.assertEqual(slip.get_salary_line_total("SICK_COMP"), expected)
                self.assertEqual(
                    slip.get_salary_line_total("GROSS"),
                    slip.get_salary_line_total("BASIC"),
                )

    def _tax_facts_profile(self, signed=True):
        version, employee = self._monthly_pension_profile(
            l10n_sk_pension_type=False,
            l10n_sk_tax_pensioner=False,
            l10n_sk_tax_declaration_signed=signed,
        )
        slip = self._make_payslip(
            version, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        return version, employee, slip

    def test_monthly_tax_facts_unsigned_avoids_january_lookup(self):
        version, employee, slip = self._tax_facts_profile(signed=False)
        with patch.object(
            type(employee),
            "_l10n_sk_january_tax_version",
            side_effect=AssertionError("Unsigned allowance must not need January"),
        ):
            facts = slip._l10n_sk_monthly_tax_facts(version)
            self.assertFalse(facts["signed"])
            self.assertIs(facts["january"], False)
            self.assertEqual(slip.l10n_sk_monthly_nczd(version), 0)

    def test_monthly_tax_facts_detached_scope_and_metadata(self):
        version, employee, slip = self._tax_facts_profile()
        fields = [
            "l10n_sk_tax_declaration_signed",
            "l10n_sk_tax_pensioner",
            "l10n_sk_pension_type",
            "l10n_sk_nczd_pension_annual",
            "write_date",
            "write_uid",
        ]
        before = deepcopy(version.read(fields))
        facts = slip._l10n_sk_monthly_tax_facts(version, include_january=True)
        self.assertEqual(
            {
                key: facts[key]
                for key in ("company", "employee", "version", "year", "as_of")
            },
            {
                "company": self.company.id,
                "employee": employee.id,
                "version": version.id,
                "year": 2026,
                "as_of": "2026-06-30",
            },
        )
        self.assertEqual(facts["january"]["version"], version.id)
        facts["signed"] = False
        facts["january"]["tax_pensioner"] = True
        version.invalidate_recordset()
        self.assertEqual(version.read(fields), before)
        self.assertEqual(slip.l10n_sk_monthly_nczd(version), 497.23)

    def test_monthly_tax_facts_uses_actual_january_version(self):
        original, employee, _slip = self._tax_facts_profile()
        employee.create_version(
            {
                "date_version": date(2026, 5, 1),
                "l10n_sk_pension_type": "old_age",
                "l10n_sk_tax_pensioner": True,
            }
        )
        current = employee._get_version(date(2026, 6, 1))
        slip = self._make_payslip(
            current, employee, date(2026, 6, 1), date(2026, 6, 30)
        )
        facts = slip._l10n_sk_monthly_tax_facts(current, include_january=True)
        self.assertEqual(facts["version"], current.id)
        self.assertEqual(facts["january"]["version"], original.id)
        self.assertFalse(facts["january"]["tax_pensioner"])
        self.assertFalse(facts["january"]["insurance_pension"])
        self.assertEqual(slip.l10n_sk_monthly_nczd(current), 497.23)

    def test_monthly_tax_facts_cooperative_reader_not_context(self):
        version, _employee, slip = self._tax_facts_profile()
        default = slip._l10n_sk_monthly_tax_facts(version)
        captured = []

        def reviewed(record, candidate, *, include_january=False):
            self.assertEqual(record, slip)
            self.assertEqual(candidate, version)
            captured.append(include_january)
            facts = deepcopy(default)
            if include_january:
                facts["january"] = {
                    "version": version.id,
                    "company": self.company.id,
                    "date": "2024-01-01",
                    "tax_pensioner": True,
                    "insurance_pension": "old_age",
                    "pension_annual": 3600.0,
                }
            return facts

        with patch.object(type(slip), "_l10n_sk_monthly_tax_facts", reviewed):
            self.assertEqual(slip.l10n_sk_monthly_nczd(version), 0)
        self.assertEqual(captured, [False, True])
        self.assertEqual(
            slip.with_context(
                l10n_sk_monthly_tax_facts={"signed": False}
            ).l10n_sk_monthly_nczd(version),
            497.23,
        )
        self.assertFalse(version.l10n_sk_tax_pensioner)

    def test_monthly_tax_facts_foreign_version_before_override(self):
        version, _employee, slip = self._tax_facts_profile()
        with self.assertRaises(UserError):
            slip._l10n_sk_monthly_tax_facts(self.contract)
        facts = slip._l10n_sk_monthly_tax_facts(version)
        with patch.object(
            type(slip), "_l10n_sk_monthly_tax_facts", return_value=facts
        ) as hook:
            with self.assertRaises(UserError):
                slip.l10n_sk_monthly_nczd(self.contract)
            hook.assert_not_called()

    def test_monthly_tax_facts_keeps_january_company_and_consistency_guards(self):
        version, _employee, slip = self._tax_facts_profile()
        default = slip._l10n_sk_monthly_tax_facts(version)
        cases = [
            ({"company": self.company.id + 1, "tax_pensioner": True,
              "insurance_pension": "old_age", "pension_annual": 3600},
             "Review the employee's 1 January pension version"),
            ({"company": self.company.id, "tax_pensioner": False,
              "insurance_pension": "old_age", "pension_annual": 0},
             "The 1 January version indicates a pension"),
            ({"company": self.company.id, "tax_pensioner": False,
              "insurance_pension": False, "pension_annual": 3600},
             "The 1 January version indicates a pension"),
        ]
        for january, error in cases:
            with self.subTest(january=january):
                def reviewed(record, candidate, *, include_january=False):
                    facts = deepcopy(default)
                    if include_january:
                        facts["january"] = dict(january)
                    return facts

                with patch.object(type(slip), "_l10n_sk_monthly_tax_facts", reviewed):
                    with self.assertRaisesRegex(UserError, error):
                        slip.l10n_sk_monthly_nczd(version)

    def test_monthly_income_tax_rule_delegates_once(self):
        slip = self._make_payslip(
            self.contract_nodecl, self.employee_nodecl,
            date(2026, 6, 1), date(2026, 6, 30),
        )
        with patch.object(
            type(slip), "_l10n_sk_monthly_income_tax", return_value=-123.456789,
        ) as calculate:
            slip.compute_sheet()
        calculate.assert_called_once()
        base, version = calculate.call_args.args
        self.assertEqual(base, slip.get_salary_line_total("TAXBASE"))
        self.assertEqual(version, self.contract_nodecl)
        self.assertEqual(slip.get_salary_line_total("INCOMETAX"), slip.company_id.currency_id.round(-123.456789))

    def test_monthly_income_tax_default_dated_band_boundaries(self):
        # Independent progressive sum over real dated parameters and native
        # allowance facts. Check whole-cent bases at every band and allowance.
        for version, employee in (
            (self.contract, self.employee),
            (self.contract_nodecl, self.employee_nodecl),
        ):
            for year in (2025, 2026, 2027):
                slip = self._make_payslip(
                    version, employee, date(year, 6, 1), date(year, 6, 30),
                )
                allowance = slip.l10n_sk_monthly_nczd(version)
                bands = slip.rule_parameter("l10n_sk_income_tax_bands")
                bases = [-100, 0, 0.01, allowance - 0.01, allowance, allowance + 0.01]
                for rate, ceiling in bands:
                    if ceiling < 1e9:
                        bases.extend(allowance + ceiling + delta
                                     for delta in (-0.01, 0, 0.01))
                before = [(line.id, line.code, line.total) for line in slip.line_ids]
                for base in bases:
                    with self.subTest(signed=version.l10n_sk_tax_declaration_signed,
                                      year=year, base=base):
                        taxable = max(0.0, base - allowance)
                        lower = [0.0] + [ceiling for rate, ceiling in bands[:-1]]
                        expected = -sum(
                            max(0.0, min(taxable, ceiling) - floor) * rate
                            for floor, (rate, ceiling) in zip(lower, bands)
                        )
                        self.assertAlmostEqual(
                            slip._l10n_sk_monthly_income_tax(base, version), expected, places=10,
                        )
                self.assertEqual(before, [
                    (line.id, line.code, line.total) for line in slip.line_ids
                ])

    def test_monthly_income_tax_rounds_taxable_wage_once(self):
        version = self.contract_nodecl
        slip = self._make_payslip(
            version, self.employee_nodecl, date(2026, 6, 1), date(2026, 6, 30),
        )
        currency = slip.company_id.currency_id
        with patch.object(
            type(slip), "_l10n_sk_monthly_taxable_wage_round",
            side_effect=currency.round,
        ) as rounding:
            tax = slip._l10n_sk_monthly_income_tax(0.015, version)
            rounding.assert_called_once_with(0.015)
            self.assertAlmostEqual(tax, -0.0038)
            rounding.reset_mock()

            # With the June 2026 bands, rounding each band would give 696.41.
            tax = slip._l10n_sk_monthly_income_tax(3665.34, version)
            rounding.assert_called_once_with(3665.34)
            self.assertAlmostEqual(tax, -696.4182)
            self.assertEqual(currency.round(tax), -696.42)

    def test_monthly_income_tax_aggregate_and_recompute(self):
        slip = self._make_payslip(
            self.contract, self.employee, date(2026, 6, 1), date(2026, 6, 30),
        )
        before = (slip.state, slip.line_ids.ids, self.contract.write_date)
        self.assertEqual(slip._l10n_sk_monthly_income_tax(400, self.contract), 0)
        full = slip._l10n_sk_monthly_income_tax(800, self.contract)
        self.assertAlmostEqual(full, -57.5263)
        self.assertNotEqual(full, 2 * slip._l10n_sk_monthly_income_tax(400, self.contract))
        self.assertEqual(slip._l10n_sk_monthly_income_tax(800, self.contract), full)
        self.assertEqual((slip.state, slip.line_ids.ids, self.contract.write_date), before)
        slip.compute_sheet()
        self.assertEqual(slip._l10n_sk_monthly_income_tax(800, self.contract), full)

    def test_monthly_income_tax_keeps_january_and_company_checks(self):
        version, employee = self._monthly_pension_profile(
            l10n_sk_tax_pensioner=False, l10n_sk_pension_type=False,
        )
        employee.create_version({
            "date_version": date(2026, 5, 1), "l10n_sk_pension_type": "old_age",
            "l10n_sk_tax_pensioner": True,
        })
        later = employee._get_version(date(2026, 12, 1))
        december = self._make_payslip(
            later, employee, date(2026, 12, 1), date(2026, 12, 31),
        )
        january = self._make_payslip(
            later, employee, date(2027, 1, 1), date(2027, 1, 31),
        )
        self.assertAlmostEqual(december._l10n_sk_monthly_income_tax(1000, later), -95.5263)
        self.assertAlmostEqual(january._l10n_sk_monthly_income_tax(1000, later), -190)
        self.assertAlmostEqual(december._l10n_sk_monthly_income_tax(1000, later), -95.5263)
        with self.assertRaisesRegex(UserError, "employee and company contract version"):
            december._l10n_sk_monthly_income_tax(1000, self.contract)
        other = self.env["res.company"].create({
            "name": "Other tax calculation company", "country_id": self.env.ref("base.sk").id,
        })
        self.env.user.company_ids |= other
        # Use the payslip company even when another company is active.
        self.assertEqual(
            december.with_company(other)._l10n_sk_monthly_income_tax(1000, later),
            december._l10n_sk_monthly_income_tax(1000, later),
        )
        version.write({"l10n_sk_pension_type": "old_age"})
        with self.assertRaisesRegex(UserError, "1 January version indicates a pension"):
            december._l10n_sk_monthly_income_tax(1000, later)

    def test_monthly_income_tax_credit_note_has_same_calculation(self):
        slip = self._make_payslip(
            self.contract_nodecl, self.employee_nodecl,
            date(2026, 6, 1), date(2026, 6, 30),
        )
        refund = slip.copy({"credit_note": True})
        refund.compute_sheet()
        self.assertEqual(refund.get_salary_line_total("INCOMETAX"),
                         slip.get_salary_line_total("INCOMETAX"))
        base = refund.get_salary_line_total("TAXBASE")
        self.assertEqual(
            refund._l10n_sk_monthly_income_tax(base, self.contract_nodecl),
            slip._l10n_sk_monthly_income_tax(base, self.contract_nodecl),
        )
        self.assertEqual(refund._l10n_sk_monthly_income_tax(-base, self.contract_nodecl), 0)
