=========
Changelog
=========

Unreleased
==========

* **Changed (19.0.2.3.2):** reads the company's DIČ from ``income_tax_id``, the
  field of Odoo's ``l10n_sk_peppol`` (odoo/odoo#275798). ``l10n_sk_base``
  19.0.3.0.0 hands its DIČ fields to that module and drops the second company
  name ``l10n_sk_dic``.

* **Fixed (19.0.2.3.1): what Finančná správa's PREHLADv26 eForm refused**
  (``INE/form.624.html``, checked 2026-11-28). r. 5 is written NEGATIVE: the
  tlačivo prints it "Priznaná a vyplatená suma (-)" and r. 8 as
  "r. 4 + r. 5 + r. 6 + r. 7", and the form refused a positive r. 5 with
  "Riadok 8 = 639.34 = (r.4 +/- r.5 +/- r.6 +/- r.7)" and "Riadok B - ak na
  r.5 je suma záporná, tak na r.B je suma kladná a naopak". r. 8, r. B and
  r. C are unchanged. The phone is written without spaces ("Maximálna dĺžka
  položky 'Telefónne číslo' musí byť: 13").

* **Renamed from ``l10n_sk_hr_payroll_prehlad`` to ``l10n_sk_hr_payroll_monthly_tax_overview``.** The technical
  name is English now, like every other module here; the statutory form keeps its
  Slovak name in the module title, in the models and in the data files, exactly as
  ``kv_dph``, ``eldp`` and ``pvpoj`` keep theirs. No migration ships with this: on a
  database that already has the old module installed, the old record stays behind
  with no code and the new module installs fresh, so rename the module record
  before upgrading if the old one holds data.

* Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.2.3.0] — 2026-11-29
=========================

Changed
~~~~~~~

- **The kind of filing reads as the form prints it**: *Druh prehľadu* with
  *Riadny* / *Opravný* (prehlad2026.xsd ``druhPrehladu``: ``riadny``,
  ``opravny``), untranslated. It read *Correction Type* (*Typ opravy*) with
  English values.
- **The form version carries the official title**, *Prehľad o zrazených a
  odvedených preddavkoch (vzor 2026)*; it read *Monthly tax overview 2026*.
  The record is noupdate, so a post-migration renames it on an installed
  database, unless somebody edited the name.

[19.0.2.2.0] — 2026-11-22
=========================

Added
~~~~~

- **The amounts can be entered by hand.** The overview was summed from the
  month's payslips and from nothing else, so a company whose wages are
  computed outside the database (an external payroll office) could create
  the record but never generate it: *Generate* stopped on the missing
  payroll app. *Enter the amounts by hand* now takes three figures instead
  of payslips: the taxable income paid (r. 0), the tax advances withheld
  (r. 1) and the child tax bonus paid. Rows 4, 5 and 8 and Part II are
  derived from them exactly as from payslips. The box is ticked by default
  where no payroll app is installed; the amounts are locked once the
  overview is generated.

- The refund request of Part III on an overview entered by hand adds up the
  quarter from the overviews generated for its earlier months (the latest
  one of each month, so a corrective overview counts), and refuses when a
  month has none.

Upgrade
~~~~~~~

- Overviews that exist already stay unticked: they were generated from
  payslips.

[19.0.2.1.2] — 2026-11-05
=========================

- Czech catalogue: translated the strings that were still English.

[19.0.2.1.1] — 2026-10-27
=========================

Fixed
~~~~~

- **The house number is no longer taken from Street 2.** The employer's
  *číslo* was *Street 2* whatever it held (a building, a floor, a c/o line),
  and the house number stayed inside *ulica*. Both are now read by the shared
  helper of ``l10n_cssk_core``: the trailing number of *Street*, *Street 2*
  only when it holds nothing but a number.

**Changed**

- **Slovak translation.** The correction and submission fields every declaration shares (*Correction Type*, *Correction Reference*, *Delivery*, *Submissions*) showed in English; they are translated now.

[19.0.2.1.0] — 2026-10-27
=========================

**Added**

- **Refund of the child tax bonus difference (Part III).** When the child tax bonus paid in a month exceeds the withheld tax advances, the company pays the difference from its own money (row C of Part II). The overview for the last month of a quarter (March, June, September, December) now has *Request refund of the child tax bonus difference*; when ticked, Part III asks the tax administrator to pay out the sum of row C over the quarter's three months. It used to be impossible to file the request from Odoo at all. Off by default, so the file is unchanged unless you ask for it.
- ``data/SCHEMA_VERSION`` pins the bundled ``prehlad2026.xsd`` (verified byte-identical to the Finančná správa copy on 2026-10-27), with a test that the bytes still match.


[19.0.2.0.1] — 2026-10-27
=========================

**Fixed**

- **pravnaForma** is filled from the company's *Právna forma* (recorded by l10n_sk_trade_registry). It called a method no module defines and was always empty.

19.0.2.0.0 (2026-09-16)
=======================

* **No longer declares ``res.company.l10n_sk_dic`` itself.** It was a plain
  stored ``Char`` here, and an identical one in ``l10n_sk_hr_payroll_hlasenie``,
  each so the module would be self-contained. That is safe between two identical
  definitions and unsafe against a third: ``l10n_sk_base`` declares the same
  field as ``related="partner_id.l10n_sk_dic"``. Install this module first, let
  an accountant fill the column, then install anything that pulls in
  ``l10n_sk_base`` — ``l10n_sk_invoice``, ``l10n_sk_dppo``, ``l10n_sk_dppo_fs``
  or ``l10n_sk_datadance`` — and the merged field acquires ``related=``, the ORM
  stops reading the column, and the value goes invisible with nothing having
  moved it. The Prehľad then refuses to file, correctly but confusingly, on a
  company whose DIČ was filled in last month.

  The field now comes from ``l10n_sk_base``, which is a new dependency and which
  migrates that column. **Breaking** only in that the dependency is required;
  no data is lost and nothing needs re-entering.

19.0.1.1.0 (2026-08-06)
=======================

* **The Prehľad can now be filed as an opravný.** ``riadny`` and ``opravny``
  were both hardcoded in the render context — ``"riadny": "1", "opravny": "0"``
  — so the form could only ever produce a regular Prehľad, with no way to
  amend one already sent. Both flags are now driven by the shared
  ``correction_type``. The FS wire format carries no dodatočný and no storno,
  so only those two are offered.

19.0.1.0.1 (2026-07-06)
~~~~~~~~~~~~~~~~~~~~~~~

* Normalized all user-facing strings to clean English (removed mixed-language
  parentheticals). Added a Slovak (``i18n/sk.po``) translation and the
  extraction template (``i18n/<module>.pot``).

19.0.1.0.0 (2026-07-05)
-----------------------

* Initial release: monthly SK Prehľad o zrazených a odvedených preddavkoch na
  daň (Finančná správa), employer-aggregate, validated against the official
  ``prehlad2026.xsd`` (PREHLAD_2026).
* Line mapping r00↔GROSS, r01↔income-tax advance (INCOMETAX19+25 / INCOMETAX),
  r05↔CHILD_BONUS (daňový bonus § 33), r08 = r04 − r05, with the § 33 bonus
  recap in II. časť.

19.0.1.0.2 (2026-08-03)
~~~~~~~~~~~~~~~~~~~~~~~

* Read the engine-dependent salary-rule codes from
  ``l10n_cssk_payroll_declaration_base.rule_codes`` instead of restating
  them locally. No behaviour change; the local tuples were correct, but
  the knowledge now has one home rather than three.
