# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The arithmetic of zákoník práce §§ 157 to 183, on the amounts of
vyhláška č. 573/2025 Sb. (155 / 236 / 370 Kč, 5,90 Kč per km)."""

from datetime import date, datetime

from odoo.tests import BaseCase, tagged

from .. import travel_rules as rules

RATES = (155.0, 236.0, 370.0)


@tagged("post_install", "-at_install")
class TestTravelRules(BaseCase):
    def test_bands_at_their_boundaries(self):
        """§ 163 odst. 1: 5 až 12 hodin, déle než 12 nejdéle 18, déle než 18."""
        rate = lambda h: rules.meal_rate(h, *RATES)  # noqa: E731
        self.assertEqual(rate(4.99), 0.0)
        self.assertEqual(rate(5.0), 155.0)
        self.assertEqual(rate(12.0), 155.0)
        self.assertEqual(rate(12.01), 236.0)
        self.assertEqual(rate(18.0), 236.0)
        self.assertEqual(rate(18.01), 370.0)
        self.assertEqual(
            [rules.meal_band(h) for h in (4.99, 5, 12, 12.01, 18, 18.01)],
            [0, 1, 1, 2, 2, 3])

    def test_winter_trip_splits_at_local_midnight(self):
        """22:30 UTC on 14 Jan is 23:30 in Prague: half an hour before midnight."""
        hours = rules.hours_by_local_day(
            datetime(2026, 1, 14, 22, 30), datetime(2026, 1, 15, 4, 30)
        )
        self.assertEqual(hours, {date(2026, 1, 14): 0.5, date(2026, 1, 15): 5.5})

    def test_summer_offset(self):
        hours = rules.hours_by_local_day(
            datetime(2026, 7, 14, 21, 30), datetime(2026, 7, 15, 3, 30)
        )
        self.assertEqual(hours, {date(2026, 7, 14): 0.5, date(2026, 7, 15): 5.5})

    def test_a_free_meal_takes_a_share_of_the_days_own_allowance(self):
        """§ 163 odst. 2: 70 %, 35 % and 25 % of the stravné, by its band."""
        self.assertEqual(rules.meal_allowance(155.0, 1, 1), 46.5)
        self.assertEqual(rules.meal_allowance(155.0, 1, 2), 0.0, "never below zero")
        self.assertEqual(rules.meal_allowance(236.0, 2, 1), 153.4)
        self.assertEqual(rules.meal_allowance(236.0, 2, 2), 70.8)
        self.assertEqual(rules.meal_allowance(236.0, 2, 3), 0.0)
        self.assertEqual(rules.meal_allowance(370.0, 3, 1), 277.5)
        self.assertEqual(rules.meal_allowance(370.0, 3, 3), 92.5)
        self.assertEqual(rules.meal_allowance(370.0, 3, 0), 370.0)
        self.assertEqual(rules.meal_allowance(0.0, 0, 1), 0.0)

    def test_two_calendar_days_as_one_where_that_is_better(self):
        """§ 163 odst. 4. 4 + 4 hours earn nothing apart and 155 Kč as 8."""
        rates_of = lambda day: RATES  # noqa: E731
        first, second = date(2026, 3, 10), date(2026, 3, 11)
        self.assertEqual(
            rules.merge_two_days({first: 4.0, second: 4.0}, rates_of),
            {first: 8.0, second: 0.0})
        # 10 + 10 hours: 155 + 155 = 310 apart, 370 as 20 hours.
        self.assertEqual(
            rules.merge_two_days({first: 10.0, second: 10.0}, rates_of),
            {first: 20.0, second: 0.0})
        # 13 + 6 hours: 236 + 155 = 391 apart beats 370 together.
        self.assertEqual(
            rules.merge_two_days({first: 13.0, second: 6.0}, rates_of),
            {first: 13.0, second: 6.0})
        # Three days are never merged.
        third = date(2026, 3, 12)
        days = {first: 4.0, second: 24.0, third: 4.0}
        self.assertEqual(rules.merge_two_days(days, rates_of), days)

    def test_foreign_bands(self):
        """§ 170 odst. 3: the base rate over 18 hours, two thirds over 12,
        a third from 1 hour; under an hour nothing."""
        band = rules.foreign_band
        self.assertEqual([band(h, 0) for h in (0.99, 1.0, 12.0, 12.01, 18.0, 18.01)],
                         [0, 1, 1, 2, 2, 3])
        # With a domestic stravné of its own the third needs more than 5 hours.
        self.assertEqual([band(h, 6) for h in (1.0, 5.0, 5.01, 13.0)],
                         [0, 0, 1, 2])
        self.assertEqual([band(h, 4.99) for h in (1.0, 5.0)], [1, 1])

    def test_time_abroad_that_earns_nothing_counts_at_home(self):
        """§ 170 odst. 4."""
        self.assertEqual(rules.split_day(6.0, 3.0), (9.0, 0))
        self.assertEqual(rules.split_day(4.0, 0.5), (4.5, 0))
        self.assertEqual(rules.split_day(4.0, 3.0), (4.0, 1))
        self.assertEqual(rules.split_day(6.0, 7.0), (6.0, 1))

    def test_foreign_amounts_and_free_meals(self):
        """§ 170 odst. 3 a 5 on a base rate of 45 EUR."""
        self.assertEqual(rules.foreign_band_amount(45.0, 1), 15.0)
        self.assertEqual(rules.foreign_band_amount(45.0, 2), 30.0)
        self.assertEqual(rules.foreign_band_amount(45.0, 3), 45.0)
        self.assertEqual(rules.foreign_band_amount(50.0, 1), 16.67)
        self.assertEqual(rules.foreign_meal_allowance(45.0, 1, 1), 4.5)
        self.assertEqual(rules.foreign_meal_allowance(45.0, 2, 1), 19.5)
        self.assertEqual(rules.foreign_meal_allowance(45.0, 3, 1), 33.75)
        self.assertEqual(rules.foreign_meal_allowance(45.0, 3, 3), 11.25)
        self.assertEqual(rules.foreign_meal_allowance(45.0, 1, 2), 0.0)
        self.assertEqual(rules.foreign_meal_allowance(45.0, 0, 0), 0.0)

    def test_pocket_money_is_of_the_band_amount(self):
        """§ 180: up to 40 % of the stravné of § 170 odst. 3, before meals."""
        self.assertEqual(rules.pocket_money(45.0, 3, 40.0), 18.0)
        self.assertEqual(rules.pocket_money(45.0, 1, 40.0), 6.0)
        self.assertEqual(rules.pocket_money(45.0, 0, 40.0), 0.0)

    def test_an_agreed_base_rate_is_whole_units_and_at_least_75_percent(self):
        """§ 170 odst. 2."""
        self.assertEqual(rules.agreed_base(45.0, 100.0), 45.0)
        self.assertEqual(rules.agreed_base(45.0, 75.0), 34.0, "33.75 up")
        self.assertEqual(rules.agreed_base(40.0, 75.0), 30.0)

    def test_the_vehicle(self):
        """§ 157 odst. 4 and § 158 odst. 2: per kilometre, no rounding up
        of the distance."""
        self.assertEqual(rules.kilometre_allowance(100.2, 5.90), 591.18)
        self.assertEqual(rules.kilometre_allowance(100.0, 5.90, trailer=True), 678.5)
        self.assertEqual(rules.fuel_allowance(100.0, 6.6, 34.70), 229.02)

    def test_the_payout_is_rounded_up_to_whole_crowns(self):
        """§ 183 odst. 3 a 5, whoever pays whom."""
        self.assertEqual(rules.round_up_crowns(820.2), 821.0)
        self.assertEqual(rules.round_up_crowns(820.0), 820.0)
        self.assertEqual(rules.round_up_crowns(-179.8), -180.0)
        self.assertEqual(rules.round_up_crowns(0.0), 0.0)
