# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Shared, engine-independent definition of what the Czech payslip must produce.

The Czech localisation exists in two engine flavours — ``l10n_cz_hr_payroll_oca``
on the OCA ``payroll`` engine and ``l10n_cz_hr_payroll_ee`` on Enterprise
``hr_payroll`` — and they are meant to be interchangeable. Each suite asserted
its own numbers in its own database, so a divergence introduced on one side
would surface as a wrong payslip rather than as a failing test.

The Slovak counterpart of this module has now caught three such divergences,
every one of them found by accident first and only afterwards covered:

  * the average-earnings fallback divided by a flat 174 hours on one engine and
    by the period's real schedule on the other — 1.1 % on every náhrada;
  * one engine counted DRAFT payslips in the determining period, the other did
    not;
  * the basic wage was prorated by DAY fractions on one engine and by HOURS on
    the other, so a náhrada stopped making gross whole on any calendar that is
    not the same length every day.

None of the three was exotic. All three sat outside what the scenarios happened
to touch. That is the lesson this file exists to apply to Czechia BEFORE the
same bugs are found in production: a harness proves what it exercises and
nothing else, so the scenarios must reach the seams, not just the happy path.

Deliberately free of Odoo imports: it is a specification, and it should be
readable (and diffable) without an Odoo install.

