---
title: Public Holidays: Slovakia and Czech Republic — Time Off Calendar
summary: Lists a public holiday once in the Time Off calendar when it is both a line of the OCA public holiday calendar and a public holiday of the working schedules.
verified: 19.0.1.0.0
family: l10n_cssk_public_holidays
---

The panel beside the Time Off calendar lists the public holidays of the working schedules, and the OCA module `hr_holidays_public` adds the days of the public holiday calendar to it. `l10n_cssk_public_holidays` keeps the Slovak days in both places, so each Slovak holiday was listed there twice. With this module such a day is listed once.

A day that is only in the public holiday calendar is still listed: a Czech day, a regional one, or one whose public holiday was removed from the working schedules by hand.

It installs itself when the Slovak and Czech public holidays and `hr_holidays_public` are both installed. It has no settings.
