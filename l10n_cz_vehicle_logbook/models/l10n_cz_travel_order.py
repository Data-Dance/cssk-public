# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from datetime import date, datetime, time, timedelta

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .. import travel_rules
from .l10n_cz_travel_rate import FUEL_TYPES

# What the employee may still change once the order is approved: the trip as
# it actually went (the vyúčtování of § 183 odst. 3). Everything else is what
# the employer set in writing before the trip (§ 153 odst. 1) and stays as
# approved.
ACTUAL_FIELDS = {
    "date_start", "date_end", "border_out", "border_in", "stay_ids", "day_ids",
    "kilometres", "consumption", "fuel_price", "fuel_type", "fuel_line_ids",
    "trip_ids",
    "expense_ids",
}
# Set only by the process methods, never by a client: writing them directly
# would skip the approval.
PROCESS_FIELDS = {
    "state", "approved_by_id", "approval_date", "planned_date_start",
    "planned_date_end", "reported_date", "settled_by_id", "settlement_date",
    "report_deadline", "advance_expense_id", "expense_id",
}
SETTLEMENT_DEADLINE_DAYS = 10  # § 183 odst. 3 a 5 zákoníku práce
# When a free meal is usually eaten, Czech time: the default for whether it
# was provided at home or abroad on a day the border is crossed. The
# employee corrects it where the trip went otherwise.
MEAL_TIMES = {"breakfast": time(8), "lunch": time(12), "dinner": time(18)}


def _working_days_after(calendar, moment, days):
    """The date ``days`` working days after the day of ``moment``.

    The deadline runs from the day after the event, so the count starts at
    the next midnight. Without a calendar, Monday to Friday count.
    """
    tz = pytz.timezone(calendar.tz if calendar and calendar.tz else "Europe/Prague")
    local = pytz.utc.localize(moment).astimezone(tz)
    start = tz.localize(datetime.combine(local.date() + timedelta(days=1), time.min))
    if calendar:
        end = calendar.plan_days(days, start, compute_leaves=True)
        if end:
            return end.astimezone(tz).date()
    day, found = start.date(), 0
    while True:
        if day.weekday() < 5:
            found += 1
            if found == days:
                return day
        day += timedelta(days=1)


