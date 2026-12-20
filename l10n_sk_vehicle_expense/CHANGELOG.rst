=========
Changelog
=========

All notable changes to **l10n_sk_vehicle_expense** are documented here.
Versioning follows the Odoo manifest (``18.0.x.y.z``); format follows Keep a
Changelog. The ``19.0.x.y.z`` sections below are the 19.0 series' history,
kept verbatim.

[Unreleased]
------------

Fixed
~~~~~

- The *non-deductible account* picker in Settings listed other companies'
  accounts: Odoo drops a string domain when it copies a field into a related
  one.

[18.0.1.1.1] — 2026-11-26
-------------------------

Fixed
~~~~~

- **The deducted half of an odd VAT is the larger one.** On a VAT of 32.91
  the bill deducted 16.45 and expensed 16.46; Slovak practice deducts the
  half rounded up, 16.46, and expenses the remainder. Odoo gives the odd
  cent to the second of two equal legs, so the four vehicle taxes now list
  the undeducted leg first.
- **The half is taken of the VAT of the document, not of each bill line.**
  A bill with several lines rounded every line's half up: of 75.46 on two
  lines it deducted 37.74, and of 78.27 on three lines 39.15. It now deducts
  37.73 and 39.14, per vehicle tax, under both rounding methods, on credit
  notes and in a foreign currency. The VAT of the bill does not change.
- **A VAT corrected in the tax totals keeps the split.** Odoo put the
  corrected cents on one leg; the corrected VAT is now divided again, half
  rounded up deducted. Tax lines edited directly in the journal items are
  left as entered.
- Upgrade reorders the legs of the vehicle taxes that already exist (by
  sequence only, and only while they have the shipped two legs). Posted
  bills keep their amounts.

[18.0.1.1.0] — 2026-11-11
-------------------------

Changed
~~~~~~~

- **Vehicle purchase taxes** ``vs_auto_23_asset`` / ``vs_auto_19_asset``
  (port of 19.0.1.2.0): they deduct the same half as the running-cost taxes
  and book the undeducted half on the bill line's own account, so a purchased
  car carries it in its acquisition cost (§ 52zzzk ZDP keeps it out of the tax
  entry price). The 19 % one deducts on 343110, like Odoo's own 19 % purchase
  tax; ``vs_auto_19`` on this branch still uses 343120 (19.0 fixed that in
  19.0.1.1.0, not yet ported).
- Flag **Vehicle VAT limited by § 85n** (``l10n_sk_par85n``) on all four
  vehicle taxes, read by the tax depreciation board.
- ``_l10n_sk_vehicle_load_taxes``: creates the vehicle taxes a company with
  the chart lacks; the upgrade uses it for the purchase taxes and flags the
  existing two.

[18.0.1.0.2] — 2026-10-20
-------------------------

Fixed
~~~~~

- **The source files said "Other proprietary" while the manifest said
  AGPL-3.** The repository-wide relicensing of 2026-09-13 changed the manifest
  and dropped the AGPL text in beside it, but left the per-file headers of
  this module naming the proprietary licence. The module ships in
  ``cssk-public``, so the contradiction was published: ten files corrected to
  the AGPL-3 header 19.0 carries.

- Brought 19.0's 1.0.1 and 1.0.2 down: the explicit
  ``string="Slovak chart in use (technical)"`` on the computed view-modifier
  field — without one Odoo derives "L10N Sk Vehicle Is Sk Company" and exports
  that as a msgid — and the completed Slovak catalogue.

  Not ported, deliberately: 19.0's dependency on ``l10n_sk`` and its bare
  ``"21"``/``"20"``/``"28"`` tax-tag references. This series reaches those
  tags through ``l10n_sk_tax_report_backport`` and names them
  ``l10n_sk_tax_report_backport.tag_sk_21`` and so on, which is an 18.0-only
  adaptation, not a lag — the tags themselves are also named with the sign
  here ("+21"), which the test asserts.


[19.0.1.0.0] — 2026-08-05
-------------------------

Added
~~~~~

- ``vs_auto_23`` / ``vs_auto_19`` — vehicle taxes whose repartition deducts only
  **50 %** of the VAT (§ 85n), the other half landing untagged on a non-deductible
  expense account so it reaches no row of the DPH return.
- Wizard on the vendor bill moving the non-tax share of fuel (**80 %** paušál,
  § 19 ods. 2 písm. l) bod 3) to that same account, without touching totals or VAT.
- Company settings for both ratios and the account, wired from the chart template
  and a post-init hook.
- 6 tests, incl. the assertion that only the deducted half carries tag 21.

Note on the rates
~~~~~~~~~~~~~~~~~

Built first against a 2017 Finančná správa guidance that gave **80 %** for both
sides, tied together by § 49 ods. 5. That is **obsolete**: the third consolidation
package (zák. **261/2025**, in force 1. 1. 2026) deleted § 49 ods. 5 and introduced
the § 85n flat **50 %** VAT deduction, while leaving the § 19 income-tax paušál at
80 %. The module was rebuilt around the two now-independent regimes. Dated sources
are worth re-checking before trusting a rate.
