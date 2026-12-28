# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""One entry per public holiday in the Time Off calendar.

The panel beside the Time Off calendar is filled by
``hr.employee.get_public_holidays_data``. Odoo lists the public holidays of
the working calendars there, and ``hr_holidays_public`` adds the lines of the
public holiday calendar. ``l10n_cssk_public_holidays`` keeps the lines of
some countries as public holidays of the working calendars as well, so such
a day was listed twice.
"""
from odoo import models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _get_public_holiday_lines(self, date_start, date_end):
        """Leave out the lines Odoo already lists as calendar public holidays.

        A line goes only when the public holiday kept for it is among those
        Odoo lists for the same request, so a line with nothing kept for it
        in the companies in view stays: another country's, a regional one,
        or one whose public holiday was removed.
        """
        lines = super()._get_public_holiday_lines(date_start, date_end)
        if not lines:
            return lines
        listed = self._get_public_holidays(date_start, date_end)
        return lines - listed.l10n_cssk_public_holiday_line_id