Canonical codes
---------------
The engines agree on the money but need not agree on how they present it, so
asserting raw rule codes would fail for cosmetic reasons and hide the real
question, which is whether the AMOUNTS agree. That mapping lives in
``l10n_cssk_payroll_declaration_base.rule_codes`` (shared with the declaration
modules), not here.
"""

from odoo.addons.l10n_cssk_payroll_declaration_base.rule_codes import (  # noqa: F401
    COUNTRY_CZ,
    ENGINE_EE,
    ENGINE_OCA,
    ENGINES,
    NOT_COMPARABLE,
    codes_for,
)

# ---------------------------------------------------------------------------
# Scenarios
# ---------------------------------------------------------------------------
#   requires  — module names that must be installed for the scenario to run.
#               A scenario whose modules are absent is skipped LOUDLY.
#   version   — values written onto the employee's hr.version.
#   leaves    — (leave-type record name, date_from, date_to). The record NAME is
#               shared between the two localisations; only the module prefix
#               differs, so the driver resolves it against whichever is present.
#   calendar_hours — dayofweek -> hours, to pin a week that is full-time
#               WITHOUT being the same length every day.
#   inputs    — (input code, amount) lines typed on the saved payslip.
#   seed_inputs — the same, on the payslip that seeds the average earnings.
#   seed      — False to skip that payslip.
#   expected  — canonical concept -> amount, in CZK, to 2 decimals.
#
# Every figure below is either asserted independently by both engine suites or
# hand-computed from the statute; nothing here is a value read back out of the
# implementation.

WAGE = 50000.0

# A plain worked March 2026 seeds the rozhodné období, so the průměrný výdělek
# is the real computed one rather than the probable-earnings fallback.
SEED_PERIOD = ((2026, 3, 1), (2026, 3, 31))
PERIOD = ((2026, 6, 1), (2026, 6, 30))

SCENARIOS = [
    {
        "key": "full_month",
        "doc": "A plain worked month on a declared tax status: no absence, so "
        "BASIC is the whole wage and GROSS follows it.",
        "requires": [],
        "wage": WAGE,
        "period": PERIOD,
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        "expected": {
            "BASIC": 50000.00,
            "GROSS": 50000.00,
        },
    },
    {
        "key": "employer_obstacle_prostoj",
        "doc": "§ 207 a) prostoj — náhrada at 80 % of průměrný výdělek, and "
        "BASIC prorated down for the absent hours. The rate is the point: "
        "recorded as the § 199 obstacle this was paid at 100 %.",
        "requires": [],
        "wage": WAGE,
        "period": PERIOD,
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [
            ("leave_type_cz_employer_prostoj", (2026, 6, 1), (2026, 6, 5)),
        ],
        # 176 scheduled June hours, 40 absent. PHV from the March seed =
        # 50000 / 176 = 284.0909. BASIC 50000 x 136/176 = 38636.36;
        # náhrada 40 x 284.0909 x 80 % = 9090.91.
        "expected": {
            "BASIC": 38636.36,
            "EMPLOYER_OBSTACLE": 9090.91,
            "GROSS": 47727.27,
        },
    },
    {
        "key": "employer_obstacle_uneven_calendar",
        "doc": "The § 208 100 % reason on a full-time week that is NOT the "
        "same length every day. A náhrada pays HOURS x průměrný hodinový "
        "výdělek, so a wage prorated by DAY fractions would stop making GROSS "
        "whole — the bug found on the Slovak side. Absent the LONG day.",
        "requires": [],
        "wage": WAGE,
        "period": PERIOD,
        "version": {"l10n_cz_tax_declaration": True},
        # Mon 6, Tue 10, Wed 8, Thu 8, Fri 8 = 40 h, 176 h in June 2026.
        "calendar_hours": {"0": 6.0, "1": 10.0, "2": 8.0, "3": 8.0, "4": 8.0},
        "leaves": [
            # Tuesday 9 June 2026 — the 10-hour day.
            ("leave_type_cz_employer_jine", (2026, 6, 9), (2026, 6, 9)),
        ],
        # BASIC 50000 x 166/176 = 47159.09; náhrada 10 x 284.0909 = 2840.91.
        # A 100 % reason must leave GROSS at exactly the full wage.
        "expected": {
            "BASIC": 47159.09,
            "EMPLOYER_OBSTACLE": 2840.91,
            "GROSS": 50000.00,
        },
    },
    {
        "key": "dpp_below_dpp_threshold",
        "doc": "A DPP paying 8 000 CZK in 2026: above the 4 500 DPČ rozhodný "
        "příjem but below the 12 000 DPP amount of § 7a odst. 1 zák. "
        "187/2006 Sb. Not insured at all, and without a declaration taxed by "
        "the 15 % srážková daň of § 6 odst. 4 písm. a) ZDP. Both engines once "
        "fell back to the DPČ threshold for a DPP not ticked as 'notified' — "
        "a distinction the law does not make.",
        "requires": [],
        "wage": 8000.0,
        "period": PERIOD,
        "version": {
            "l10n_cz_agreement_type": "dpp",
            "l10n_cz_tax_declaration": False,
        },
        # Four hours on Mondays: 8000 for 16 hours is well above the hourly
        # minimum wage, so the § 111 top-up of the surcharge bridges cannot
        # fire. On the full-time calendar this DPP would be paid 85 Kč an
        # hour and topped up to 134.40 - correctly.
        "calendar_hours": {"0": 4.0},
        "leaves": [],
        # No insurance, no advance; NET = 8000 - int(8000 x 15 %) = 6800.
        "expected": {
            "GROSS": 8000.00,
            "SOCIAL_EE_TOTAL": 0.00,
            "SOCIAL_ER_TOTAL": 0.00,
            "HEALTH_EE": 0.00,
            "HEALTH_ER": 0.00,
            "INCOME_TAX": 0.00,
            "NET": 6800.00,
        },
    },
    {
        "key": "dpp_without_declaration_2027",
        "doc": "The same DPP in June 2027. Act No. 360/2025 Sb. rewords § 6 "
        "odst. 4 ZDP: the income stays a separate base, but for the advance "
        "at the § 38h rate instead of the srážková daň, so the 15 % moves to "
        "INCOMETAX (base rounded up to whole hundreds, 8 000 already is) and "
        "the payslip marks the separate base the JMHZ reports apart.",
        "requires": [],
        "wage": 8000.0,
        "period": ((2027, 6, 1), (2027, 6, 30)),
        "version": {
            "l10n_cz_agreement_type": "dpp",
            "l10n_cz_tax_declaration": False,
        },
        "calendar_hours": {"0": 4.0},
        "leaves": [],
        "expected": {
            "GROSS": 8000.00,
            "SOCIAL_EE_TOTAL": 0.00,
            "HEALTH_EE": 0.00,
            "INCOME_TAX": -1200.00,
            "SEPARATE_TAX_BASE": 8000.00,
            "NET": 6800.00,
        },
    },
    {
        "key": "sick_beyond_fourteen_days",
        "doc": "A DPN lasting all June. § 192 odst. 1 ZP: the employer pays "
        "náhrada mzdy for the first 14 calendar days only (1-14 June, 80 h); "
        "the rest is nemocenské from ČSSZ. The náhrada is taxed (§ 6 ZDP) but "
        "not insured, and a whole month of DPN leaves no minimum health base "
        "(§ 3 odst. 9 písm. b) zák. 592/1992). Both engines once paid all 176 "
        "hours untaxed and charged a 3 024 Kč health top-up.",
        "requires": [],
        "wage": WAGE,
        "period": PERIOD,
        "version": {
            "l10n_cz_tax_declaration": False,
            "l10n_cz_avg_hourly_earnings": 200.0,
        },
        "leaves": [
            ("leave_type_cz_sick", (2026, 6, 1), (2026, 6, 30)),
        ],
        # PHV 200 -> reduced 180; 0.60 x 180 x 80 = 8640. Tax: 8640 -> 8700 x
        # 15 % = 1305. NET = 8640 - 1305.
        "expected": {
            "BASIC": 0.00,
            "GROSS": 0.00,
            "HEALTH_EE": 0.00,
            "HEALTH_ER": 0.00,
            "INCOME_TAX": -1305.00,
            "NET": 7335.00,
        },
    },
    {
        "key": "health_premium_rounding",
        "doc": "§ 2 odst. 2 zák. 592/1992: 13.5 % rounded UP per employee, "
        "and the employee's third (§ 9 odst. 2 zák. 48/1997) rounded up too. "
        "Both engines once booked 4.5 % and 9 % unrounded.",
        "requires": [],
        "wage": 30001.0,
        "period": PERIOD,
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        # 30001 x 13.5 % = 4050.135 -> 4051; ceil(4051 / 3) = 1351; 2700.
        "expected": {
            "GROSS": 30001.00,
            "HEALTH_EE": -1351.00,
            "HEALTH_ER": 2700.00,
        },
    },
    {
        "key": "bonus",
        "doc": "A one-off bonus is wage: on top of the basic wage, in gross, "
        "and from there in both insurances, the tax and the net pay.",
        "requires": [],
        "wage": WAGE,
        "period": PERIOD,
        "seed": False,
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        "inputs": [("BONUS", 10000.0)],
        # Social 60000 x 7.1 % and x 24.8 %; health 8100, a third of it the
        # employee's; tax 9000 less 2570.
        "expected": {
            "BASIC": 50000.00,
            "BONUS": 10000.00,
            "GROSS": 60000.00,
            "SOCIAL_EE_TOTAL": -4260.00,
            "SOCIAL_ER_TOTAL": 14880.00,
            "HEALTH_EE": -2700.00,
            "HEALTH_ER": 5400.00,
            "TAX_BASE": 60000.00,
            "INCOME_TAX": -9000.00,
            "NET": 46610.00,
        },
    },
    {
        "key": "two_bonuses",
        "doc": "Two bonuses on one payslip are added up, hellers kept.",
        "requires": [],
        "wage": WAGE,
        "period": PERIOD,
        "seed": False,
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        "inputs": [("BONUS", 4000.50), ("BONUS", 2000.0)],
        "expected": {
            "BONUS": 6000.50,
            "GROSS": 56000.50,
        },
    },
    {
        "key": "bonus_with_child_tax_bonus",
        "doc": "A bonus raises the tax, so the child benefit covers more tax "
        "and less of it is paid out as the child tax bonus.",
        "requires": [],
        "wage": 25000.0,
        "period": PERIOD,
        "seed": False,
        "version": {
            "l10n_cz_tax_declaration": True,
            "l10n_cz_children_t1": 1,
            "l10n_cz_children_t2": 1,
        },
        "leaves": [],
        "inputs": [("BONUS", 3000.0)],
        # Social 28000 x 7.1 % = 1988; health 3780, a third 1260; tax 4200 -
        # 2570 = 1630. Benefit 1267 + 1860 = 3127: 1630 off the tax, 1497
        # paid out (1947 without the bonus). 28000 - 1988 - 1260 + 1497.
        "expected": {
            "GROSS": 28000.00,
            "INCOME_TAX": -4200.00,
            "CHILD_BONUS": 1497.00,
            "NET": 26249.00,
        },
    },
    {
        "key": "bonus_beside_sickness",
        "doc": "The wage is reduced for the 40 hours of sickness, the bonus "
        "is not; the sickness compensation does not move with it.",
        "requires": [],
        "wage": WAGE,
        "period": PERIOD,
        "seed": False,
        "version": {
            "l10n_cz_tax_declaration": True,
            "l10n_cz_avg_hourly_earnings": 300.0,
        },
        "leaves": [
            ("leave_type_cz_sick", (2026, 6, 8), (2026, 6, 12)),
        ],
        "inputs": [("BONUS", 10000.0)],
        # BASIC 50000 x 136/176 = 38636.36. Sick pay, § 192 odst. 2 ZP: the
        # average of 300 reduced to 265.734, x 60 % x 40 h = 6377.62, up to
        # 6378.
        "expected": {
            "BASIC": 38636.36,
            "BONUS": 10000.00,
            "GROSS": 48636.36,
            "SICK_NAHRADA": 6378.00,
        },
    },
    {
        "key": "bonus_in_min_wage_comparison",
        "doc": "§ 111 odst. 1 ZP keeps overtime and the surcharges out of "
        "the wage compared with the minimum, not a bonus: it lowers the "
        "top-up.",
        "requires": ["l10n_cz_hr_payroll_surcharges"],
        "wage": 22400.0,
        "period": PERIOD,
        "seed": False,
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        "inputs": [("BONUS", 1000.0)],
        # 176 x 134.40 = 23654.40, less 22400 and 1000.
        "expected": {
            "MIN_WAGE_TOPUP": 254.40,
            "GROSS": 23654.40,
        },
    },
]

# ---------------------------------------------------------------------------
# Average earnings (§ 351 a nasl.)
# ---------------------------------------------------------------------------
# Asserted on ``l10n_cz_average_hourly_earnings()`` directly rather than on a
# payslip line, because a divergence in the DIVISOR moves every náhrada at once
# and would otherwise only show up wherever a scenario happens to book one.

AVG_EARNINGS_SCENARIOS = [
    {
        "key": "phv_from_prior_quarter",
        "doc": "With a full worked March seeded, the průměrný hodinový výdělek "
        "is the counted wage over the worked hours: 50000 / 176.",
        "requires": [],
        "wage": WAGE,
        "period": PERIOD,
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        "seed_prior_quarter": True,
        "expected_hourly": round(50000.0 / 176.0, 4),
    },
    {
        "key": "phv_counts_the_bonus_of_the_prior_quarter",
        "doc": "§ 353 odst. 1 ZP: the average is taken from the gross wage "
        "accounted in the quarter, so two bonuses paid in March count in "
        "June, and June's own does not: (50000 + 8800) / 176.",
        "requires": [],
        "wage": WAGE,
        "period": PERIOD,
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        "seed_inputs": [("BONUS", 8000.0), ("BONUS", 800.0)],
        "inputs": [("BONUS", 5000.0)],
        "expected_hourly": round(58800.0 / 176.0, 4),
    },
    {
        "key": "phv_annual_bonus_counts_a_quarter",
        "doc": "§ 358: of a bonus for four quarters paid in March, one quarter's "
        "share counts: (3 x 50000 + 24000 / 4) / 512 hours.",
        "requires": [],
        "wage": WAGE,
        "history": {
            "months": [(2026, 1), (2026, 2), (2026, 3)],
            "bonuses": {(2026, 3): [(24000.0, 4)]},
        },
        "period": ((2026, 5, 1), (2026, 5, 31)),
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        "seed": False,
        "expected_hourly": 304.6875,
    },
    {
        "key": "phv_annual_bonus_runs_into_the_next_quarter",
        "doc": "§ 358: the bonus of January counts its second share in the "
        "average of the second quarter: (3 x 50000 + 24000 / 4) / 520 hours.",
        "requires": [],
        "wage": WAGE,
        "history": {
            "months": [(2026, 1), (2026, 4), (2026, 5), (2026, 6)],
            "bonuses": {(2026, 1): [(24000.0, 4)]},
        },
        "period": ((2026, 7, 1), (2026, 7, 31)),
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        "seed": False,
        "expected_hourly": 300.0000,
    },
    {
        "key": "phv_half_year_bonus_ends_after_two_quarters",
        "doc": "§ 358: a bonus for two quarters paid in January counts in the "
        "first and the second quarter and no longer in the third: "
        "3 x 50000 / 528 hours.",
        "requires": [],
        "wage": WAGE,
        "history": {
            "months": [(2026, 1), (2026, 7), (2026, 8), (2026, 9)],
            "bonuses": {(2026, 1): [(24000.0, 2)]},
        },
        "period": ((2026, 10, 1), (2026, 10, 31)),
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        "seed": False,
        "expected_hourly": 284.0909,
    },
    {
        "key": "phv_bonus_share_follows_the_time_worked",
        "doc": "§ 358: 336 hours worked out of a fund of 512 take 336 / 512 of "
        "the quarter's share: (2 x 50000 + 24000 / 4 x 336 / 512) / 336.",
        "requires": [],
        "wage": WAGE,
        "history": {
            "months": [(2026, 1), (2026, 2)],
            "bonuses": {(2026, 2): [(24000.0, 4)]},
        },
        "period": ((2026, 5, 1), (2026, 5, 31)),
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        "seed": False,
        "expected_hourly": 309.3378,
    },
    {
        "key": "phv_refunded_annual_bonus_leaves_no_share",
        "doc": "§ 358: the payslip with the bonus was refunded, so nothing of "
        "it counts in the next quarter: 3 x 50000 / 520 hours.",
        "requires": [],
        "wage": WAGE,
        "history": {
            "months": [(2026, 1), (2026, 4), (2026, 5), (2026, 6)],
            "bonuses": {(2026, 1): [(24000.0, 4)]},
            "refunded": [(2026, 1)],
        },
        "period": ((2026, 7, 1), (2026, 7, 31)),
        "version": {"l10n_cz_tax_declaration": True},
        "leaves": [],
        "seed": False,
        "expected_hourly": 288.4615,
    },
]

# ---------------------------------------------------------------------------
# Declaration scenarios
# ---------------------------------------------------------------------------
# Payroll parity proves the two engines compute the same payslip. That is not
# sufficient: every declaration module reads payslip lines BY RULE CODE, and a
# module that resolved only one engine's spelling would emit a plausible 0.00
# while its own test — comparing against the payslip sitting next to it in the
# same database — passed.
#
# The figures here are therefore fixed constants derived by hand from the
# statutory rates, never read back from a payslip. On the shared 50 000 CZK
# wage: social insurance is 7.1 % employee and 24.8 % employer, so 3 550.00 and
# 12 400.00 against a 50 000.00 base.
DECLARATION_WAGE = 50000.0
# 2025, not 2026: the JMHZ reform (Act No. 323/2025 Coll., transitional
# provisions in Act No. 360/2025 Coll.) ends PVPOJ after 2025 for an employer
# that still employs anyone on 1 April 2026, and the 2026 ELDP covers only
# employees who left before that day. The modules refuse those periods, so a
# 2026 fixture would test the refusal, not the figures.
DECLARATION_PERIOD = ((2025, 3, 1), (2025, 3, 31))

DECLARATION_SCENARIOS = [
    {
        "key": "pvpoj_2025_03",
        "doc": "Přehled o výši pojistného. The employer base is the gross wage "
        "and the two premiums are the statutory percentages of it.",
        "requires": ["l10n_cz_hr_payroll_pvpoj"],
        "model": "l10n.cz.pvpoj",
        "create": {"year": "2025", "month": "3"},
        "expected": {
            "zakladZamestnavateleA": 50000.00,
            "pojistneZamestnavateleA": 12400.00,
            "pojistneZamestnance": 3550.00,
            "pojistneCelkem": 15950.00,
        },
    },
]

# ---------------------------------------------------------------------------
# Annual declarations
# ---------------------------------------------------------------------------
# The ELDP and the Vyúčtování report a whole year, so they need twelve payslips
# rather than the single March one the monthly scenarios share. That fixture is
# built inside its own test: an annual figure sums everything in the company,
# so seeding it alongside would move the monthly constants.
#
# Both expectations are twelve times a monthly figure the CZ payroll suite
# already asserts by hand — 50 000.00 of gross, and a 4 930 CZK advance from
# 15 % of 50 000 less the 2 570 sleva na poplatníka.
ANNUAL_DECLARATION_MONTHS = 12
MONTHLY_TAX_ADVANCE = 4930  # 15 % of 50000 = 7500, less sleva 2570

ANNUAL_DECLARATION_SCENARIOS = [
    {
        "key": "cz_eldp_2025",
        "doc": "Evidenční list důchodového pojištění. inc is the pension "
        "assessment base for the whole year: 12 x 50 000.",
        "requires": ["l10n_cz_hr_payroll_eldp"],
        "model": "l10n.cz.eldp",
        "create": {"year": "2025"},
        "expected": {
            "items@sinc": 600000.00,
            "items/t1@inc": 600000.00,
        },
    },
    # The Vyúčtování is deliberately NOT here yet.
    #
    # Its Part I reports 7 500 a month — 15 % of the 50 000 base — where the
    # payslip actually withholds 4 930, the same figure less the 2 570 sleva
    # na poplatníka. The module reads INCOMETAX; INCOMETAXTOT is the withheld
    # amount. Part I of the form reports the advances actually withheld from
    # employees, which points at 4 930, but that is a reading of the form and
    # not a checked fact, and this is money reported to the finanční úřad.
    #
    # Asserting either number would bake in a guess, and asserting the current
    # one would quietly bless it. It is question 6 in
    # docs/cz-otazky-pro-mzdoveho-odbornika.md; the scenario lands here once
    # that is answered.
]
