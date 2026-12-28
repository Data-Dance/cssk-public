=========
Changelog
=========

All notable changes to **l10n_cz_vehicle_logbook** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Added
~~~~~

- **Rates for 2027** (19.0.1.1.0). Domestic: vyhláška č. 301/2026 Sb.
  (stravné 162 / 245 / 385 Kč, 6,00 / 1,60 Kč per km, petrol 95 39,70 Kč,
  98 43,30 Kč, diesel 44,90 Kč, electricity 6,50 Kč/kWh). Foreign: vyhláška
  č. 283/2026 Sb., 247 rows including the dependent territories its
  footnotes give their state's rate, and 40 EUR for states not listed.

Fixed
~~~~~

- **A trip day in a year with no rates of its own is refused**, domestic and
  foreign, instead of being settled silently on the previous year's decree.
- **A newer decree's row for states not listed now wins over a state's row
  from an older decree** that the newer one leaves out; it used to outlive
  the decree that repealed it.

Rates entered by hand for 1. 1. 2027 before the upgrade are kept (the data
is ``noupdate``); the migration logs a warning to check them against the
two decrees.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- Port the 2027 rate files, the year check and the ``_for()`` precedence
  once the module reaches 18.0 (see the discharged note below). Owed since
  2026-12-28.

- DISCHARGED 2026-11-26 on branch 18.0-todo-30-gaps (reaches 18.0 when that
  branch lands) — do not port this again. What stood here:
  **The module is not on 18.0.** ``l10n_sk_vehicle_logbook`` is the model
  to follow for the 19 → 18 differences of ``hr.expense`` and of
  ``hr_expense_advance_clearing``.

[19.0.1.0.0] — 2026-11-25
-------------------------

Added
~~~~~

- **Vehicle logbook and travel orders for the Czech Republic**, the twin of
  ``l10n_sk_vehicle_logbook``: the same order, approval, advance and
  settlement, with the arithmetic of part seven of zákon č. 262/2006 Sb.
- **Stravné** by band (§ 163 odst. 1), each free meal taking 70 %, 35 % or
  25 % of it (odst. 2); a trip in two calendar days as one duration where
  that is better (odst. 4).
- **Zahraniční stravné** as the base rate, two thirds or a third
  (§ 170 odst. 3), with the more-than-5-hours rule beside a domestic
  stravné and the time that earns nothing counted at home (odst. 4), an
  agreed base rate of 75 to 100 % (odst. 2), kapesné (§ 180), and the Czech
  National Bank rate of the day the advance was paid or the trip began
  (§ 183 odst. 2, § 184).
- **Own vehicle**: the basic rate per kilometre by kind of vehicle and the
  fuel at the receipt's price or the decree's average (§ 157, § 158).
- **The rates of 2026**: vyhláška č. 573/2025 Sb. as published and as
  amended by č. 78/2026 Sb. (1. 6.) and č. 175/2026 Sb. (1. 10.), and the
  base rates of vyhláška č. 489/2025 Sb.
- The payout rounded up to whole crowns (§ 183 odst. 3 a 5).
