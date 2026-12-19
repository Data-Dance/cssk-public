=========
Changelog
=========

All notable changes to **l10n_sk_vehicle_tax** are documented here.

[Unreleased]
------------

[19.0.1.1.1] — 2026-12-08
-------------------------

Changed
~~~~~~~

- Reads the company's DIČ from ``income_tax_id``: the field of Odoo's ``l10n_sk_peppol``
  (odoo/odoo#275798). ``l10n_sk_base`` 19.0.3.0.0 hands its DIČ fields to
  that module and drops the second company name ``l10n_sk_dic``.

[19.0.1.1.0] — 2026-12-01
-------------------------

Added
~~~~~

- **Filing readiness panel** on the DMVv25 return (and its line in Settings).
  Blocking, as calculation already refused them: a company that is not a
  Slovak legal entity keeping its books in euro, a DIČ that is not ten digits,
  a registered office without name, street, ZIP or town, a form edition that
  does not cover the year. Advisory, on a draft return: each fleet vehicle the
  fleet import would leave out, with the import's own reason (more than ten in
  one item). Vehicles recorded as exempt with evidence, and complete vehicles
  merely not taxable in the year, are not named.

Changed
~~~~~~~

- The XML export raises the blocking items first, with the panel's message.
  The fleet import's per-vehicle check is one method
  (``_l10n_sk_dmv_vehicle_problem``) shared by the import and the panel.

[19.0.1.0.2] — 2026-12-01
-------------------------

Changed
~~~~~~~
- The ordinary deadline (31 January, § 9 ods. 2 zák. 361/2014 Z. z.) moves
  through ``l10n_cssk_core.public_holidays.next_working_day`` instead of a
  weekend-only loop. No date changes: no Slovak day of rest falls on
  31 January to 2 February.

[19.0.1.0.1] — 2026-11-17
-------------------------

Fixed
~~~~~

- A normal server start no longer loads the test framework (and logs an
  ERROR) through the module's entrypoint; Odoo's test loader still finds the
  suite. Contributed by votrelec (cssk-public#52).

[19.0.1.0.0] — 2026-11-16
-------------------------

Added
~~~~~

- Calendar-year DMVv25 calculations, original official XSD and common filing
  workflow, including corrective/additional returns and retained XML.
- Use native fleet.vehicle as the technical source. Store documentary EU
  categories, first registration, capacity/mass/axles and taxpayer facts on
  the fleet record, with reviewed snapshots on the tax workpaper.
- Add all company vehicles including archived disposals, without a logbook
  dependency. Refreshing changed source facts requires a new review.
- Pin every bundled XSD with byte-level size/hash tests.
- Actual liability event dates normalized to statutory month boundaries.
- Duplicate filed regular returns refused in Python and by a database index.
- Exact XML preserved while allowing same-content storage migration and tokens.
- Edition configuration restricted to system administrators; accounting users
  and managers get read access to fleet source records.
- Applicable XML rows and whole cm³; liability months always stated.
- Coverage of mass/capacity bands, ecological rates, age steps, corrections,
  weekend deadlines, account-user access and monetary totals.
- An independently reviewed business use/holding start and evidence is
  required; liability is never derived from fleet's default registration date.
- Fleet import adds prepared vehicles and keeps every skipped plate with its
  reason (unassigned company, exempt, unsupported) as an escaped list in the
  chatter, then refreshes the return.
- LNG propulsion kept when a fleet model supplies its default fuel type.
- The year shows without a thousands separator (``enable_formatting``) and
  the record name shows the filing type in the user's language.
- Czech catalogue.

Contributed by votrelec (cssk-public#26).
