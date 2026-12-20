# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Statutory arithmetic of business trips (zákon č. 262/2006 Sb., zákoník
práce, část sedmá, hlava II: the employer outside the public sector).

Kept free of the ORM so the rules can be read and tested on their own.
"""

import math
from datetime import timedelta

import pytz

from odoo.tools import float_round


def _cents(value):
    """Half-up to the haléř; ``round`` would turn 35.995 into 35.99."""
    return float_round(value, precision_digits=2)


TIMEZONE = pytz.timezone("Europe/Prague")

#: § 163 odst. 2 and § 170 odst. 5: what ONE free meal takes off the
#: allowance of the day, as a share of that allowance, keyed by how much of
#: the full allowance the day earns (1 = the lowest band, 3 = the full
#: one). "Až o hodnotu": the highest cut applies unless the employer set a
#: lower one before the trip (§ 163 odst. 3).
FREE_MEAL_CUT = {1: 0.70, 2: 0.35, 3: 0.25}


def hours_by_local_day(start_utc, end_utc):
    """Split a naive-UTC interval at Czech local midnights: ``{date: hours}``."""
    start = pytz.utc.localize(start_utc).astimezone(TIMEZONE)
    end = pytz.utc.localize(end_utc).astimezone(TIMEZONE)
    result = {}
    cursor = start
    while cursor < end:
        next_day = TIMEZONE.localize(
            cursor.replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
            + timedelta(days=1)
        )
        stop = min(next_day, end)
        result[cursor.date()] = (stop - cursor).total_seconds() / 3600.0
        cursor = stop
    return result


def meal_band(hours):
    """§ 163 odst. 1: 0 under 5 hours, 1 for 5 to 12, 2 for over 12 to 18,
    3 for over 18."""
    if hours < 5:
        return 0
    if hours <= 12:
        return 1
    if hours <= 18:
        return 2
    return 3


def meal_rate(hours, rate_5_12, rate_12_18, rate_18):
    """§ 163 odst. 1: the stravné of one calendar day."""
    return (0.0, rate_5_12, rate_12_18, rate_18)[meal_band(hours)]


def meal_allowance(rate, band, free_meals=0):
    """§ 163 odst. 2: each free meal takes 70 %, 35 % or 25 % of the
    stravné, by the band of the day; never below zero."""
    if not band or not rate:
        return 0.0
    cut = FREE_MEAL_CUT[band] * int(free_meals)
    return max(0.0, _cents(rate * (1.0 - cut)))


def merge_two_days(hours_by_day, rates_of):
    """§ 163 odst. 4: a trip that falls into two calendar days is taken as
    one duration where that is better for the employee.

    ``rates_of(day)`` gives ``(rate_5_12, rate_12_18, rate_18)`` of a day.
    Returns the hours to assess per day: unchanged, or all on the first day.
    Only for a trip inside the country (§ 166 odst. 1 leaves odst. 4 out of
    a foreign trip).
    """
    if len(hours_by_day) != 2:
        return dict(hours_by_day)
    first, second = sorted(hours_by_day)
    apart = (meal_rate(hours_by_day[first], *rates_of(first))
             + meal_rate(hours_by_day[second], *rates_of(second)))
    total = hours_by_day[first] + hours_by_day[second]
    together = meal_rate(total, *rates_of(first))
    if together > apart:
        return {first: total, second: 0.0}
    return dict(hours_by_day)


def _clip(start, end, lower, upper):
    """The part of ``[start, end)`` inside ``[lower, upper)``, or None."""
    start, end = max(start, lower), min(end, upper)
    return (start, end) if start < end else None


def split_foreign_trip(start_utc, end_utc, border_out, border_in, stays):
    """Hours of each Czech calendar day, at home and per country abroad.

    ``stays`` is ``[(arrival_utc, key), ...]``: the trip is in country ``key``
    from its arrival until the next arrival, the first from ``border_out``
    and the last until ``border_in`` (§ 154: the crossing of the Czech
    border, or the departure and arrival of the flight, decides). Returns
    ``{date: (home_hours, {key: hours})}``.
    """
    days = {day: [hours, {}] for day, hours in hours_by_local_day(start_utc, end_utc).items()}
    stays = sorted(stays, key=lambda stay: stay[0])
    for index, (arrival, key) in enumerate(stays):
        lower = border_out if index == 0 else arrival
        upper = stays[index + 1][0] if index + 1 < len(stays) else border_in
        span = _clip(lower, upper, border_out, border_in)
        if not span:
            continue
        for day, hours in hours_by_local_day(*span).items():
            entry = days.setdefault(day, [0.0, {}])
            entry[1][key] = entry[1].get(key, 0.0) + hours
            entry[0] -= hours
    return {day: (max(0.0, home), abroad) for day, (home, abroad) in days.items()}


def decisive_country(hours_by_country, value_of):
    """§ 170 odst. 2: the state where the employee spends most of the day.
    The act does not say what a tie does; the better rate for the employee
    is taken."""
    return max(
        hours_by_country,
        key=lambda key: (round(hours_by_country[key], 6), value_of(key)),
    )


def foreign_band(hours_abroad, home_hours):
    """§ 170 odst. 3: 3 for over 18 hours abroad in the day (the base rate),
    2 for over 12 to 18 (two thirds), 1 for a third, 0 for nothing.

    A third needs at least 1 hour abroad; but more than 5 hours where the
    part of the day inside the country earns a domestic stravné of its own.
    """
    if hours_abroad > 18:
        return 3
    if hours_abroad > 12:
        return 2
    if home_hours >= 5:
        return 1 if hours_abroad > 5 else 0
    return 1 if hours_abroad >= 1 else 0


def split_day(home_hours, hours_abroad):
    """``(domestic hours to assess, foreign band)`` of one calendar day.

    § 170 odst. 4: time abroad that earns no zahraniční stravné is added to
    the time that decides the domestic one.
    """
    band = foreign_band(hours_abroad, home_hours)
    if band:
        return home_hours, band
    return home_hours + hours_abroad, 0


FOREIGN_SHARE = {0: 0.0, 1: 1.0 / 3.0, 2: 2.0 / 3.0, 3: 1.0}


def foreign_band_amount(base, band):
    """§ 170 odst. 3: the base rate, two thirds or a third of it."""
    return _cents(base * FOREIGN_SHARE[band])


def foreign_meal_allowance(base, band, free_meals=0):
    """§ 170 odst. 3 a 5: the band amount less 70 % (a third), 35 % (two
    thirds) or 25 % (the base rate) of it for each free meal."""
    if not band:
        return 0.0
    amount = foreign_band_amount(base, band)
    cut = FREE_MEAL_CUT[band] * int(free_meals)
    return max(0.0, _cents(amount * (1.0 - cut)))


def pocket_money(base, band, percent):
    """§ 180: up to 40 % of the zahraniční stravné under § 170 odst. 3, the
    band amount before any free meal is taken off."""
    return _cents(foreign_band_amount(base, band) * percent / 100.0)


def agreed_base(decree_base, percent):
    """§ 170 odst. 2: a base rate the employer set before the trip, in whole
    currency units and at least 75 % of the decree's."""
    if percent >= 100:
        return decree_base
    return float(math.ceil(decree_base * percent / 100.0 - 1e-9))


def kilometre_allowance(kilometres, rate, trailer=False):
    """§ 157 odst. 3 a 4: the basic rate for each kilometre; a trailer adds
    at least 15 %."""
    return _cents(kilometres * rate * (1.15 if trailer else 1.0))


def fuel_allowance(kilometres, consumption_per_100, unit_price):
    """§ 158 odst. 2: the price of the fuel times the fuel used."""
    return _cents(kilometres * consumption_per_100 / 100.0 * unit_price)


def round_up_crowns(amount):
    """§ 183 odst. 3 a 5: what is paid out, or returned, in Czech currency
    is rounded up to whole crowns. Away from zero, so that a payment and a
    return are both rounded the way the act names."""
    whole = math.ceil(abs(amount) - 1e-9)
    return float(whole if amount >= 0 else -whole)
