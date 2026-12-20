=========
Changelog
=========

All notable changes to **l10n_cz_vehicle_logbook** are documented here.
Versioning follows the Odoo manifest (``18.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[18.0.1.0.0] — 2026-11-26
-------------------------

The module on 18.0, from 19.0.1.0.0. What it does is listed below as it
was written for 19.0; what differs on this series comes first.

Differences from 19.0
~~~~~~~~~~~~~~~~~~~~~

Odoo 18 approves, posts and pays an expense *report*, and
``hr_expense_advance_clearing`` 18.0 keeps the advance and its clearing on
the report, so, as in ``l10n_sk_vehicle_logbook`` 18.0.2.1.0:

- The advance is an expense on a report of its own, approved with the
  order. The settlement puts the allowances and the costs the employee
  paid on one approved report, which clears the advance; costs the company
  paid directly go on a second report, since a report cannot mix the two.
- The *Expenses* button of the order opens those reports: posting, paying
  and *Return Advance* are done there.
- *Advance status* is read off the report. A report is "done" in Odoo 18
  as soon as anything was paid on it; an advance paid in part still reads
  Posted and the settlement waits for the rest.
- A cost of an order cannot be put on a report by hand (*Create Report*,
  or adding it to an existing report).
- An employee cannot reset a report that belongs to a travel order; Odoo
  18 lets them reset their own report in any state, which 19.0 does not.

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
