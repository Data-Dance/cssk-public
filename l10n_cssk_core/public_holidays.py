# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Slovak and Czech days of rest, and the working day a deadline moves to.

Pure Python, no models: the filings of every l10n_cssk module compute their
deadlines through :func:`next_working_day`, and ``l10n_cssk_public_holidays``
generates the OCA public holiday calendar from the same rule tables, so the
two can never disagree.

Days of rest
------------
Only days of rest (dni pracovného pokoja / dny pracovního klidu) count. A
pamätný deň (SK § 3) or významný den (CZ § 4) is a working day, and so is a
Slovak štátny sviatok that the law takes out of the days of rest (§ 2 ods. 3:
1 September from 2024, 17 November from 1. 11. 2025; 28 October never was
one).

* SK: zákon č. 241/1993 Z. z. o štátnych sviatkoch, dňoch pracovného pokoja
  a pamätných dňoch, §§ 1 and 2, as in force from 29. 10. 2026 (last amended
  by 256/2026 Z. z., which added a pamätný deň only). The year-specific
  changes: 8 May a day of rest since 201/1996 Z. z. (from 1997); 17 November
  since 442/2001 Z. z. (from 2001) until 261/2025 Z. z. (last in 2024);
  1 September until 530/2023 Z. z. (last in 2023); § 4b (261/2025 Z. z.):
  "V roku 2026 nie sú sviatky uvedené v § 2 ods. 2 písm. e) a j) dňami
  pracovného pokoja" — 15 September and 8 May are working days in 2026 only.
  Consolidated versions: https://static.slov-lex.sk/static/SK/ZZ/1993/241/
* CZ: zákon č. 245/2000 Sb. o státních svátcích, o ostatních svátcích,
  o významných dnech a o dnech pracovního klidu, §§ 1 to 3 (version of
  13. 5. 2026). § 3: "Státní svátky a ostatní svátky jsou dny pracovního
  klidu". Velký pátek is an ostatní svátek since 359/2015 Sb. (from 2016).
  28 September exists since the act itself (2000).

The deadline rule
-----------------
* SK: § 27 ods. 4 zákona č. 563/2009 Z. z. (daňový poriadok): "Ak koniec
  lehoty pripadne na sobotu, nedeľu alebo deň pracovného pokoja, posledným
  dňom lehoty je najbližší nasledujúci pracovný deň."
* CZ: § 33 odst. 4 zákona č. 280/2009 Sb. (daňový řád): "Připadne-li
  poslední den lhůty na sobotu, neděli nebo svátek, je posledním dnem lhůty
  nejblíže následující pracovní den". A "svátek" there is a státní or
  ostatní svátek of 245/2000 Sb., i.e. a day of rest; a významný den is not.

