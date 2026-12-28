# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Foreign trips under §§ 154, 166 to 170, 180, 183 and 184 zákoníku práce,
on the base rates of vyhláška č. 489/2025 Sb. (Rakousko 45 EUR, Německo
50 EUR, Švýcarsko 75 CHF).

Times are naive UTC; June is CEST, so local = UTC + 2.
"""
from datetime import date, datetime

from odoo.exceptions import UserError, ValidationError
from odoo.tests import BaseCase, TransactionCase, tagged

from .. import travel_rules as rules


@tagged("post_install", "-at_install")
class TestForeignRules(BaseCase):
    def test_split_counts_home_and_abroad_per_local_day(self):
        days = rules.split_foreign_trip(
            datetime(2026, 6, 8, 4), datetime(2026, 6, 9, 17),
            datetime(2026, 6, 8, 5), datetime(2026, 6, 9, 16),
            [(datetime(2026, 6, 8, 5), "AT"), (datetime(2026, 6, 9, 10), "DE")],
        )
        self.assertEqual(days[date(2026, 6, 8)], (1.0, {"AT": 17.0}))
        home, abroad = days[date(2026, 6, 9)]
        self.assertEqual(home, 1.0)
        # Germany from 12:00 local: 12 hours in Austria, 6 in Germany.
        self.assertEqual(abroad, {"AT": 12.0, "DE": 6.0})

    def test_tie_goes_to_the_better_rate(self):
        value = {"AT": 45.0, "CH": 75 * 1.05}.get
        self.assertEqual(rules.decisive_country({"AT": 6.0, "CH": 6.0}, value), "CH")
        self.assertEqual(rules.decisive_country({"AT": 7.0, "CH": 6.0}, value), "AT")


@tagged("post_install", "-at_install")
class TestForeignOrder(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        czk = cls.env.ref("base.CZK")
        cls.eur = cls.env.ref("base.EUR")
        (czk | cls.eur).active = True
        cls.company = cls.env["res.company"].create({
            "name": "CZ cesty", "currency_id": czk.id,
            "country_id": cls.env.ref("base.cz").id})
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=[cls.company.id]))
        cls.employee = cls.env["hr.employee"].create({"name": "Cesta Zahraniční"})
        cls.at = cls.env.ref("base.at")
        cls.de = cls.env.ref("base.de")
        # 25 Kč for a euro on the day the trip begins, 24 a week before
        # and 26 the day after.
        for day, crowns in (("2026-06-01", 24.0), ("2026-06-08", 25.0),
                            ("2026-06-09", 26.0)):
            cls.env["res.currency.rate"].create({
                "currency_id": cls.eur.id, "company_id": cls.company.id,
                "name": day, "inverse_company_rate": crowns})

    def _order(self, stays, **vals):
        values = {
            "employee_id": self.employee.id,
            "trip_kind": "foreign",
            "date_start": datetime(2026, 6, 8, 4),   # 06:00 Prague
            "border_out": datetime(2026, 6, 8, 5),   # 07:00
            "border_in": datetime(2026, 6, 9, 16),   # 18:00 next day
            "date_end": datetime(2026, 6, 9, 17),    # 19:00
            "destination": "Wien",
            "purpose": "Audit",
            "stay_ids": [(0, 0, {"country_id": c.id, "date_arrival": a}) for c, a in stays],
        }
        values.update(vals)
        order = self.env["l10n.cz.travel.order"].create(values)
        order.action_compute_days()
        return order

    def test_two_days_in_austria_with_pocket_money(self):
        order = self._order([(self.at, False)], pocket_money_percent=40)
        first, second = order.day_ids
        # Day 1: 1 hour at home, 17 abroad: two thirds of 45 EUR = 30, and
        # 40 % of it as kapesné = 12. Day 2: 18 hours abroad is still two
        # thirds ("déle než 18 hodin" is the base rate).
        self.assertEqual(
            (first.rate, first.foreign_band, first.foreign_amount, first.pocket_money),
            (0.0, 2, 30.0, 12.0))
        self.assertEqual(second.foreign_band, 2)
        self.assertEqual(second.amount, 42.0 * 25.0)
        self.assertEqual(order.meal_amount, 2100.0)

    def test_a_whole_day_abroad_earns_the_base_rate(self):
        order = self._order(
            [(self.at, False)],
            border_in=datetime(2026, 6, 10, 16), date_end=datetime(2026, 6, 10, 17))
        middle = order.day_ids[1]
        self.assertEqual((middle.hours_abroad, middle.foreign_band), (24.0, 3))
        self.assertEqual(middle.foreign_amount, 45.0)
        self.assertEqual(middle.amount, 1125.0)

    def test_the_rate_of_the_day_the_trip_began(self):
        """§ 184: no advance, so the ČNB rate of the day of departure; not
        the first of the month and not the day the allowance is for."""
        order = self._order([(self.at, False)])
        self.assertEqual(set(order.day_ids.mapped("foreign_rate")), {25.0})

    def test_the_rate_of_the_day_the_advance_was_paid(self):
        """§ 183 odst. 2."""
        order = self._order([(self.at, False)], rate_date=date(2026, 6, 2))
        self.assertEqual(set(order.day_ids.mapped("foreign_rate")), {24.0})

    def test_no_rate_no_guess(self):
        usd = self.env.ref("base.USD")
        usd.active = True
        self.env["res.currency.rate"].search([("currency_id", "=", usd.id)]).unlink()
        # The currency, not the wording: the message is in the language
        # of whoever runs the test.
        with self.assertRaisesRegex(UserError, "USD"):
            self._order([(self.env.ref("base.us"), False)])

    def test_the_seeded_2027_foreign_rates(self):
        """Vyhláška č. 283/2026 Sb.: Slovensko 45 EUR (was 40), Německo
        50 EUR, Velká Británie 50 GBP (was 45). From 2027 a dependent
        territory shares its state's rate: Grónsko with Dánsko 70 EUR,
        Gibraltar with Velká Británie 50 GBP (40 EUR in 2026). The row for
        what the annex does not list is 40 EUR (was 35)."""
        Rate = self.env["l10n.cz.travel.foreign.rate"]
        day = date(2027, 3, 1)
        def of(code):
            rate = Rate._for(self.env.ref("base.%s" % code), day)
            return rate.date_from, rate.currency_id.name, rate.rate
        self.assertEqual(of("sk"), (date(2027, 1, 1), "EUR", 45.0))
        self.assertEqual(of("de"), (date(2027, 1, 1), "EUR", 50.0))
        self.assertEqual(of("uk"), (date(2027, 1, 1), "GBP", 50.0))
        self.assertEqual(of("gl"), (date(2027, 1, 1), "EUR", 70.0))
        self.assertEqual(of("gi"), (date(2027, 1, 1), "GBP", 50.0))
        self.assertEqual(of("aq"), (date(2027, 1, 1), "EUR", 40.0))
        self.assertEqual(
            Rate.search_count([("date_from", "=", "2027-01-01")]), 247)

    def test_a_state_left_out_of_a_newer_decree_takes_its_other_row(self):
        """Each year's decree repeals the last: a state's row of 2026 does
        not outlive a 2027 decree that does not list it."""
        Rate = self.env["l10n.cz.travel.foreign.rate"]
        aq = self.env.ref("base.aq")
        old = Rate.create({
            "date_from": "2026-01-01", "country_id": aq.id,
            "currency_id": self.eur.id, "rate": 99.0})
        self.assertEqual(Rate._for(aq, date(2026, 6, 1)), old)
        self.assertEqual(Rate._for(aq, date(2027, 6, 1)).rate, 40.0)
        self.assertFalse(Rate._for(aq, date(2027, 6, 1)).country_id)

    def test_a_foreign_trip_in_a_year_without_rates_is_refused(self):
        for day in ("2028-06-01", "2028-06-08", "2028-06-09"):
            self.env["res.currency.rate"].create({
                "currency_id": self.eur.id, "company_id": self.company.id,
                "name": day, "inverse_company_rate": 25.0})
        with self.assertRaisesRegex(UserError, "2028"):
            self._order(
                [(self.at, False)],
                date_start=datetime(2028, 6, 8, 4), border_out=datetime(2028, 6, 8, 5),
                border_in=datetime(2028, 6, 9, 16), date_end=datetime(2028, 6, 9, 17))

    def test_free_lunch_abroad_cuts_the_foreign_allowance(self):
        order = self._order([(self.at, False)])
        second = order.day_ids[1]
        self.assertTrue(second.lunch_abroad)
        second.lunch = True
        # two thirds: 30 EUR less 35 % = 19.50 EUR
        self.assertEqual(second.foreign_amount, 19.5)
        self.assertEqual(second.amount, 487.5)

    def test_each_meal_cuts_where_it_was_provided(self):
        # Leaves 06:00, crosses at 11:00: 5 h at home (155 Kč), then 13 h
        # in Austria: more than 5 hours, so a domestic stravné does not
        # stop the foreign one; two thirds = 30 EUR. Breakfast at 08:00 was
        # at home and cuts 70 % of 155: 46.50 left. Dinner at 18:00 was
        # abroad and cuts 35 % of 30: 19.50 EUR left.
        order = self._order([(self.at, False)], border_out=datetime(2026, 6, 8, 9))
        first = order.day_ids[0]
        self.assertFalse(first.breakfast_abroad)
        self.assertTrue(first.dinner_abroad)
        first.write({"breakfast": True, "dinner": True})
        self.assertEqual((first.rate, first.band), (155.0, 1))
        self.assertEqual(first.foreign_amount, 19.5)
        self.assertEqual(first.amount, 46.5 + 487.5)

    def test_a_meal_at_home_without_a_domestic_allowance_cuts_nothing(self):
        order = self._order([(self.at, False)])
        first = order.day_ids[0]
        first.write({"breakfast": True, "breakfast_abroad": False})
        self.assertEqual(first.amount, 750.0)

    def test_meal_places_survive_a_recompute(self):
        order = self._order([(self.at, False)])
        order.day_ids[1].write({"lunch": True, "lunch_abroad": False})
        order.action_compute_days()
        self.assertTrue(order.day_ids[1].lunch)
        self.assertFalse(order.day_ids[1].lunch_abroad)

    def test_a_short_time_abroad_beside_a_domestic_allowance(self):
        """§ 170 odst. 3 a 4: 6 hours at home earn 155 Kč, so 4 hours
        abroad earn no third and count at home instead: 10 hours, 155 Kč."""
        order = self._order(
            [(self.at, False)],
            date_start=datetime(2026, 6, 8, 4),          # 06:00
            border_out=datetime(2026, 6, 8, 10),         # 12:00
            border_in=datetime(2026, 6, 8, 14),          # 16:00
            date_end=datetime(2026, 6, 8, 14, 0, 1),
        )
        day = order.day_ids
        self.assertEqual(len(day), 1)
        self.assertEqual(day.foreign_band, 0)
        self.assertFalse(day.country_id)
        self.assertAlmostEqual(day.hours, 10.0, 2)
        self.assertEqual(day.amount, 155.0)

    def test_a_short_time_abroad_without_a_domestic_allowance(self):
        """4 hours at home earn nothing, so 4 hours abroad earn a third."""
        order = self._order(
            [(self.at, False)],
            date_start=datetime(2026, 6, 8, 4),          # 06:00
            border_out=datetime(2026, 6, 8, 8),          # 10:00
            border_in=datetime(2026, 6, 8, 12),          # 14:00
            date_end=datetime(2026, 6, 8, 12, 0, 1),
        )
        day = order.day_ids
        self.assertEqual((day.rate, day.foreign_band), (0.0, 1))
        self.assertEqual(day.foreign_amount, 15.0)
        self.assertEqual(day.amount, 375.0)

    def test_an_agreed_base_rate(self):
        """§ 170 odst. 2: 75 % of 45 EUR is 33.75, in whole units 34."""
        order = self._order([(self.at, False)], foreign_base_percent=75.0)
        self.assertEqual(order.day_ids[0].foreign_base, 34.0)
        with self.assertRaises(ValidationError):
            self._order([(self.at, False)], foreign_base_percent=70.0)

    def test_country_with_most_hours_decides(self):
        # Day 2: 10 h in Austria (45 EUR), 8 h in Germany (50 EUR).
        order = self._order([(self.at, False), (self.de, datetime(2026, 6, 9, 8))])
        self.assertEqual(order.day_ids[1].country_id, self.at)
        self.assertEqual(order.day_ids[1].foreign_base, 45.0)

    def test_country_visited_twice_adds_up(self):
        order = self._order([
            (self.at, False),
            (self.de, datetime(2026, 6, 9, 4)),
            (self.at, datetime(2026, 6, 9, 12)),
        ])
        self.assertEqual(order.day_ids[1].country_id, self.at)

    def test_later_countries_need_an_arrival(self):
        with self.assertRaises(UserError):
            self._order([(self.at, False), (self.de, False)])

    def test_fuel_outside_the_country_in_euro(self):
        """§ 167: the kilometres abroad at the price and currency proven."""
        order = self._order(
            [(self.at, False)], vehicle_mode="own", kilometres=300.0,
            consumption=6.6,
            fuel_line_ids=[
                (0, 0, {"kilometres": 100.0, "unit_price": 38.0}),
                (0, 0, {"kilometres": 200.0, "unit_price": 1.6,
                        "currency_id": self.eur.id, "abroad": True}),
            ],
        )
        # 100 km x 6.6 l x 38 Kč = 250.80 Kč; 200 km x 6.6 l x 1.60 EUR =
        # 21.12 EUR, at 25 Kč = 528 Kč.
        self.assertEqual(order.fuel_line_ids.mapped("amount"), [250.8, 21.12])
        self.assertAlmostEqual(order.fuel_amount, 778.8, places=2)
        self.assertFalse(order.fuel_km_mismatch)
        order.kilometres = 250.0
        self.assertTrue(order.fuel_km_mismatch)

    def test_time_abroad_must_lie_within_the_trip(self):
        with self.assertRaises(ValidationError):
            self._order([(self.at, False)], border_out=datetime(2026, 6, 8, 3))

    def test_pocket_money_is_capped(self):
        with self.assertRaises(ValidationError):
            self._order([(self.at, False)], pocket_money_percent=45)

    def test_seeded_rates_are_the_annex(self):
        """Vyhláška č. 489/2025 Sb.: 174 states of their own, the three
        group rows spread over 53 territories, and the row for the rest."""
        rates = self.env["l10n.cz.travel.foreign.rate"]
        self.assertEqual(rates.search_count([("date_from", "=", "2026-01-01")]), 228)
        def rate(code):
            found = rates._for(self.env.ref("base.%s" % code), date(2026, 6, 1))
            return found.currency_id.name, found.rate
        self.assertEqual(rate("at"), ("EUR", 45.0))
        self.assertEqual(rate("de"), ("EUR", 50.0))
        self.assertEqual(rate("sk"), ("EUR", 40.0))
        self.assertEqual(rate("ch"), ("CHF", 75.0))
        self.assertEqual(rate("uk"), ("GBP", 45.0))
        self.assertEqual(rate("us"), ("USD", 70.0))
        self.assertEqual(rate("fj"), ("USD", 70.0), "Austrálie a Oceánie")
        self.assertEqual(rate("re"), ("EUR", 50.0), "Francouzská zámořská území")
        self.assertEqual(rate("jm"), ("USD", 60.0), "Karibik")
        other = rates.search([("country_id", "=", False),
                              ("date_from", "=", "2026-01-01")])
        self.assertEqual((other.currency_id.name, other.rate), ("EUR", 35.0))
        self.assertEqual(rate("aq"), ("EUR", 35.0),
                         "a state the annex does not list takes that row")