class L10nCzTravelOrder(models.Model):
    _name = "l10n.cz.travel.order"
    _description = "Travel order"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date_start desc, id desc"

    name = fields.Char(default="/", copy=False, readonly=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company
    )
    currency_id = fields.Many2one(related="company_id.currency_id")
    employee_id = fields.Many2one(
        "hr.employee", required=True, tracking=True, index=True,
        default=lambda self: self.env.user.employee_id,
    )
    user_id = fields.Many2one(related="employee_id.user_id", string="Employee user")
    department_id = fields.Many2one(related="employee_id.department_id", store=True)
    manager_id = fields.Many2one(
        "res.users", string="Approver", tracking=True, copy=False, index=True,
        help="Who approves the order and its settlement. Filled on submission "
             "from the employee's expense approver, department manager or "
             "manager, as for expenses.",
    )
    date_start = fields.Datetime(string="Departure", required=True)
    date_end = fields.Datetime(string="Return", required=True)
    planned_date_start = fields.Datetime(
        string="Planned departure", readonly=True, copy=False,
        help="The departure as approved, before the trip (§ 153 odst. 1).",
    )
    planned_date_end = fields.Datetime(string="Planned return", readonly=True, copy=False)
    origin = fields.Char(
        string="Place of departure",
        help="Where the trip starts and ends; usually the regular workplace.",
    )
    destination = fields.Char(required=True)
    trip_kind = fields.Selection(
        [("domestic", "Domestic"), ("foreign", "Foreign")],
        string="Domestic or foreign", required=True, default="domestic",
    )
    border_out = fields.Datetime(
        string="Leaves the Czech Republic",
        help="Crossing of the Czech border as the employee reports it, or "
             "the departure of the flight (§ 154 zákoníku práce).",
    )
    border_in = fields.Datetime(
        string="Returns to the Czech Republic",
        help="Crossing of the Czech border, or the arrival of the flight.",
    )
    stay_ids = fields.One2many("l10n.cz.travel.order.stay", "order_id", string="Countries")
    foreign_base_percent = fields.Float(
        string="Base rate of foreign meals (%)", default=100.0,
        help="§ 170 odst. 2: the employer may set, before the trip, a base "
             "rate of at least 75 % of the decree's, in whole currency "
             "units. 100 uses the decree's rate.",
    )
    pocket_money_percent = fields.Float(
        string="Pocket money (%)",
        help="§ 180: optional, up to 40 % of the foreign meal allowance.",
    )
    rate_date = fields.Date(
        string="Exchange rate of",
        help="The day whose Czech National Bank rate converts the foreign "
             "allowance: the day the advance was paid out (§ 183 odst. 2), "
             "or, with no advance, the day the trip began (§ 184). Empty "
             "uses the day of departure.",
    )
    purpose = fields.Char(required=True)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "To Approve"),
            ("approved", "Approved"),
            ("reported", "Settlement to Approve"),
            ("settled", "Settled"),
            ("refused", "Refused"),
            ("cancel", "Cancelled"),
        ],
        default="draft", required=True, tracking=True, copy=False, index=True,
    )
    approved_by_id = fields.Many2one("res.users", readonly=True, copy=False)
    approval_date = fields.Datetime(readonly=True, copy=False)
    reported_date = fields.Datetime(
        string="Settlement submitted", readonly=True, copy=False,
    )
    settled_by_id = fields.Many2one("res.users", readonly=True, copy=False)
    settlement_date = fields.Datetime(readonly=True, copy=False)
    report_deadline = fields.Date(
        string="Settle by", readonly=True, copy=False,
        help="10 working days after the return (§ 183 odst. 3 zákoníku "
             "práce), unless another time was agreed: the employee hands in "
             "the documents and returns the unused advance.",
    )
    can_approve = fields.Boolean(compute="_compute_can_approve")
    is_traveller = fields.Boolean(
        compute="_compute_is_traveller",
        help="The current user travels on this order or is an expense officer.",
    )
    vehicle_mode = fields.Selection(
        [("none", "Public transport or company vehicle"), ("own", "Employee's own vehicle")],
        string="Transport", required=True, default="none",
    )
    vehicle_category = fields.Selection(
        [("car", "Passenger car"),
         ("two_wheel", "Single-track vehicle or tricycle"),
         ("truck", "Truck, bus or tractor")],
        default="car",
        help="§ 157 odst. 4 a 5: a truck, a bus or a tractor earns twice "
             "the passenger car rate.",
    )
    trailer = fields.Boolean(
        help="§ 157 odst. 4: a trailer adds 15 % to the basic rate.")
    kilometres = fields.Float(help="Filled from the linked logbook trips when there are any.")
    consumption = fields.Float(
        string="Consumption (per 100 km)",
        help="From the vehicle's technický průkaz: the combined figure of "
             "the EU norms, or the average of the figures it gives "
             "(§ 158 odst. 4). Litres, or kWh for an electric vehicle.",
    )
    fuel_type = fields.Selection(
        FUEL_TYPES, string="Fuel", default="petrol_95",
        help="Chooses the decree's average price where no receipt proves "
             "the price (§ 158 odst. 3).",
    )
    fuel_price = fields.Float(
        digits=(8, 3), help="Unit price from the purchase receipt; the "
        "average of the prices where there are several (§ 158 odst. 3). "
        "Empty uses the decree's average price of the fuel. Used when the "
        "order has no fuel lines.",
    )
    fuel_price_used = fields.Float(
        string="Fuel price applied", digits=(8, 3),
        compute="_compute_amounts", store=True,
    )
    fuel_line_ids = fields.One2many(
        "l10n.cz.travel.order.fuel", "order_id", string="Fuel",
        help="Fuel reimbursement by part of the trip, each at its own unit "
             "price and currency: for the kilometres outside the Czech "
             "Republic at the price on the foreign receipt (§ 167 zákoníku "
             "práce). Replaces the single fuel price.",
    )
    fuel_km_mismatch = fields.Boolean(compute="_compute_fuel_km_mismatch")
    advance = fields.Monetary(
        help="Requested advance. Approving the order creates it as an approved "
             "employee advance for accounting to pay out; the settlement clears "
             "it. The employer owes an advance up to the expected "
             "allowances unless it is agreed that none is given "
             "(§ 183 odst. 1).",
    )
    advance_expense_id = fields.Many2one(
        "hr.expense", string="Advance expense", readonly=True, copy=False,
    )
    # Odoo 18 approves, books and pays an expense REPORT, and the advance
    # and its clearing of hr_expense_advance_clearing live there too. The
    # order keeps pointing at the expense, as on 19.0, and reads the rest
    # off its report.
    advance_sheet_id = fields.Many2one(
        related="advance_expense_id.sheet_id", string="Advance report",
    )
    advance_state = fields.Selection(
        [
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("posted", "Posted"),
            ("in_payment", "In Payment"),
            ("paid", "Paid"),
            ("refused", "Refused"),
        ],
        string="Advance status", compute="_compute_advance_state",
    )
    advance_residual = fields.Monetary(
        related="advance_expense_id.sheet_id.clearing_residual",
        string="Advance to clear",
    )
    trip_ids = fields.One2many("l10n.cz.vehicle.trip", "travel_order_id")
    day_ids = fields.One2many("l10n.cz.travel.order.day", "order_id", copy=False)
    expense_ids = fields.One2many(
        "hr.expense", "l10n_cz_travel_order_id", string="Other costs",
        domain=[("advance", "=", False), ("l10n_cz_travel_allowance", "=", False)],
        help="Tickets, accommodation, parking and other costs of the trip, "
             "each with its receipt. They are approved with the settlement.",
    )
    expense_id = fields.Many2one(
        "hr.expense", string="Allowance expense", readonly=True, copy=False,
    )
    meal_amount = fields.Monetary(
        string="Meals and pocket money", compute="_compute_amounts", store=True,
    )
    kilometre_amount = fields.Monetary(compute="_compute_amounts", store=True)
    fuel_amount = fields.Monetary(compute="_compute_amounts", store=True)
    allowance_amount = fields.Monetary(
        string="Allowances", compute="_compute_amounts", store=True,
    )
    other_amount = fields.Monetary(
        string="Other costs total", compute="_compute_amounts", store=True,
    )
    total_amount = fields.Monetary(compute="_compute_amounts", store=True)
    amount_due = fields.Monetary(
        compute="_compute_amounts", store=True,
        help="Total less the advance: positive is paid to the employee, "
             "negative is returned by the employee. In Czech crowns it is "
             "rounded up to whole crowns either way (§ 183 odst. 3 a 5).",
    )

    @api.depends(
        "advance_expense_id.sheet_id.state",
        "advance_expense_id.sheet_id.payment_state",
    )
    def _compute_advance_state(self):
        """The advance in the words 19.0 has on the expense itself."""
        for order in self:
            sheet = order.advance_expense_id.sudo().sheet_id
            if not sheet:
                order.advance_state = False
            elif sheet.state == "cancel":
                order.advance_state = "refused"
            elif sheet.payment_state == "reversed":
                order.advance_state = "refused"
            elif sheet.payment_state in ("paid", "in_payment"):
                # "in_payment" is what Enterprise accounting shows until the
                # bank statement line is matched.
                order.advance_state = sheet.payment_state
            elif sheet.state in ("post", "done"):
                # A report is "done" as soon as anything was paid on it; an
                # advance paid in part is not paid out.
                order.advance_state = "posted"
            elif sheet.state == "approve":
                order.advance_state = "approved"
            else:
                order.advance_state = "submitted"

    @api.constrains("date_start", "date_end", "trip_kind", "border_out", "border_in")
    def _check_dates(self):
        for order in self:
            if order.date_end <= order.date_start:
                raise ValidationError(_("The return must be after the departure."))
            if order.trip_kind != "foreign":
                continue
            if not (order.border_out and order.border_in):
                raise ValidationError(
                    _("A foreign trip needs the times it leaves and returns to "
                      "the Czech Republic.")
                )
            if not (
                order.date_start <= order.border_out < order.border_in <= order.date_end
            ):
                raise ValidationError(
                    _("The time abroad must lie within the trip and leaving must "
                      "precede returning.")
                )

    @api.constrains("pocket_money_percent")
    def _check_pocket_money(self):
        for order in self:
            if not 0 <= order.pocket_money_percent <= 40:
                raise ValidationError(_("Pocket money is at most 40 % (§ 180)."))

    @api.constrains("foreign_base_percent")
    def _check_foreign_base_percent(self):
        for order in self:
            if not 75 <= order.foreign_base_percent <= 100:
                raise ValidationError(_(
                    "The base rate of foreign meals is between 75 % and "
                    "100 % of the decree's (§ 170 odst. 2)."))

    def _check_process_fields(self, vals):
        if self.env.su:
            return
        forced = PROCESS_FIELDS & set(vals)
        # The approver comes from the HR data; letting the traveller pick one
        # would let them choose who approves their own trip.
        if "manager_id" in vals and not self._is_expense_officer():
            forced.add("manager_id")
        if forced:
            raise AccessError(_(
                "%(fields)s change only through the travel order's buttons.",
                fields=", ".join(
                    self._fields[f]._description_string(self.env) for f in sorted(forced)
                ),
            ))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals = {k: v for k, v in vals.items() if not (k == "state" and v == "draft")}
            self._check_process_fields(vals)
        orders = super().create(vals_list)
        for order in orders:
            if order.name == "/":
                order.name = self.env["ir.sequence"].with_company(
                    order.company_id
                ).next_by_code("l10n.cz.travel.order") or "/"
        return orders

    def _rate(self, day=None):
        self.ensure_one()
        day = day or fields.Date.to_date(self.date_start)
        rate = self.env["l10n.cz.travel.rate"]._for_date(day)
        if not rate:
            raise UserError(_("No travel rates are valid on %(day)s.", day=day))
        return rate

    @api.depends(
        "day_ids.amount", "vehicle_mode", "vehicle_category", "trailer",
        "kilometres", "consumption", "fuel_price", "fuel_type", "advance",
        "date_start",
        "expense_ids.total_amount", "expense_ids.payment_mode",
        "fuel_line_ids.amount", "fuel_line_ids.currency_id",
    )
    def _compute_amounts(self):
        for order in self:
            costs = order.expense_ids
            own_costs = sum(
                costs.filtered(lambda e: e.payment_mode == "own_account").mapped("total_amount")
            )
            order.other_amount = sum(costs.mapped("total_amount"))
            meals = sum(order.day_ids.mapped("amount"))
            km_amount = fuel = price = 0.0
            if order.vehicle_mode == "own" and order.date_start:
                rate = order._rate()
                km_rate = {
                    "car": rate.km_car, "two_wheel": rate.km_two_wheel,
                    "truck": 2 * rate.km_car,
                }[order.vehicle_category or "car"]
                km_amount = travel_rules.kilometre_allowance(
                    order.kilometres, km_rate, order.trailer
                )
                price = order.fuel_price or rate._fuel_price(order.fuel_type)
                if order.fuel_line_ids:
                    fuel = sum(
                        travel_rules._cents(
                            line.amount * order._conversion_rate(line.currency_id)
                        )
                        for line in order.fuel_line_ids
                    )
                else:
                    fuel = travel_rules.fuel_allowance(
                        order.kilometres, order.consumption, price
                    )
            order.fuel_price_used = price if order.vehicle_mode == "own" \
                and order.date_start and not order.fuel_line_ids else 0.0
            order.meal_amount = meals
            order.kilometre_amount = km_amount
            order.fuel_amount = fuel
            order.allowance_amount = meals + km_amount + fuel
            order.total_amount = order.allowance_amount + order.other_amount
            # Costs the company paid directly are not owed to the employee.
            due = order.allowance_amount + own_costs - order.advance
            if order.currency_id.name == "CZK":
                due = travel_rules.round_up_crowns(due)
            order.amount_due = due

    @api.depends("fuel_line_ids.kilometres", "kilometres", "vehicle_mode")
    def _compute_fuel_km_mismatch(self):
        for order in self:
            lines = order.fuel_line_ids
            order.fuel_km_mismatch = bool(lines) and order.vehicle_mode == "own" and (
                round(sum(lines.mapped("kilometres")), 2) != round(order.kilometres, 2)
            )

    def _meal_abroad_default(self, day, meal):
        """Whether ``meal`` of ``day`` falls in the time abroad, by MEAL_TIMES."""
        self.ensure_one()
        if self.trip_kind != "foreign" or not (self.border_out and self.border_in):
            return False
        moment = travel_rules.TIMEZONE.localize(datetime.combine(day, MEAL_TIMES[meal]))
        moment = moment.astimezone(pytz.utc).replace(tzinfo=None)
        return self.border_out <= moment < self.border_in

    def action_compute_days(self):
        """Rebuild the calendar days, keeping meals already ticked."""
        meals = ("breakfast", "lunch", "dinner")
        for order in self:
            kept = {
                d.date: {f: d[f] for m in meals for f in (m, f"{m}_abroad")}
                for d in order.day_ids
            }
            values = []
            split = order._split_days()
            if order.trip_kind != "foreign":
                # § 163 odst. 4: two calendar days taken as one duration
                # where that earns the employee more.
                def rates_of(day):
                    rate = order._rate(day)
                    return rate.meal_5_12, rate.meal_12_18, rate.meal_18
                hours = {day: hours for day, (hours, _abroad) in split.items()}
                merged = travel_rules.merge_two_days(hours, rates_of)
                # Taken as one duration the trip is ONE row, on its first
                # day: a second row with no hours would keep its free meals
                # from reducing anything.
                split = {
                    day: (merged[day], {}) for day in split
                    if merged[day] or merged == hours}
            for day, (home_hours, abroad) in split.items():
                # The decree's amounts can change within a year, so each
                # day takes the set in force on that day.
                rate = order._rate(day)
                hours_abroad = sum(abroad.values())
                assessed, foreign_band = travel_rules.split_day(
                    home_hours, hours_abroad)
                vals = {
                    "order_id": order.id,
                    "date": day,
                    "hours": assessed,
                    "band": travel_rules.meal_band(assessed),
                    "rate": travel_rules.meal_rate(
                        assessed, rate.meal_5_12, rate.meal_12_18, rate.meal_18
                    ),
                }
                if abroad and foreign_band:
                    vals.update(order._foreign_day_values(
                        day, abroad, foreign_band))
                if day in kept:
                    vals.update(kept[day])
                else:
                    vals.update({
                        f"{meal}_abroad": bool(vals.get("foreign_band"))
                        and order._meal_abroad_default(day, meal)
                        for meal in meals
                    })
                values.append(vals)
            order.day_ids.unlink()
            self.env["l10n.cz.travel.order.day"].create(values)
            if order.trip_ids:
                order.kilometres = sum(order.trip_ids.mapped("distance"))

    def _split_days(self):
        """``{date: (home hours, {stay: hours abroad})}`` for every calendar day."""
        self.ensure_one()
        if self.trip_kind != "foreign":
            return {
                day: (hours, {})
                for day, hours in travel_rules.hours_by_local_day(
                    self.date_start, self.date_end
                ).items()
            }
        if not self.stay_ids:
            raise UserError(_("Add the countries the trip goes to."))
        stays = self.stay_ids.sorted(lambda s: (bool(s.date_arrival), s.date_arrival or s.id))
        for stay in stays[1:]:
            if not stay.date_arrival:
                raise UserError(_(
                    "Only the first country may go without an arrival time; "
                    "enter when the trip reached %(country)s.",
                    country=stay.country_id.name,
                ))
            if not self.border_out < stay.date_arrival < self.border_in:
                raise UserError(_(
                    "The arrival in %(country)s must lie between leaving and "
                    "returning to the Czech Republic.",
                    country=stay.country_id.name,
                ))
        # Keyed by country, so a country visited twice in one day adds up
        # its hours for § 170 odst. 2.
        return travel_rules.split_foreign_trip(
            self.date_start, self.date_end, self.border_out, self.border_in,
            [(stay.date_arrival or self.border_out, stay.country_id) for stay in stays],
        )

    def _conversion_date(self):
        """§ 183 odst. 2 and § 184: the Czech National Bank rate of the day
        the advance was paid out, or of the day the trip began."""
        return self.rate_date or fields.Date.to_date(self.date_start)

    def _conversion_rate(self, currency):
        """Company currency per unit of ``currency``, refusing to guess one."""
        self.ensure_one()
        company_currency = self.currency_id
        if currency == company_currency:
            return 1.0
        day = self._conversion_date()
        known = self.env["res.currency.rate"].search_count([
            ("currency_id", "=", currency.id),
            ("name", "<=", day),
            ("company_id", "in", [False, self.company_id.id]),
        ])
        if not known:
            raise UserError(_(
                "No %(currency)s exchange rate is known on %(day)s, the day "
                "the foreign allowance is converted at (§ 183 odst. 2, § 184 "
                "zákoníku práce). Activate the currency and load the Czech "
                "National Bank rates.",
                currency=currency.name, day=day,
            ))
        return currency._get_conversion_rate(
            currency, company_currency, self.company_id, day
        )

    def _foreign_day_values(self, day, abroad, band):
        """Rate and amounts of the state that decides the day
        (§ 170 odst. 2: where the employee spends most of it)."""
        self.ensure_one()
        rates = {}
        for country in abroad:
            rate = self.env["l10n.cz.travel.foreign.rate"]._for(country, day)
            if not rate:
                raise UserError(_(
                    "No foreign meal rate for %(country)s is valid on %(day)s.",
                    country=country.name, day=day,
                ))
            base = travel_rules.agreed_base(
                rate.rate, self.foreign_base_percent or 100.0)
            rates[country] = (rate, base, base * self._conversion_rate(rate.currency_id))
        country = travel_rules.decisive_country(abroad, lambda key: rates[key][2])
        rate, base, _value = rates[country]
        return {
            "hours_abroad": sum(abroad.values()),
            "foreign_band": band,
            "country_id": country.id,
            "foreign_currency_id": rate.currency_id.id,
            "foreign_base": base,
            "foreign_rate": self._conversion_rate(rate.currency_id),
            "pocket_money": travel_rules.pocket_money(
                base, band, self.pocket_money_percent
            ),
        }

    # ------------------------------------------------------------------
    # Who may do what
    # ------------------------------------------------------------------

    def _is_expense_officer(self):
        return self.env.su or self.env.user.has_group("hr_expense.group_hr_expense_user")

    def _get_cannot_approve_reason(self):
        """``{order id: reason or False}``, modelled on hr.expense's own check.

        Unlike expenses, nobody approves their own trip, not even an expense
        manager: the order is the employer's instruction to the employee.
        """
        user = self.env.user
        officer = self._is_expense_officer()
        team_approver = user.has_group("hr_expense.group_hr_expense_team_approver")
        subordinates = set()
        if team_approver and user.employee_ids:
            subordinates = set(self.env["hr.employee"].sudo().search([
                ("id", "in", self.employee_id.ids),
                ("id", "child_of", user.employee_ids.ids),
                ("id", "not in", user.employee_ids.ids),
            ]).ids)
        reasons = {}
        for order in self:
            employee = order.employee_id.sudo()
            reason = False
            if self.env.su:
                pass
            elif employee.user_id == user:
                reason = _("%(order)s: it is your own trip.", order=order.name)
            elif order.company_id not in self.env.companies:
                reason = _("%(order)s: not a company you work in.", order=order.name)
            elif not officer and user not in (
                order.manager_id
                | employee.expense_manager_id
                | employee.department_id.manager_id.user_id
            ) and employee.id not in subordinates:
                reason = _(
                    "%(order)s: you are neither its approver nor an expense officer.",
                    order=order.name,
                )
            reasons[order.id] = reason
        return reasons

    @api.depends_context("uid")
    @api.depends("employee_id", "manager_id", "company_id")
    def _compute_can_approve(self):
        reasons = self._get_cannot_approve_reason()
        for order in self:
            order.can_approve = not reasons.get(order.id)

    @api.depends_context("uid")
    @api.depends("employee_id")
    def _compute_is_traveller(self):
        officer = self._is_expense_officer()
        for order in self:
            order.is_traveller = officer or order.employee_id.sudo().user_id == self.env.user

    def _check_can_approve(self):
        reasons = [r for r in self._get_cannot_approve_reason().values() if r]
        if reasons:
            raise AccessError("\n".join(reasons))

    def _check_is_traveller_or_officer(self):
        """Submitting is for the employee who travels, or an expense officer
        acting for them."""
        if self._is_expense_officer():
            return
        for order in self:
            if order.employee_id.sudo().user_id != self.env.user:
                raise AccessError(_(
                    "%(order)s: only the employee or an expense officer can do this.",
                    order=order.name,
                ))

    def _check_state(self, *states):
        for order in self:
            if order.state not in states:
                raise UserError(_(
                    "%(order)s is %(state)s; this step is not available.",
                    order=order.name,
                    state=dict(self._fields["state"]._description_selection(self.env))[order.state],
                ))

    def _default_approver(self):
        """The expense approver, the department manager or the manager, as
        hr.expense resolves it, never the employee themself."""
        self.ensure_one()
        employee = self.employee_id.sudo()
        candidates = (
            employee.expense_manager_id,
            employee.department_id.manager_id.user_id,
            employee.parent_id.user_id,
        )
        for user in candidates:
            user = user - employee.user_id
            if user:
                return user
        return self.env["res.users"]

    def write(self, vals):
        self._check_process_fields(vals)
        if not (self.env.su):
            changed = {
                field for field in vals
                if field in self._fields
                and not field.startswith(("message_", "activity_"))
            }
            for order in self:
                if order.state == "draft":
                    continue
                allowed = set()
                if order.state == "approved" and (
                    self._is_expense_officer()
                    or order.employee_id.sudo().user_id == self.env.user
                ):
                    allowed = ACTUAL_FIELDS
                if self._is_expense_officer() and order.state in ("submitted", "reported"):
                    allowed = allowed | {"manager_id"}
                blocked = changed - allowed
                if blocked:
                    raise UserError(_(
                        "%(order)s is no longer a draft; %(fields)s cannot be "
                        "changed. Reset it to draft first.",
                        order=order.name,
                        fields=", ".join(
                            self._fields[f]._description_string(self.env) for f in sorted(blocked)
                        ),
                    ))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_drafts(self):
        for order in self:
            if order.state not in ("draft", "cancel"):
                raise UserError(_(
                    "%(order)s can only be deleted as a draft or once cancelled.",
                    order=order.name,
                ))

    def _set_state(self, vals):
        # sudo, not a context flag: a client can send any context, never sudo.
        return self.sudo().write(vals)

    def _deadline_calendar(self):
        self.ensure_one()
        return self.employee_id.sudo().resource_calendar_id or self.company_id.resource_calendar_id

    # ------------------------------------------------------------------
    # The process: order before the trip, settlement after it
    # ------------------------------------------------------------------

    def action_submit(self):
        """Send the order to the approver."""
        self._check_state("draft", "refused")
        self._check_is_traveller_or_officer()
        for order in self:
            # The approver sees what the trip is expected to cost.
            order.sudo().action_compute_days()
            approver = order.manager_id or order._default_approver()
            order._set_state({"state": "submitted", "manager_id": approver.id})
            if approver:
                order.activity_schedule(
                    "l10n_cz_vehicle_logbook.mail_act_travel_order_approval",
                    user_id=approver.id,
                    date_deadline=fields.Date.to_date(order.date_start),
                )

    def action_approve(self):
        """The employer sets the trip's conditions in writing, before it
        (§ 153 odst. 1)."""
        self._check_state("submitted")
        self._check_can_approve()
        for order in self:
            if not order.day_ids:
                order.sudo().action_compute_days()
            calendar = order._deadline_calendar()
            order._set_state({
                "state": "approved",
                "planned_date_start": order.date_start,
                "planned_date_end": order.date_end,
                "approved_by_id": self.env.user.id,
                "approval_date": fields.Datetime.now(),
                "report_deadline": _working_days_after(
                    calendar, order.date_end, SETTLEMENT_DEADLINE_DAYS
                ),
            })
            order.activity_feedback(["l10n_cz_vehicle_logbook.mail_act_travel_order_approval"])
            if order.currency_id.compare_amounts(order.advance, 0.0) > 0:
                order._create_advance()
            employee_user = order.employee_id.sudo().user_id
            if employee_user:
                order.activity_schedule(
                    "l10n_cz_vehicle_logbook.mail_act_travel_order_report",
                    user_id=employee_user.id,
                    date_deadline=order.report_deadline,
                )

    def action_refuse(self):
        """Refuse the order, or send a settlement back for correction."""
        self._check_state("submitted", "reported")
        self._check_can_approve()
        for order in self:
            if order.state == "submitted":
                order._set_state({"state": "refused"})
                order.activity_unlink(["l10n_cz_vehicle_logbook.mail_act_travel_order_approval"])
                order.message_post(body=_("Travel order refused."))
            else:
                order._set_state({"state": "approved", "reported_date": False})
                order.activity_unlink(["l10n_cz_vehicle_logbook.mail_act_travel_order_settlement"])
                order.message_post(body=_("Settlement returned for correction."))
                employee_user = order.employee_id.sudo().user_id
                if employee_user:
                    order.activity_schedule(
                        "l10n_cz_vehicle_logbook.mail_act_travel_order_report",
                        user_id=employee_user.id,
                        date_deadline=order.report_deadline or fields.Date.today(),
                    )

    def action_draft(self):
        """Back to draft: the employee withdraws a submitted or refused order;
        an approved one only an expense officer reopens, before its advance
        is booked."""
        self._check_state("submitted", "refused", "approved", "cancel")
        if self.filtered(lambda o: o.state in ("approved", "cancel")):
            if not self._is_expense_officer():
                raise AccessError(_(
                    "Only an expense officer can reopen an approved or cancelled order."
                ))
        else:
            self._check_is_traveller_or_officer()
        self._drop_advance()
        self._set_state({
            "state": "draft", "approved_by_id": False, "approval_date": False,
            "planned_date_start": False, "planned_date_end": False,
            "report_deadline": False,
        })
        self.activity_unlink([
            "l10n_cz_vehicle_logbook.mail_act_travel_order_approval",
            "l10n_cz_vehicle_logbook.mail_act_travel_order_report",
        ])

    def action_cancel(self):
        """The trip does not take place. Once the advance is booked, settle
        the order with no days instead, so the advance is returned."""
        self._check_state("draft", "submitted", "approved", "refused")
        if self.filtered(lambda o: o.state == "approved"):
            self._check_can_approve()
        else:
            self._check_is_traveller_or_officer()
        self._drop_advance()
        self._set_state({"state": "cancel"})
        self.activity_unlink([
            "l10n_cz_vehicle_logbook.mail_act_travel_order_approval",
            "l10n_cz_vehicle_logbook.mail_act_travel_order_report",
        ])

    def action_submit_settlement(self):
        """After the trip: the actual times, meals and costs go to the approver
        (§ 183 odst. 3), who has 10 working days to settle (odst. 5)."""
        self._check_state("approved")
        self._check_is_traveller_or_officer()
        for order in self:
            order.action_compute_days()
            now = fields.Datetime.now()
            order._set_state({"state": "reported", "reported_date": now})
            order.activity_feedback(["l10n_cz_vehicle_logbook.mail_act_travel_order_report"])
            approver = order.manager_id or order.approved_by_id
            if approver:
                order.activity_schedule(
                    "l10n_cz_vehicle_logbook.mail_act_travel_order_settlement",
                    user_id=approver.id,
                    date_deadline=_working_days_after(
                        order._deadline_calendar(), now, SETTLEMENT_DEADLINE_DAYS
                    ),
                )

    def action_settle(self):
        """Approve the settlement: the allowances and the other costs become
        approved expenses, clearing the advance when one was paid.

        On Odoo 18 they go into one approved expense report per "paid by":
        what the employee paid, with the allowances, clears the advance;
        what the company paid directly is a report of its own, since a
        report cannot mix the two."""
        self._check_state("reported")
        self._check_can_approve()
        product = self.env.ref("l10n_cz_vehicle_logbook.product_travel_settlement")
        for order in self:
            advance = order._advance_to_clear()
            expenses = order.expense_ids.sudo()
            if expenses.filtered(lambda e: e.state != "draft"):
                raise UserError(_(
                    "%(order)s: the other costs must still be drafts; they are "
                    "approved here, with the settlement.",
                    order=order.name,
                ))
            if order.currency_id.compare_amounts(order.allowance_amount, 0.0) > 0:
                allowance = self.env["hr.expense"].sudo().create({
                    "name": _("%(order)s travel allowances", order=order.name),
                    "description": order._allowance_description(),
                    "employee_id": order.employee_id.id,
                    "company_id": order.company_id.id,
                    "product_id": product.id,
                    "payment_mode": "own_account",
                    "date": fields.Date.to_date(order.date_end),
                    "total_amount_currency": order.allowance_amount,
                    "tax_ids": [(5, 0, 0)],
                    "l10n_cz_travel_order_id": order.id,
                    "l10n_cz_travel_allowance": True,
                })
                order._set_state({"expense_id": allowance.id})
                expenses |= allowance
            order._approve_settlement_reports(expenses, advance)
            order._set_state({
                "state": "settled",
                "settled_by_id": self.env.user.id,
                "settlement_date": fields.Datetime.now(),
            })
            order.activity_feedback(["l10n_cz_vehicle_logbook.mail_act_travel_order_settlement"])
            if advance and order.currency_id.compare_amounts(order.amount_due, 0.0) < 0:
                order.message_post(body=_(
                    "The employee returns %(amount)s of the advance %(advance)s; "
                    "record it with Return Advance once the clearing is posted.",
                    amount=order.currency_id.format(-order.amount_due),
                    advance=advance.display_name,
                ))

    def _approve_settlement_reports(self, expenses, advance_sheet):
        """One approved expense report per "paid by" for the settlement."""
        self.ensure_one()
        Sheet = self.env["hr.expense.sheet"].sudo().with_company(self.company_id)
        own = expenses.filtered(lambda e: e.payment_mode == "own_account")
        for group in (own, expenses - own):
            if not group:
                continue
            values = {
                "name": _("%(order)s settlement", order=self.name),
                "employee_id": self.employee_id.id,
                "company_id": self.company_id.id,
                "expense_line_ids": [(6, 0, group.ids)],
            }
            if advance_sheet and group == own:
                values["advance_sheet_id"] = advance_sheet.id
            sheet = Sheet.create(values)
            sheet.action_submit_sheet()
            sheet._do_approve()

    def action_open_expenses(self):
        """The expense reports of the order: on Odoo 18 that is where the
        advance and the settlement are posted, paid and returned."""
        self.ensure_one()
        expenses = self.advance_expense_id | self.expense_id | self.expense_ids
        sheets = expenses.sudo().sheet_id
        if not sheets:
            return {
                "type": "ir.actions.act_window",
                "name": _("Expenses of %(order)s", order=self.name),
                "res_model": "hr.expense",
                "view_mode": "list,form",
                "domain": [("id", "in", expenses.ids)],
            }
        return {
            "type": "ir.actions.act_window",
            "name": _("Expense reports of %(order)s", order=self.name),
            "res_model": "hr.expense.sheet",
            "view_mode": "list,form",
            "domain": [("id", "in", sheets.ids)],
        }

    # ------------------------------------------------------------------
    # The advance
    # ------------------------------------------------------------------

    def _create_advance(self):
        """An approved employee advance for accounting to post and pay."""
        self.ensure_one()
        if self.advance_expense_id:
            return
        product = self.env.ref("hr_expense_advance_clearing.product_emp_advance")
        account = product.with_company(self.company_id).property_account_expense_id
        if not account:
            raise UserError(_(
                "The Employee Advance product has no account for %(company)s. "
                "Set it (account 335000 in the Czech chart, with Allow "
                "Reconciliation) before approving an order with an advance.",
                company=self.company_id.name,
            ))
        advance = self.env["hr.expense"].sudo().with_company(self.company_id).create({
            "name": _("Advance %(order)s", order=self.name),
            "employee_id": self.employee_id.id,
            "company_id": self.company_id.id,
            "product_id": product.id,
            "account_id": account.id,
            "advance": True,
            "payment_mode": "own_account",
            "date": fields.Date.context_today(self),
            "total_amount_currency": self.advance,
            "tax_ids": [(5, 0, 0)],
            "l10n_cz_travel_order_id": self.id,
        })
        sheet = self.env["hr.expense.sheet"].sudo().with_company(
            self.company_id
        ).create({
            "name": advance.name,
            "employee_id": self.employee_id.id,
            "company_id": self.company_id.id,
            "advance": True,
            "expense_line_ids": [(6, 0, advance.ids)],
        })
        sheet.action_submit_sheet()
        sheet._do_approve()
        self._set_state({"advance_expense_id": advance.id})

    def _drop_advance(self):
        """Withdraw an advance that is not booked yet."""
        for order in self:
            advance = order.advance_expense_id.sudo()
            if not advance or advance.state == "refused":
                continue
            sheet = advance.sheet_id
            # Odoo 18 drafts the entry at approval; booked is posted.
            if sheet.account_move_ids.filtered(lambda m: m.state != "draft"):
                raise UserError(_(
                    "%(order)s: the advance %(advance)s is already booked. "
                    "Settle the order instead, with no days if the trip did "
                    "not take place, so the advance is returned.",
                    order=order.name, advance=advance.display_name,
                ))
            if sheet:
                sheet._do_refuse(
                    _("Travel order %(order)s withdrawn", order=order.name))
            else:
                advance.unlink()
            order._set_state({"advance_expense_id": False})

    def _advance_to_clear(self):
        """The report of the paid advance the settlement clears, or nothing."""
        self.ensure_one()
        advance = self.advance_expense_id.sudo()
        Sheet = self.env["hr.expense.sheet"]
        if not advance or self.advance_state in (False, "refused"):
            return Sheet
        if self.advance_state not in ("in_payment", "paid"):
            raise UserError(_(
                "%(order)s: the advance %(advance)s is not paid out yet. Pay it, "
                "or have it refused if it was never handed over, before "
                "approving the settlement.",
                order=self.name, advance=advance.display_name,
            ))
        sheet = advance.sheet_id
        if self.currency_id.is_zero(sheet.clearing_residual):
            return Sheet
        return sheet

    def _allowance_description(self):
        self.ensure_one()
        fmt = self.currency_id.format
        lines = [_("Meal allowance and pocket money: %(amount)s", amount=fmt(self.meal_amount))]
        if self.vehicle_mode == "own":
            lines += [
                _("Kilometre allowance, %(km)s km: %(amount)s",
                  km=self.kilometres, amount=fmt(self.kilometre_amount)),
                _("Fuel: %(amount)s", amount=fmt(self.fuel_amount)),
            ]
        return "\n".join(lines)



