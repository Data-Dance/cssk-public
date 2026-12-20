=========
Changelog
=========

All notable changes to **l10n_sk_vat_return** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Fixed
~~~~~

- **The company's phone is written without spaces** (18.0.1.2.3, as
  19.0.1.16.3): Finančná správa's own form counts them into its limit of 13
  characters and refuses a longer number.

[18.0.1.2.2] — 2026-11-26
-------------------------

Fixed
~~~~~

- **§ 53b ods. 4: the re-claim counted what was paid before the correction.**
  It took the corrected tax times the paid share of the whole bill. A bill
  half paid before the correction and a further quarter after it gave back
  three quarters of the correction (86.25 of 115) where the tax of the later
  payment is a quarter of the bill's tax (57.50): "vo výške zodpovedajúcej
  sume protihodnoty, ktorá bola zaplatená". The re-claim is now the corrected
  tax less the tax of what is still unpaid, less what was already given
  back. A bill wholly unpaid at the correction was computed right before and
  is unchanged. Re-claims already posted are not touched: check corrected
  bills that were partly paid before their correction.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **19.0.1.16.1 (2026-11-18):** the DIČ check and the ASCII digits are on
  18.0 (18.0.1.2.1) — DISCHARGED, do not port them again. Filing by DIČ
  without an IČ DPH is NOT on 18.0 and has nothing to attach to there: 18.0
  has no *Postavenie osoby* and files as *Platiteľ dane* only. It goes with
  the Hlavička fields (19.0.1.15.x) when those are ported, together with
  ``_cssk_filer_needs_company_vat`` of ``l10n_cssk_core``.

- DISCHARGED 2026-11-17 (18.0.1.2.0) — do not port this again.
  **19.0.1.16.0 (2026-11-17), not yet on 18.0:** the export check that the
  company's Tax ID is a Slovak IČ DPH, and ``<dic>`` from the DIČ field.

- **19.0.1.15.1 (2026-11-09), not yet on 18.0:** the export guard for an empty
  tax office and the authorised-person warning.

- **19.0.1.14.2 and 19.0.1.15.0 (2026-11-05), not yet on 18.0:** the row
  captions of every vzor and the two migrations that write them. 18.0's data
  files still name the rows by their code.

- **19.0.1.12.0 (2026-09-21), not yet on 18.0.** EU-service purchase taxes
  and their *Eu intra* mapping (commit d380b99). Verify the 18.0 ``l10n_sk``
  chart's tax xmlids, tags and fiscal-position mapping mechanism first: the
  CSV mirrors 19.0's ``vs_tuz_*`` / ``vs_rc_*``, and 18.0 maps through
  ``account.fiscal.position.tax`` rows rather than ``original_tax_ids``.

[18.0.1.2.1] — 2026-11-18
-------------------------

Fixed
~~~~~

- A DIČ on the company that is not nine or ten digits is refused at export:
  it is filed in its own box next to the IČ DPH, and the tax office's form
  takes nothing else there. Both identifier checks count ASCII digits only.
  From 19.0.1.16.1. The rest of that release, filing by DIČ without an IČ
  DPH, concerns the statuses *Iná osoba povinná podať priznanie* and
  *Zdaniteľná osoba podľa § 3 ods. 5*; this series files as *Platiteľ dane*
  only, for whom the IČ DPH stays required.

[18.0.1.2.0] — 2026-11-17
-------------------------

Fixed
~~~~~

- A return is refused at export when the company's Tax ID is not a Slovak
  IČ DPH (``SK`` and ten digits). The XSD types the number as a plain string,
  so a registry number (IČO) typed there exported, and only the tax office's
  form rejected it. Port of 19.0.1.16.0.
- ``<dic>`` files the company's own DIČ field where it is filled in, and the
  digits of the IČ DPH otherwise. Both numbers are filed without whitespace.

[18.0.1.1.1] — 2026-11-10
-------------------------

Fixed
~~~~~

- The export refuses a company with no tax office, or a tax office with no
  submission code. The XSD types ``danovyUrad`` as a plain string, so such a
  return validated and exported with the element empty. Port of 19.0.1.15.1.

Not ported from 19.0.1.15.1
~~~~~~~~~~~~~~~~~~~~~~~~~~~

- The warning for an empty *Oprávnená osoba*: 18.0 has no authorised-person
  field and always exports the element empty, and it has no export-warnings
  field to show the warning in. Both arrive with a port of the 19.0 header
  fields.

[18.0.1.1.0] — 2026-07-04
-------------------------

Changed
~~~~~~~

- DPH tax tags + tax bindings moved out to the new ``l10n_sk_tax_report_backport``
  module (single source of truth, full 19.0 tax parity). Dropped the inline
  ``data/sk_vat_tax_tags.xml`` and the ``account.chart.template`` tag-binding
  override; now depends on ``l10n_sk_tax_report_backport``. Tag names/codes are
  unchanged, so ``_get_tax_tags`` resolution is unaffected.

[19.0.1.0.3] — 2026-07-04
-------------------------

Added
~~~~~

- §53b dodatočné (supplementary) VAT-return workflow.
- 2024 DPH version data shipped alongside DPHv25 (``cssk_vat_return_2024_version_data.xml``), so prior-period returns resolve their own vintage.

Changed
~~~~~~~

- Statutory rate constants moved to version data: ``_RATE_PAIRS`` → the version record's ``rate_pairs``; settlement line codes (own-tax / excess, r32 / r33) parameterised via version fields — a new DPH vintage is now pure data (Wave 3, 2026-07-03).
- Export pipeline consolidated into the shared ``cssk.statutory.submission.mixin`` (draft gate → preflight → kontroly → render → XSD validate → attach); kontroly now run before render.

Fixed
~~~~~

- 2024 DPH periods were being validated against 2025 rates — periods now resolve the correct rate vintage from version data.

[2026-07-01] — Wave 1 (P0 correctness)
--------------------------------------

Fixed
~~~~~

- Multi-company leak: ``ir.rule [('company_id','in',company_ids)]`` added so returns no longer cross companies.

Changed
~~~~~~~

- Statutory rounding unified on ``l10n_cssk_core/tools.py::statutory_round()`` (HALF-UP ``float_round``), replacing banker's ``round()`` in the line evaluator.

[2026-06-30] — Initial baseline
-------------------------------

Added
~~~~~

- Slovak VAT return (Daňové priznanie k DPH, **DPHv25**) on ``l10n_cssk_vat_return_base``: output base/tax per category (``sk01``, ``sk03``, ``sk05``), deductible tax (``sk19``, ``sk20``), aggregates + net VAT, wired to the l10n_sk DPH tax tags — CE-clean (no ``account_reports``).
- FS SR ``DPH`` XML export (QWeb template + stand-in XSD; replace with the official schema before live filing).
- sk_SK translations (Odoo 19 jsonb) as part of the localization i18n sweep.
