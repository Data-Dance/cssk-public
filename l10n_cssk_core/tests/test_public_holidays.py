# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from datetime import date, datetime

from odoo.tests import TransactionCase, tagged

from ..public_holidays import (
    days_of_rest,
    easter_sunday,
    is_public_holiday,
    is_working_day,
    next_working_day,
)


@tagged("post_install", "-at_install")
class TestNextWorkingDay(TransactionCase):
    """The working day a tax deadline moves to: SK § 27 ods. 4 zák.
    563/2009 Z. z., CZ § 33 odst. 4 zák. 280/2009 Sb."""

    def assertMoves(self, country, day, expected):
        self.assertEqual(next_working_day(day, country), expected,
                         "%s %s" % (country, day))

    def test_a_working_day_stays(self):
        self.assertMoves("SK", date(2026, 7, 22), date(2026, 7, 22))
        self.assertMoves("CZ", date(2026, 7, 22), date(2026, 7, 22))

    def test_a_weekend_moves_to_monday(self):
        self.assertMoves("SK", date(2026, 7, 25), date(2026, 7, 27))
        self.assertMoves("CZ", date(2026, 7, 26), date(2026, 7, 27))

    def test_easter(self):
        for year, sunday in [(2016, date(2016, 3, 27)),
                             (2024, date(2024, 3, 31)),
                             (2025, date(2025, 4, 20)),
                             (2026, date(2026, 4, 5)),
                             (2027, date(2027, 3, 28)),
                             (2038, date(2038, 4, 25))]:
            self.assertEqual(easter_sunday(year), sunday)
        # Good Friday 3 April 2026, then the weekend, then Easter Monday.
        for country in ("SK", "CZ"):
            self.assertMoves(country, date(2026, 4, 3), date(2026, 4, 7))
            self.assertMoves(country, date(2026, 4, 6), date(2026, 4, 7))
        # 2025: Good Friday 18 April, Easter Monday 21 April.
        self.assertMoves("SK", date(2025, 4, 18), date(2025, 4, 22))

    def test_cz_good_friday_only_from_2016(self):
        # 359/2015 Sb.: Good Friday 3 April 2015 was a working day in CZ,
        # 25 March 2016 was not (Easter Monday 28 March follows).
        self.assertMoves("CZ", date(2015, 4, 3), date(2015, 4, 3))
        self.assertMoves("CZ", date(2016, 3, 25), date(2016, 3, 29))
        self.assertMoves("SK", date(2015, 4, 3), date(2015, 4, 7))

    def test_a_friday_holiday_before_a_weekend(self):
        # Christmas 2026: Thursday 24, Friday 25, then the weekend.
        for country in ("SK", "CZ"):
            self.assertMoves(country, date(2026, 12, 25), date(2026, 12, 28))
        # SK 1 November 2024 is a Friday.
        self.assertMoves("SK", date(2024, 11, 1), date(2024, 11, 4))
        self.assertMoves("CZ", date(2024, 11, 1), date(2024, 11, 1))
        # SK 5 July 2024 is a Friday, a holiday in both countries; CZ has
        # 6 July (Saturday) too.
        self.assertMoves("SK", date(2024, 7, 5), date(2024, 7, 8))
        self.assertMoves("CZ", date(2024, 7, 5), date(2024, 7, 8))

    def test_sk_2026_is_the_exception_year(self):
        # § 4b 241/1993 Z. z. (261/2025 Z. z.): in 2026 only, 8 May and
        # 15 September are working days.
        self.assertMoves("SK", date(2026, 9, 15), date(2026, 9, 15))
        self.assertMoves("SK", date(2026, 5, 8), date(2026, 5, 8))
        # 2025 before, 2027 after: days of rest.
        self.assertMoves("SK", date(2025, 9, 15), date(2025, 9, 16))
        self.assertMoves("SK", date(2027, 9, 15), date(2027, 9, 16))
        self.assertTrue(is_public_holiday(date(2027, 5, 8), "SK"))
        # CZ keeps 8 May every year.
        self.assertMoves("CZ", date(2026, 5, 8), date(2026, 5, 11))

    def test_sk_state_holidays_that_are_no_longer_days_off(self):
        # 1 September: a day of rest until 2023 (530/2023 Z. z.).
        self.assertMoves("SK", date(2023, 9, 1), date(2023, 9, 4))
        self.assertMoves("SK", date(2025, 9, 1), date(2025, 9, 1))
        # 17 November: until 2024 (261/2025 Z. z., from 1. 11. 2025).
        self.assertMoves("SK", date(2023, 11, 17), date(2023, 11, 20))
        self.assertMoves("SK", date(2025, 11, 17), date(2025, 11, 17))
        self.assertMoves("CZ", date(2025, 11, 17), date(2025, 11, 18))
        # 28 October: a state holiday in SK, never a day of rest there.
        self.assertMoves("SK", date(2026, 10, 28), date(2026, 10, 28))
        self.assertMoves("CZ", date(2026, 10, 28), date(2026, 10, 29))

    def test_memorial_days_are_working_days(self):
        # SK pamätný deň 29 October, CZ významný den 16 January.
        self.assertTrue(is_working_day(date(2026, 10, 29), "SK"))
        self.assertTrue(is_working_day(date(2026, 1, 16), "CZ"))
        # 1 May is a pamätný deň AND Sviatok práce: the day of rest wins.
        self.assertFalse(is_working_day(date(2026, 5, 1), "SK"))

    def test_a_run_of_days_of_rest(self):
        # SK 2027: Friday 24 to Sunday 26 December, then Monday 27.
        self.assertMoves("SK", date(2027, 12, 24), date(2027, 12, 27))
        # 1 January 2028 is a Saturday: Monday 3 January.
        self.assertMoves("SK", date(2028, 1, 1), date(2028, 1, 3))
        # SK 6 January 2029 is a Saturday, 1 January a Monday.
        self.assertMoves("SK", date(2029, 1, 6), date(2029, 1, 8))

    def test_the_year_counts(self):
        self.assertEqual(len(days_of_rest("SK", 2026)), 11)
        self.assertEqual(len(days_of_rest("SK", 2027)), 13)
        self.assertEqual(len(days_of_rest("CZ", 2026)), 13)

    def test_input_shapes(self):
        self.assertFalse(next_working_day(False, "SK"))
        self.assertIsNone(next_working_day(None, "CZ"))
        self.assertEqual(
            next_working_day(datetime(2026, 12, 25, 10, 0), "SK"),
            date(2026, 12, 28))
        self.assertEqual(next_working_day("2026-12-25", "CZ"),
                         date(2026, 12, 28))
        self.assertTrue(is_public_holiday(datetime(2026, 12, 25, 23, 0), "SK"))
        self.assertFalse(is_working_day(datetime(2026, 4, 6, 8, 0), "CZ"))
        with self.assertRaises(ValueError):
            next_working_day(date(2026, 12, 25), "AT")
        with self.assertRaises(ValueError):
            days_of_rest("sk", 2026)
