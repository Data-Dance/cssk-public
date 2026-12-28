# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Trips inside the country. Times are naive UTC; June is CEST, so
06:00-19:00 UTC is 13 hours in Prague (236 Kč, vyhláška č. 573/2025 Sb.)."""
from datetime import date, datetime

from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestTravelOrder(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        czk = cls.env.ref("base.CZK")
        czk.active = True
        cls.company = cls.env["res.company"].create({
            "name": "CZ cesty", "currency_id": czk.id,
            "country_id": cls.env.ref("base.cz").id})
        cls.env = cls.env(context=dict(
            cls.env.context, allowed_company_ids=[cls.company.id]))
        cls.employee = cls.env["hr.employee"].create({"name": "Cesta Testovací"})
        brand = cls.env["fleet.vehicle.model.brand"].create({"name": "Brand"})
        model = cls.env["fleet.vehicle.model"].create({"name": "M", "brand_id": brand.id})
        cls.vehicle = cls.env["fleet.vehicle"].create({"model_id": model.id})

    def _order(self, **vals):
        values = {
            "employee_id": self.employee.id,
            "date_start": datetime(2026, 6, 8, 6, 0),
            "date_end": datetime(2026, 6, 8, 19, 0),
            "destination": "Ostrava",
            "purpose": "Audit",
        }
        values.update(vals)
        return self.env["l10n.cz.travel.order"].create(values)

    def _trip(self, start, end, odo_start, odo_end, **vals):
        values = {
            "vehicle_id": self.vehicle.id, "driver_id": self.employee.id,
            "date_start": start, "date_end": end, "origin": "Praha",
            "destination": "Ostrava", "purpose": "Audit",
            "odometer_start": odo_start, "odometer_end": odo_end,
        }
        values.update(vals)
        return self.env["l10n.cz.vehicle.trip"].create(values)

    def test_thirteen_hour_day_with_own_car(self):
        """236 Kč of stravné, 100 km at 5,90 Kč, 6,6 l at the receipt's
        38 Kč; the payout is rounded up to whole crowns (§ 183 odst. 5)."""
        order = self._order(
            vehicle_mode="own", kilometres=100.0, consumption=6.6,
            fuel_price=38.0, advance=500.0,
        )
        order.action_compute_days()
        self.assertEqual(order.meal_amount, 236.0)
        self.assertEqual(order.kilometre_amount, 590.0)
        self.assertEqual(order.fuel_amount, 250.8)
        self.assertEqual(order.fuel_price_used, 38.0)
        self.assertEqual(order.allowance_amount, 1076.8)
        self.assertEqual(order.amount_due, 577.0, "576.80 rounded up")

    def test_what_the_employee_returns_is_rounded_up_too(self):
        order = self._order(advance=300.5)
        order.action_compute_days()
        self.assertEqual(order.amount_due, -65.0, "64.50 to return, up")

    def test_no_receipt_uses_the_decrees_average_price(self):
        """§ 158 odst. 3; the price in force on the day the trip began:
        nafta 34,10 Kč until May, 44,50 Kč from 1. 6. 2026 (78/2026 Sb.);
        benzin 95 at 34,70 Kč until September, 41,80 Kč from 1. 10. 2026
        (175/2026 Sb.)."""
        def fuel(day, fuel_type):
            order = self._order(
                date_start=datetime(2026, *day, 6), date_end=datetime(2026, *day, 19),
                vehicle_mode="own", kilometres=100.0, consumption=10.0,
                fuel_type=fuel_type)
            return order.fuel_price_used, order.fuel_amount
        self.assertEqual(fuel((5, 29), "diesel"), (34.10, 341.0))
        self.assertEqual(fuel((6, 1), "diesel"), (44.50, 445.0))
        self.assertEqual(fuel((9, 30), "petrol_95"), (34.70, 347.0))
        self.assertEqual(fuel((10, 1), "petrol_95"), (41.80, 418.0))
        self.assertEqual(fuel((6, 8), "petrol_98"), (39.0, 390.0))
        self.assertEqual(fuel((6, 8), "electricity"), (7.20, 72.0))

    def test_vehicle_categories(self):
        """§ 157 odst. 4 a 5."""
        def km(**vals):
            return self._order(
                vehicle_mode="own", kilometres=100.0, **vals).kilometre_amount
        self.assertEqual(km(vehicle_category="car"), 590.0)
        self.assertEqual(km(vehicle_category="two_wheel"), 160.0)
        self.assertEqual(km(vehicle_category="truck"), 1180.0)
        self.assertEqual(km(vehicle_category="car", trailer=True), 678.5)

    def test_free_meals_by_band(self):
        order = self._order()                       # 13 hours: 236 Kč
        order.action_compute_days()
        order.day_ids.lunch = True
        self.assertEqual(order.meal_amount, 153.4, "35 % off")
        order.day_ids.dinner = True
        self.assertEqual(order.meal_amount, 70.8)
        short = self._order(date_end=datetime(2026, 6, 8, 12, 0))   # 6 hours
        short.action_compute_days()
        short.day_ids.lunch = True
        self.assertEqual(short.meal_amount, 46.5, "70 % off 155 Kč")

    def test_a_trip_over_midnight_is_one_duration_where_better(self):
        """§ 163 odst. 4: 20:00 to 04:00 local is 4 + 4 hours, nothing
        apart and 155 Kč together."""
        order = self._order(
            date_start=datetime(2026, 6, 8, 18, 0),
            date_end=datetime(2026, 6, 9, 2, 0))
        order.action_compute_days()
        self.assertEqual(order.day_ids.mapped("hours"), [8.0])
        self.assertEqual(order.day_ids.date, date(2026, 6, 8),
                         "one row, so every free meal of the trip counts")
        self.assertEqual(order.meal_amount, 155.0)
        order.day_ids.breakfast = True
        self.assertEqual(order.meal_amount, 46.5)

    def test_a_trip_over_midnight_better_apart_stays_two_rows(self):
        """13 + 6 hours: 236 + 155 Kč apart beats 370 Kč together."""
        order = self._order(
            date_start=datetime(2026, 6, 8, 9, 0),       # 11:00 local
            date_end=datetime(2026, 6, 9, 4, 0))         # 06:00 local
        order.action_compute_days()
        self.assertEqual(order.day_ids.mapped("rate"), [236.0, 155.0])

    def test_three_days_are_assessed_day_by_day(self):
        order = self._order(
            date_start=datetime(2026, 6, 8, 18, 0),      # 20:00, 4 h
            date_end=datetime(2026, 6, 10, 2, 0))        # 04:00, 4 h
        order.action_compute_days()
        self.assertEqual(order.day_ids.mapped("rate"), [0.0, 370.0, 0.0])

    def test_recompute_keeps_ticked_meals(self):
        order = self._order()
        order.action_compute_days()
        order.day_ids.lunch = True
        order.action_compute_days()
        self.assertTrue(order.day_ids.lunch)

    def test_kilometres_come_from_linked_trips(self):
        trip = self._trip(datetime(2026, 6, 8, 6), datetime(2026, 6, 8, 9), 1000, 1200)
        order = self._order(vehicle_mode="own", trip_ids=[(6, 0, trip.ids)])
        order.action_compute_days()
        self.assertEqual(order.kilometres, 200.0)

    def test_odometer_cannot_precede_the_previous_trip(self):
        self._trip(datetime(2026, 6, 8, 6), datetime(2026, 6, 8, 9), 1000, 1200)
        with self.assertRaises(ValidationError):
            self._trip(datetime(2026, 6, 9, 6), datetime(2026, 6, 9, 9), 1100, 1300)

    def test_business_trip_needs_a_purpose(self):
        with self.assertRaises(ValidationError):
            self._trip(datetime(2026, 6, 8, 6), datetime(2026, 6, 8, 9), 1, 2, purpose=False)

    def test_the_seeded_domestic_rates_are_the_decrees(self):
        Rate = self.env["l10n.cz.travel.rate"]
        january = Rate._for_date(date(2026, 1, 1))
        self.assertEqual(
            (january.meal_5_12, january.meal_12_18, january.meal_18,
             january.km_car, january.km_two_wheel),
            (155.0, 236.0, 370.0, 5.90, 1.60))
        self.assertEqual(
            (january.fuel_petrol_95, january.fuel_petrol_98,
             january.fuel_diesel, january.fuel_electricity),
            (34.70, 39.0, 34.10, 7.20))
        self.assertFalse(Rate._for_date(date(2025, 12, 31)),
                         "no amounts are shipped for a year not read")

    def test_the_seeded_2027_rates_are_vyhlaska_301_2026(self):
        rate = self.env["l10n.cz.travel.rate"]._for_date(date(2027, 1, 1))
        self.assertEqual(rate.date_from, date(2027, 1, 1))
        self.assertEqual(
            (rate.meal_5_12, rate.meal_12_18, rate.meal_18,
             rate.km_car, rate.km_two_wheel),
            (162.0, 245.0, 385.0, 6.00, 1.60))
        self.assertEqual(
            (rate.fuel_petrol_95, rate.fuel_petrol_98,
             rate.fuel_diesel, rate.fuel_electricity),
            (39.70, 43.30, 44.90, 6.50))

    def test_a_january_2027_trip_takes_the_2027_rates(self):
        """13 hours: 245 Kč; 100 km at 6 Kč; 10 l of diesel at 44,90 Kč
        with no receipt. Before the 2027 record it got 236, 590 and 445
        without a word."""
        order = self._order(
            date_start=datetime(2027, 1, 12, 6), date_end=datetime(2027, 1, 12, 19),
            vehicle_mode="own", kilometres=100.0, consumption=10.0,
            fuel_type="diesel")
        order.action_compute_days()
        self.assertEqual(order.meal_amount, 245.0)
        self.assertEqual(order.kilometre_amount, 600.0)
        self.assertEqual(order.fuel_amount, 449.0)

    def test_a_trip_in_a_year_without_rates_is_refused(self):
        """The decree is yearly (§ 189 zákoníku práce): a 2028 trip is not
        settled on the 2027 rates."""
        with self.assertRaisesRegex(UserError, "2028"):
            order = self._order(
                date_start=datetime(2028, 1, 12, 6),
                date_end=datetime(2028, 1, 12, 19))
            order.action_compute_days()
