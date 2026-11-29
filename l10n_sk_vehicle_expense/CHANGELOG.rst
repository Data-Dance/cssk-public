=========
Changelog
=========

All notable changes to **l10n_sk_vehicle_expense** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Carry-over to 18.0: the leg order of 19.0.1.2.1 (the deducted half takes the odd cent).

Carry-over to 18.0: 19.0.1.2.0 (§ 52zzzk vehicle VAT). DISCHARGED (18.0.1.1.0).

[19.0.1.2.1] — 2026-11-25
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

[19.0.1.2.0] — 2026-11-11
-------------------------

Changed
~~~~~~~

- **Vehicle purchase taxes** ``vs_auto_23_asset`` / ``vs_auto_19_asset``
  (*23 % / 19 % obstaranie vozidla (50 % odpočet, do ceny)*). They deduct
  the same half as the running-cost taxes and book the undeducted half on the
  account of the bill line, so on a purchased car it becomes part of the
  asset's acquisition cost. A Slovak accountant confirmed that the accounting
  cost includes it, while § 52zzzk ZDP keeps it out of the tax entry price.
- New flag on taxes, **Vehicle VAT limited by § 85n** (``l10n_sk_par85n``), set
  on all four vehicle taxes. The tax depreciation board reads it to leave the
  undeducted VAT out of the entry price it proposes.
- Upgrade creates the purchase taxes in companies that lack them and flags
  the two existing taxes.

Fixed
~~~~~

- The *non-deductible account* picker in Settings listed other companies'
  accounts: Odoo drops a string domain when it copies a field into a related
  one.

[19.0.1.1.2] — 2026-11-05
-------------------------

Fixed
~~~~~

- Czech catalogue: translated the strings that were still English.

[19.0.1.1.1] — 2026-11-04
-------------------------

Fixed
~~~~~

- The vehicle taxes created for a company whose chart predates the module
  were named in English only (*23% VEHICLE (50% deduction)*): the install
  hook did not apply the template's Slovak names. It does now, and an upgrade
  fills them in where missing.

[19.0.1.1.0] — 2026-10-27
-------------------------

Fixed
~~~~~

- **The fuel split keeps the bill total with prices that include tax.** It
  split the net subtotal and wrote the parts back as unit prices; with a
  tax included in the price Odoo took the VAT out of them a second time, so
  a 123.00 bill became 100.00. The split now works on the price as entered.
- **The deducted half of the 19 % vehicle tax is booked on 343110**, the
  account of Odoo's own 19 % purchase tax, instead of 343120 (the 23 %
  account). Upgrading moves existing taxes still on 343120; posted entries
  are not changed.

Removed
~~~~~~~

- The *Vehicle VAT deduction (%)* setting. It changed nothing: § 85n fixes
  the share at 50 %, and it is built into the two vehicle taxes, where the
  VAT return reads it.

[19.0.1.0.3] — 2026-10-27
-------------------------

Fixed
~~~~~

- **The two vehicle taxes are created on installation for Slovak companies
  that already have the chart.** They were added only when the chart was
  loaded, so on an existing database the module installed without the taxes
  it is for. Taxes a company already has are left untouched, never
  duplicated; a company whose chart lacks an account the taxes need is
  skipped with a warning in the log.
- User guide: the non-deducted § 85n VAT is **not** a tax expense and, on a
  vehicle, not part of its entry price — § 52zzzk of the Income Tax Act,
  in force from 1. 1. 2026, overrides the general rules the guide cited.

[19.0.1.0.2] — 2026-09-13
-------------------------

Fixed
~~~~~

- Gave the technical computed field an explicit ``string=``. Without one Odoo
  derives a label from the field name and exports it — "L10N Sk Jcd Is Sk
  Company" and the like — which is not English in any useful sense and cannot
  be translated into anything better. The field is a view modifier behind
  ``invisible="1"``, so no user reads it; the point is that it stops putting a
  mangled msgid in the catalogue.

[19.0.1.0.1] — 2026-09-13
-------------------------

Fixed
~~~~~

- Slovak catalogue completed. Terms already stated in Slovak in the source are
  deliberately left untranslated — the source IS the translation, per the
  hybrid convention for these modules — so an empty ``msgstr`` there is correct
  rather than missing.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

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
