---
title: Public Holidays: Slovakia and Czech Republic
summary: Generates the Slovak and Czech days of rest into the OCA public holiday calendar, year by year, with the statutory exceptions, and keeps the Slovak ones as public holidays of the working schedules.
verified: 19.0.1.1.0
---

## What it is for {#purpose}

Leave counting and attendance must not count a day of rest as a working day.
The OCA module `calendar_public_holiday` (used by `hr_holidays_public` and the
OCA attendance and payroll modules) keeps one public holiday record per year
and country, but leaves it empty. This module fills it with the Slovak and
Czech **days of rest** (*dni pracovného pokoja* / *dny pracovního klidu*).

Only days of rest are generated. A holiday that the law makes a working day in
a given year is left out of that year, because leave and attendance must count
it as one. Payroll holiday pay follows its own rules and is not affected.

## Legal background {#legal}

**Slovakia** — [§ 1 and § 2 of Act No. 241/1993](law:sk/1993/241#paragraf-2):
1 January, 6 January, Good Friday, Easter Monday, 1 May, 8 May, 5 July,
29 August, 15 September, 1 November and 24–26 December. The exceptions the
module applies:

- 1 September (*Deň Ústavy*) is a day of rest up to 2023 only, and 17 November
  up to 2024 only. [§ 2 ods. 3](law:sk/1993/241#paragraf-2.odsek-3) keeps them
  (and 28 October) as state holidays that are not days of rest.
- 8 May and 15 September are working days **in 2026 only**: the transitional
  [§ 4b](law:sk/1993/241#paragraf-4b) names that year and no other, so both
  return in 2027 unless the law changes again.

**Czech Republic** — [§ 1 to § 3 of Act No. 245/2000 Coll.](law:cz/2000/245):
1 January, Good Friday (since 2016), Easter Monday, 1 May, 8 May, 5 July,
6 July, 28 September, 28 October, 17 November and 24–26 December.

The rules themselves live in `l10n_cssk_core`, which this module requires,
because the statutory filing deadlines of the localization move past the
same days of rest. Editing or deleting a line here changes leave and
attendance, never a filing deadline.

## How it runs {#usage}

- At installation the current and the next year are generated for both
  countries (if the country exists in the database).
- A monthly scheduled action, *Public holidays: generate next year (SK, CZ)*,
  keeps the current and the next year present, so a new year appears on its
  own.
- The records are under *Calendar → Configuration → Public Holidays*.

Generation only adds what is missing. Lines already present for a date are
kept, including your edits; a regional line (one with states) does not count
as the nationwide day. To force a change, delete the line or the whole year
and run the scheduled action again (*Settings → Technical → Scheduled
Actions*, *Run Manually*).

## Working schedules {#calendars}

Time Off and payroll do not read the public holiday calendar. They know a
holiday only as a *public holiday* of the working schedules (*Time Off →
Configuration → Public Holidays*). The module therefore keeps the Slovak
holidays there as well:

- every company whose country is Slovakia gets one public holiday per
  nationwide line, with no working schedule set, so that it holds for all the
  company's schedules, present and future;
- a line that is renamed, moved, made regional or deleted takes its public
  holiday along, and generating again adds nothing twice;
- a day on which the company already has a public holiday entered by hand is
  left to that record;
- a company created later is reached by the next run of the scheduled action,
  from the first day of the month before that run; run it manually to have
  the holidays at once.

The scheduled action does the writing, and it writes the days from the first
day of the previous calendar month on. Payroll for a month is computed early
in the next one, so the month just ended is still open: run on 5 September,
the action writes 29 August as well and leaves 5 July alone. In January it
also generates the year before, so that December is there.

A public holiday that is new to a company makes Time Off recount the leave
requests that span it. An approved week of leave over a Friday 29 August goes
from five days to four, the day returns to the allocation, and Time Off tells
the employee so in the request's history. For the open month that is the
right count; the module does not do it to anything older unasked. A holiday
that is already there is not written again, so a repeated run recounts
nothing and tells nobody anything.

Installing or upgrading the module asks the scheduled action to run at once,
so the holidays appear a moment later; where scheduled actions do not run,
run it manually. A line you add or change by hand is applied immediately,
whatever its date. To put older holidays into the schedules
as well, call `cssk_sync_calendar_leaves(date_from=…)` on
`calendar.public.holiday`, for example from a server action.

The system parameter `l10n_cssk_public_holidays.calendar_leave_countries`
lists the countries, comma separated. The default is `SK`. Czech companies
are left out until Czech payroll is verified with a holiday inside an
absence; `SK,CZ` adds them, and `none` switches the feature off. A change
takes effect at the next run of the scheduled action, which also removes,
from the previous month on, the holidays of a country taken off the list.

## Limitations {#limitations}

- The rules are a table in the code. When the law changes, the module must be
  updated; years already generated are not corrected automatically — delete
  the affected year and regenerate it.
- Only Slovakia and the Czech Republic, nationwide days only.
- A public holiday entered by hand for one working schedule only keeps the
  module's company-wide record of that day away, so the other schedules of
  the company do not get it. Remove the record entered by hand, or enter the
  day for the other schedules too.
- Sundays are not generated: the calendar lists holidays, and working time is
  defined by the employee's working schedule.