Neither applies to a deadline that EU law fixes: the OSS return is due at the
end of the month after the quarter even on a weekend (Art. 369f of the VAT
Directive; the Commission's OSS portal says so expressly).

Maintenance: a change of either act is a new row, or a new ``to_year`` /
skipped year on an existing one, plus a test for the year it starts in.
"""
from datetime import date, datetime, timedelta
from functools import lru_cache

#: Countries whose days of rest are known here.
COUNTRIES = ("SK", "CZ")

# (month, day, name, from_year, to_year, skipped_years)
# from_year / to_year are inclusive bounds; None means open.
SK_FIXED = [
    (1, 1, "Deň vzniku Slovenskej republiky", None, None, ()),
    (1, 6, "Zjavenie Pána (Traja králi)", None, None, ()),
    (5, 1, "Sviatok práce", None, None, ()),
    (5, 8, "Deň víťazstva nad fašizmom", 1997, None, (2026,)),
    (7, 5, "Sviatok svätého Cyrila a svätého Metoda", None, None, ()),
    (8, 29, "Výročie Slovenského národného povstania", None, None, ()),
    (9, 1, "Deň Ústavy Slovenskej republiky", None, 2023, ()),
    (9, 15, "Sedembolestná Panna Mária", None, None, (2026,)),
    (11, 1, "Sviatok všetkých svätých", None, None, ()),
    (11, 17, "Deň boja za slobodu a demokraciu", 2001, 2024, ()),
    (12, 24, "Štedrý deň", None, None, ()),
    (12, 25, "Prvý sviatok vianočný", None, None, ()),
    (12, 26, "Druhý sviatok vianočný", None, None, ()),
]
# (offset from Easter Sunday, name, from_year)
SK_EASTER = [(-2, "Veľký piatok", None), (1, "Veľkonočný pondelok", None)]

CZ_FIXED = [
    (1, 1, "Den obnovy samostatného českého státu, Nový rok", None, None, ()),
    (5, 1, "Svátek práce", None, None, ()),
    (5, 8, "Den vítězství", None, None, ()),
    (7, 5, "Den slovanských věrozvěstů Cyrila a Metoděje", None, None, ()),
    (7, 6, "Den upálení mistra Jana Husa", None, None, ()),
    (9, 28, "Den české státnosti", 2000, None, ()),
    (10, 28, "Den vzniku samostatného československého státu", None, None, ()),
    (11, 17, "Den boje za svobodu a demokracii", None, None, ()),
    (12, 24, "Štědrý den", None, None, ()),
    (12, 25, "1. svátek vánoční", None, None, ()),
    (12, 26, "2. svátek vánoční", None, None, ()),
]
CZ_EASTER = [(-2, "Velký pátek", 2016), (1, "Velikonoční pondělí", None)]

RULES = {
    "SK": (SK_FIXED, SK_EASTER),
    "CZ": (CZ_FIXED, CZ_EASTER),
}


def easter_sunday(year):
    """Gregorian Easter Sunday (Meeus/Jones/Butcher)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    L = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * L) // 451
    month, day = divmod(h + L - 7 * m + 114, 31)
    return date(year, month, day + 1)


def _check_country(country_code):
    if country_code not in RULES:
        raise ValueError(
            "No days of rest are known for country %r, only for %s."
            % (country_code, ", ".join(COUNTRIES)))


def days_of_rest(country_code, year):
    """Return [(date, name, variable)] of the days of rest for one year.

    ``variable`` is True for the days that move with Easter. Sundays are
    days of rest too, but are not listed: they are not holidays.
    """
    _check_country(country_code)
    fixed, easter = RULES[country_code]
    out = []
    for month, day, name, from_year, to_year, skipped in fixed:
        if (from_year and year < from_year or to_year and year > to_year
                or year in skipped):
            continue
        out.append((date(year, month, day), name, False))
    sunday = easter_sunday(year)
    for offset, name, from_year in easter:
        if from_year and year < from_year:
            continue
        out.append((sunday + timedelta(days=offset), name, True))
    return sorted(out)


@lru_cache(maxsize=256)
def _holiday_dates(country_code, year):
    return frozenset(day for day, _name, _variable
                     in days_of_rest(country_code, year))


def _to_date(day):
    """A ``date`` from a date, a datetime or an ISO date string: a datetime
    would compare unequal to every holiday date."""
    if isinstance(day, str):
        return date.fromisoformat(day[:10])
    if isinstance(day, datetime):
        return day.date()
    return day


def is_public_holiday(day, country_code):
    """Whether ``day`` is a holiday that is a day of rest in the country."""
    _check_country(country_code)
    day = _to_date(day)
    return day in _holiday_dates(country_code, day.year)


def is_working_day(day, country_code):
    """Neither a Saturday, a Sunday nor a day of rest of the country."""
    day = _to_date(day)
    return day.weekday() < 5 and not is_public_holiday(day, country_code)


def next_working_day(day, country_code):
    """The first working day on or after ``day`` in the country.

    The last day of a tax deadline that falls on a Saturday, a Sunday or a
    day of rest moves to it: SK § 27 ods. 4 zák. 563/2009 Z. z., CZ § 33
    odst. 4 zák. 280/2009 Sb. (see the module docstring for the wording).
    ``day`` itself is returned when it is a working day; a datetime or an
    ISO string comes back as a ``date``. Falsy in, the same value out, so a
    compute can pass an unset date straight through.
    """
    if not day:
        return day
    _check_country(country_code)
    day = _to_date(day)
    while not is_working_day(day, country_code):
        day += timedelta(days=1)
    return day
