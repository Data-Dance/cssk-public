# Copyright 2026 votrelec
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Monthly DFT deadline: 279/2024 § 10; 563/2009 § 27(4); 241/1993 § 2."""

from calendar import monthrange
from datetime import date

from odoo.addons.l10n_cssk_core.public_holidays import next_working_day


def monthly_deadline(period):
    """The last day of the following month, moved to the next working day.

    December includes annual card tax. This is not an extension mechanism:
    § 27 ods. 4 zák. 563/2009 Z. z. ("Ak koniec lehoty pripadne na sobotu,
    nedeľu alebo deň pracovného pokoja, posledným dňom lehoty je najbližší
    nasledujúci pracovný deň") with the days of rest of 241/1993 Z. z. for
    the year, from l10n_cssk_core.
    """
    month = period.month % 12 + 1
    year = period.year + (period.month == 12)
    return next_working_day(date(year, month, monthrange(year, month)[1]), "SK")
