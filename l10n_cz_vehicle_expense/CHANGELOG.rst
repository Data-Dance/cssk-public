=========
Changelog
=========

All notable changes to **l10n_cz_vehicle_expense** are documented here.
Versioning follows the Odoo manifest (``18.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[18.0.1.1.0] — 2026-12-08
-------------------------

Changed
~~~~~~~

- **The 420 000 Kč limit ends with 2026**, ported from 19.0.1.3.0. Zákon
  č. 180/2026 Sb., část třetí, bod 9 repeals § 72 odst. 3, 4 and 10 from
  1. 1. 2027. A supply made from that day is deducted in full and uses none
  of the car's limit. So is a supply made from 1. 1. 2024 for a car or
  technical improvement made usable from 1. 1. 2027 (§ 33 odst. 5 of the
  act), for which the bill gets *Uvedeno do stavu způsobilého k užívání*. A
  car made usable before stays in the limit, and a 2027 credit note of it
  too (§ 33 odst. 4).

Added
~~~~~

- **§ 33 odst. 6 of zákon č. 180/2026 Sb.**: a posted bill that lost VAT to
  the limit before 2027, for a car or improvement made usable from
  1. 1. 2027, shows a warning and is found under the filter *Navýšení
  odpočtu u automobilu*: its deduction may be raised in a dodatečné
  přiznání by 31. 1. 2027. The bill itself is not changed.

[18.0.1.0.0] — 2026-11-26
-------------------------

Added
~~~~~

- **The module on 18.0**, from 19.0.1.2.0: five purchase taxes for a
  vybraný osobní automobil (§ 72 odst. 3 a 4 ZDPH), the car record that
  makes its bills share one limit of 420 000 Kč, the refusal and the
  recompute of a stale split, the § 74b ratio and the § 30e limit handed
  to the tax depreciation register.

Differences from 19.0
~~~~~~~~~~~~~~~~~~~~~

- **Every car tax is picked by hand.** 18.0 maps taxes in the rows of a
  fiscal position and the Czech chart of this series has no
  intra-Community position, so nothing turns the domestic car tax into the
  acquisition or the import one.
- The domestic car tax is named after the chart's *21%* (19.0: *21% G*).
