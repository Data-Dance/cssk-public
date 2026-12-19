=========
Changelog
=========

All notable changes to **l10n_sk_withholding** are documented here.

[Unreleased]
------------

[19.0.1.3.2] — 2026-12-08
-------------------------

Changed
~~~~~~~

- Reads the company's DIČ from ``income_tax_id``: the field of Odoo's ``l10n_sk_peppol``
  (odoo/odoo#275798). ``l10n_sk_base`` 19.0.3.0.0 hands its DIČ fields to
  that module and drops the second company name ``l10n_sk_dic``.

Fixed
~~~~~

- **The OZN4311v26 eForm refused the file** (19.0.1.3.1), checked 2026-11-28
  on ``DP/form.626.html``: "Zadajte platný dátum" for *Vypracoval dňa*,
  because the month was written as ``6``; the form joins den, mesiac and rok
  into one dd.mm.yyyy field. Day and month are now two digits (the schema
  allows both). The phone "+421 2 1234 5678" was refused too ("Maximálna
  dĺžka položky 'Telefónne číslo' musí byť: 14", then "má neplatný formát":
  the form takes only 0 and 9 to 13 digits); it is written as the national
  number, ``0212345678``, a foreign one behind ``00``.

[19.0.1.3.0] — 2026-12-01
-------------------------

Added
~~~~~

- **Filing readiness panel** on the notice 4311 (and its line in Settings):
  what the company still lacks for the form, before anyone presses "Review
  sources". Blocking, as the notice already refused them: a company that is
  not a Slovak euro payer, a DIČ that is not ten digits, an IČO that is not
  eight, a registered office without name, town, ZIP or country, a Tax Account
  outside 342. Advisory: entries still in draft in the month on the accounts
  the notice reads, which it cannot take as sources.

Changed
~~~~~~~

- The XML export raises those master-data items first, with the panel's own
  message naming where to fix them, instead of a terse renderer error. The
  panel and the renderer ask the same predicates (``wire4311.payer_dic_ok``,
  ``payer_ico_ok``, ``present``); the company's IČ DPH is not asked for.

[19.0.1.2.1] — 2026-12-01
-------------------------

Changed
~~~~~~~
- The regular § 43 ods. 11 deadline moves past the days of rest of
  ``l10n_cssk_core`` instead of a local list of Easter and 15 September.
  The result is the same for every period from 2016 to 2040 (checked one
  by one); a 15th that rolls onto a 17 November up to 2024 would now move
  once more, as 241/1993 Z. z. requires.

[19.0.1.2.0] — 2026-11-29
-------------------------

Changed
~~~~~~~

- **The reported month is picked as a month** (widget ``cssk_period`` of
  ``l10n_cssk_core`` 19.0.1.24.0, showing "October 2026"), not typed as the
  date of its first day, and a new notice opens on the last closed month.

- The XML export refuses a period that is not the first of a month or lies
  before 2026, the first month of OZN4311v26, with a translated message
  before anything is rendered.

[19.0.1.1.0] — 2026-11-16
--------------------------

Added
~~~~~

- Linked partial-credit capacity for original author bills and separate native
  liability journals; individual and shared limits across instalments, months,
  working drafts, retained snapshots and complete replacement corrections.
  Actual-payment cutoffs preserve earlier filings; native credit reversals can
  restore capacity. No accounting entry is rewritten by the source reader.
- Cumulative author income is validated at every actual payment date,
  independently of event creation order or the order in which months are filed.
  Alternative snapshots of a complete replacement reserve the greatest
  cumulative amount in their chain; unrelated notices consume the pool together.
- Capacity evidence is frozen for every relevant reservation date, including
  later dates of other notices. Retained filing reads those original facts;
  historical pre-feature exports retain their existing line and settlement
  safeguards instead of being reinterpreted through backdated credit notes.
- Czech translations of the new messages, and a guide note that a computed
  preview goes stale when another notice claims the same bill.

[19.0.1.0.1] — 2026-11-12
-------------------------

Fixed
~~~~~
- ``external_dependencies`` names the PyPI distribution ``python-stdnum``
  instead of the import name ``stdnum``. Odoo warned about the import name,
  and the tenant image's package check refused it.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- Not yet ported. Carry the common workflow seam and the complete native source,
  reservation, settlement, filing and identity lifecycle with their tests.

[19.0.1.0.0] — 2026-11-10
--------------------------

Added
~~~~~

- OZN4311v26 for reviewed domestic individual dividends from profit periods
  starting in 2017 or later, and resident author income without a withholding
  waiver. Native posted ledger sources; no additional accounting entries.
- Annex A uses two income slots per page. Profit-period rates, mathematical
  cent rounding and actual remittance allocations are separate facts.
- Reviewed correction filing dates, complete replacement corrections, frozen
  filed XML/source history and shared submission/receipt tracking.
- Ordinary-accountant access, company isolation and protected workflow fields.
- Source reservations across live notices and full replacements, with retained
  exports taking precedence over later working drafts when filing is recorded.
  Actual-payment and physical-credit checks include reconciled income set-offs
  and registered payments through outstanding accounts.
- Retained filing after source, renderer or schema changes, including the common
  manual-channel path and binary-size UI context, native attachment integrity
  and access checks. The filed copy is never rewritten.
- Reviewed resident-title scope, regular-deadline warnings and retained evidence
  of authority-granted different deadlines; Slovak identifier date/mod11 checks.
- Native Slovak translations and explicit author-income guidance for an actually
  withheld art-fund contribution. Linked partial credit notes remain unsupported;
  the guide documents this limitation without an accounting bypass.
- Czech translations and the user-guide entry under financial statements and
  income tax.
