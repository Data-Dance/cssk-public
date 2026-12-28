# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import fields, models

FUEL_TYPES = [
    ("petrol_95", "Benzin automobilový 95 oktanů"),
    ("petrol_98", "Benzin automobilový 98 oktanů"),
    ("diesel", "Motorová nafta"),
    ("electricity", "Elektřina (kWh)"),
]


class L10nCzTravelRate(models.Model):
    _name = "l10n.cz.travel.rate"
    _description = "Czech domestic travel rates"
    _order = "date_from desc"
    _rec_name = "date_from"

    date_from = fields.Date(string="Valid from", required=True)
    meal_5_12 = fields.Float(string="Meals, 5 to 12 hours", digits=(8, 2), required=True)
    meal_12_18 = fields.Float(string="Meals, over 12 to 18 hours", digits=(8, 2), required=True)
    meal_18 = fields.Float(string="Meals, over 18 hours", digits=(8, 2), required=True)
    km_car = fields.Float(string="Per km, passenger car", digits=(6, 2), required=True)
    km_two_wheel = fields.Float(
        string="Per km, single-track vehicles and tricycles", digits=(6, 2), required=True
    )
    fuel_petrol_95 = fields.Float(
        string="Petrol 95, per litre", digits=(6, 2), required=True,
        help="Average price under § 158 odst. 3 zákoníku práce, used where "
             "the employee does not prove the price by a receipt.")
    fuel_petrol_98 = fields.Float(string="Petrol 98, per litre", digits=(6, 2), required=True)
    fuel_diesel = fields.Float(string="Diesel, per litre", digits=(6, 2), required=True)
    fuel_electricity = fields.Float(string="Electricity, per kWh", digits=(6, 2), required=True)
    source = fields.Char(help="The decree these amounts come from.")

    _date_from_uniq = models.Constraint(
        "UNIQUE (date_from)", "One set of rates per start date."
    )

    def _for_date(self, day):
        return self.search([("date_from", "<=", day)], limit=1)

    def _fuel_price(self, fuel_type):
        """The decree's average price of one unit of ``fuel_type``."""
        self.ensure_one()
        return self["fuel_%s" % fuel_type] if fuel_type else 0.0


class L10nCzTravelForeignRate(models.Model):
    _name = "l10n.cz.travel.foreign.rate"
    _description = "Czech foreign meal allowance base rates"
    _order = "country_id, date_from desc"
    _rec_name = "country_id"

    date_from = fields.Date(string="Valid from", required=True)
    country_id = fields.Many2one(
        "res.country", index=True,
        help="Empty on the one row the decree keeps for the states its "
             "annex does not list (Ostatní země neuvedené v příloze).")
    currency_id = fields.Many2one("res.currency", required=True)
    rate = fields.Float(
        string="Base rate", digits=(10, 2), required=True,
        help="Základní sazba zahraničního stravného, § 170 odst. 2 zákoníku "
             "práce and the decree of the Ministry of Finance for the year.",
    )
    source = fields.Char(help="The decree these amounts come from.")

    _country_date_uniq = models.Constraint(
        "UNIQUE (country_id, date_from)", "One rate per country and start date."
    )

    def _for(self, country, day):
        """The rate of ``country`` on ``day``, or the decree's row for the
        states it does not list. The decree is replaced whole every year:
        a state's row of an earlier decree does not outlive a newer decree
        that leaves it out, so the newer "not listed" row wins then."""
        own = self.search(
            [("country_id", "=", country.id), ("date_from", "<=", day)], limit=1
        )
        other = self.search(
            [("country_id", "=", False), ("date_from", "<=", day)], limit=1
        )
        if own and (not other or own.date_from >= other.date_from):
            return own
        return other
