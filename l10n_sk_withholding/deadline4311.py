# Copyright 2026 votrelec
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Regular §43(11) deadline, including §27(4) days of rest."""

from datetime import date

from odoo.addons.l10n_cssk_core.public_holidays import next_working_day


def regular_deadline(period):
    """The 15th of the following month, moved to the next working day.

    § 27 ods. 4 zák. 563/2009 Z. z.: "Ak koniec lehoty pripadne na sobotu,
    nedeľu alebo deň pracovného pokoja, posledným dňom lehoty je najbližší
    nasledujúci pracovný deň." The days of rest are those of 241/1993 Z. z.
    for the year (15 September is a working day in 2026, § 4b), from
    l10n_cssk_core. An authority-granted different deadline is a separate
    evidenced input.
    """
    year = period.year + (period.month == 12)
    return next_working_day(date(year, period.month % 12 + 1, 15), "SK")
