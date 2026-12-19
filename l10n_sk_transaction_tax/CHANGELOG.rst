=========
Changelog
=========

All notable changes to **l10n_sk_transaction_tax** are documented here.

[Unreleased]
------------

[19.0.1.2.1] — 2026-12-08
-------------------------

Changed
~~~~~~~

- Reads the company's DIČ from ``income_tax_id``: the field of Odoo's ``l10n_sk_peppol``
  (odoo/odoo#275798). ``l10n_sk_base`` 19.0.3.0.0 hands its DIČ fields to
  that module and drops the second company name ``l10n_sk_dic``.

[19.0.1.2.0] — 2026-12-01
-------------------------

Added
~~~~~

- **Filing readiness panel** on the DFT notice (and its line in Settings).
  Blocking, as the notice already refused them: a company that is not a
  Slovak euro payer, an IČO that is not eight digits, a DIČ that is not ten,
  a registered office without name, town, ZIP or country, a natural submitting
  person without first name and surname. Advisory: bank entries of the month
  that pay money out and are still in draft, which cannot be taken in as
  sources.

Changed
~~~~~~~

- The XML export (and posting the tax from an unfiled notice) raises those
  items first, with the panel's own message, instead of "Review the corporate
  payer ICO and DIC". Panel and renderer ask the same predicates
  (``wire.payer_ico_ok``, ``payer_dic_ok``, ``present``,
  ``representative_identified``); the company's IČ DPH is not asked for.

[19.0.1.1.1] — 2026-12-01
-------------------------

Changed
~~~~~~~
- The monthly deadline moves past the days of rest of ``l10n_cssk_core``
  instead of its own list, which kept 1 September and 17 November out in
  every year (they were days of rest until 2023 and 2024). Same result for
  every period from 2016 to 2040.

[19.0.1.1.0] — 2026-11-29
-------------------------

Changed
~~~~~~~

- **The reported month is picked as a month** (widget ``cssk_period`` of
  ``l10n_cssk_core`` 19.0.1.24.0, showing "October 2026"), not typed as the
  date of its first day, and a new notice opens on the last closed month.

- The XML export refuses a period that is not the first of a month or lies
  before 2026, the first month of OZNDFTv26, with a translated message
  before anything is rendered.

[19.0.1.0.0] — 2026-11-13
-------------------------

Added
~~~~~

- Native ledger source workpapers and OZNDFTv26 using the common statutory
  export, filed-copy retention and delivery tracking.
- Reviewed whole bank debits, dated currency quotes, original recharged
  transactions and evidenced tax reductions/corrections.
- Native 538/345 and 345/538 posting, idempotent retries, unfiled reversal and
  difference-only provision on a filed correction.
- Company-scoped accountant permissions and protected filing/accounting
  evidence, including same-content storage migration.
- Identified original-transaction caps shared across partial repayments and
  effective filed months, with explicit review after earlier amendments.
- Excluded recharges, exact partial-month dates, foreign non-IBAN refund
  accounts and Slovak source/dependency controls.
- Native source checks for reversals, own provisions and petty-cash transfers.
- Retained exported evidence for filing and filed payloads for liability posting;
  later source drift warns without rewriting history.
- Retained export recording after renderer/schema upgrades using native
  attachment integrity and ownership checks, without a new rendering.
  Preserve access errors during source-drift checks.
- Existing external reversals recognised without creating another reversal.
- Computed monthly statutory deadlines and individually taxed, reviewed
  bank-batch payments; serializer and native-source errors in the ORM language.
- Receipt-verification warning for an on-time date recorded after the deadline,
  preserving legitimate retrospective filing and the exact exported bytes.
- Optional calendar reference instead of manual deadline attestation; a domestic
  bank warning under foreign-provider grounds without blocking special accounts.
- Native Slovak catalogs, common-case instructions and original XSD bytes.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- Not yet ported. Carry the complete source, filing, accounting and batch
  lifecycle together with their regression tests and original schema bytes.