class L10nCzTravelOrderLineMixin(models.AbstractModel):
    """Day and country lines follow the order: editable while it is a draft
    or, for the trip as it went, approved."""
    _name = "l10n.cz.travel.order.line.mixin"
    _description = "Travel order line editability"

    def _check_order_editable(self, orders):
        if self.env.su:
            return
        officer = self.env.user.has_group("hr_expense.group_hr_expense_user")
        for order in orders:
            traveller = officer or order.employee_id.sudo().user_id == self.env.user
            if order.state not in ("draft", "approved") or (
                order.state == "approved" and not traveller
            ):
                raise UserError(_(
                    "%(order)s is no longer a draft; its days and countries "
                    "cannot be changed.",
                    order=order.name,
                ))

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        self._check_order_editable(records.order_id)
        return records

    def write(self, vals):
        self._check_order_editable(self.order_id)
        res = super().write(vals)
        if "order_id" in vals:
            self._check_order_editable(self.order_id)
        return res

    @api.ondelete(at_uninstall=False)
    def _unlink_when_order_editable(self):
        self._check_order_editable(self.order_id)


class L10nCzTravelOrderDay(models.Model):
    _name = "l10n.cz.travel.order.day"
    _inherit = ["l10n.cz.travel.order.line.mixin"]
    _description = "Travel order calendar day"
    _order = "date"

    order_id = fields.Many2one("l10n.cz.travel.order", required=True, ondelete="cascade")
    currency_id = fields.Many2one(related="order_id.currency_id")
    date = fields.Date(required=True)
    hours = fields.Float(
        string="Hours in the Czech Republic", readonly=True,
        help="The hours the domestic stravné is assessed on: the time "
             "inside the country, and the time abroad that earns no foreign "
             "allowance (§ 170 odst. 4).")
    band = fields.Integer(readonly=True)
    hours_abroad = fields.Float(readonly=True)
    foreign_band = fields.Integer(
        readonly=True,
        help="1 a third of the base rate, 2 two thirds, 3 the base rate "
             "(§ 170 odst. 3).")
    country_id = fields.Many2one("res.country", readonly=True)
    foreign_currency_id = fields.Many2one("res.currency", readonly=True)
    foreign_base = fields.Float(string="Base rate", digits=(10, 2), readonly=True)
    foreign_rate = fields.Float(
        string="Exchange rate", digits=(16, 8), readonly=True,
        help="Company currency per unit: the Czech National Bank rate of "
             "the day the advance was paid out or the trip began "
             "(§ 183 odst. 2, § 184).",
    )
    pocket_money = fields.Float(digits=(10, 2), readonly=True)
    breakfast_abroad = fields.Boolean(
        help="The free breakfast was provided abroad, so it cuts the foreign "
             "allowance (§ 170 odst. 5) and not the domestic one "
             "(§ 163 odst. 2).",
    )
    lunch_abroad = fields.Boolean(
        help="The free lunch was provided abroad, so it cuts the foreign "
             "allowance (§ 170 odst. 5) and not the domestic one "
             "(§ 163 odst. 2).",
    )
    dinner_abroad = fields.Boolean(
        help="The free dinner was provided abroad, so it cuts the foreign "
             "allowance (§ 170 odst. 5) and not the domestic one "
             "(§ 163 odst. 2).",
    )
    foreign_amount = fields.Float(
        string="Foreign meals", digits=(10, 2), compute="_compute_amount", store=True,
    )
    rate = fields.Float(digits=(8, 2), readonly=True)
    breakfast = fields.Boolean(string="Free breakfast")
    lunch = fields.Boolean(string="Free lunch")
    dinner = fields.Boolean(string="Free dinner")
    amount = fields.Monetary(compute="_compute_amount", store=True)

    @api.depends(
        "rate", "band", "breakfast", "lunch", "dinner", "breakfast_abroad",
        "lunch_abroad", "dinner_abroad", "foreign_band", "foreign_base",
        "foreign_rate", "pocket_money",
    )
    def _compute_amount(self):
        """Each free meal cuts the allowance of the part of the day where
        it was provided, by 70 %, 35 % or 25 % of it, and each part only
        down to zero (§ 163 odst. 2, § 170 odst. 5)."""
        for day in self:
            free = (day.breakfast, day.lunch, day.dinner)
            abroad_flags = (
                day.breakfast_abroad, day.lunch_abroad, day.dinner_abroad)
            has_foreign = bool(day.foreign_band)
            home_meals = sum(
                1 for f, a in zip(free, abroad_flags)
                if f and not (has_foreign and a))
            away_meals = sum(
                1 for f, a in zip(free, abroad_flags)
                if f and has_foreign and a)
            domestic = travel_rules.meal_allowance(
                day.rate, day.band, home_meals)
            foreign = travel_rules.foreign_meal_allowance(
                day.foreign_base, day.foreign_band, away_meals
            ) if has_foreign else 0.0
            day.foreign_amount = foreign
            day.amount = domestic + travel_rules._cents(
                (foreign + day.pocket_money) * (day.foreign_rate or 1.0)
            )


class L10nCzTravelOrderStay(models.Model):
    _name = "l10n.cz.travel.order.stay"
    _inherit = ["l10n.cz.travel.order.line.mixin"]
    _description = "Country visited on a foreign trip"
    _order = "date_arrival, id"

    order_id = fields.Many2one("l10n.cz.travel.order", required=True, ondelete="cascade")
    country_id = fields.Many2one("res.country", required=True)
    date_arrival = fields.Datetime(
        string="Arrival",
        help="When the trip enters this country. Empty on the first country "
             "means the moment it leaves the Czech Republic.",
    )


class L10nCzTravelOrderFuel(models.Model):
    """One part of the trip's fuel at one unit price (§ 158, § 167)."""
    _name = "l10n.cz.travel.order.fuel"
    _inherit = ["l10n.cz.travel.order.line.mixin"]
    _description = "Travel order fuel line"
    _order = "sequence, id"

    order_id = fields.Many2one("l10n.cz.travel.order", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    abroad = fields.Boolean(
        help="Kilometres driven outside the Czech Republic, reimbursed in "
             "the foreign currency at the price proven (§ 167).",
    )
    kilometres = fields.Float(required=True)
    unit_price = fields.Float(
        digits=(8, 3), required=True,
        help="From the purchase receipt; the average where there are "
             "several (§ 158 odst. 3). Abroad the employer may accept the "
             "employee's statement of the price where a receipt is missing "
             "for serious reasons (§ 167).",
    )
    currency_id = fields.Many2one(
        "res.currency", required=True,
        default=lambda self: self.env.company.currency_id,
        help="The currency of the receipt. Converted at the Czech National "
             "Bank rate of the day the advance was paid out or the trip "
             "began (§ 183 odst. 2, § 184).",
    )
    amount = fields.Float(
        digits=(10, 2), compute="_compute_amount", store=True,
        help="In the line's currency.",
    )

    @api.depends("kilometres", "unit_price", "order_id.consumption")
    def _compute_amount(self):
        for line in self:
            line.amount = travel_rules.fuel_allowance(
                line.kilometres, line.order_id.consumption, line.unit_price
            )
