=========
Changelog
=========

All notable changes to **account_asset_tax** are documented here.
Versioning follows the Odoo manifest (``18.0.x.y.z``); format follows Keep a
Changelog. The ``19.0.x.y.z`` sections below are the 19.0 series' history,
kept verbatim: this branch went from 18.0.1.10.0 to 18.0.1.14.0 by one port rather than by
those releases, and the entries are what the port brought over.

[Unreleased]
------------

[18.0.1.14.0] — 2026-11-26
--------------------------

Changed
~~~~~~~

- **Brought to the 19.0.1.14.0 state as a whole.** 18.0 held 19.0.1.9.3 plus
  the hooks of 19.0.1.13.0; everything between is listed in the sections
  below. Among them: the comparison of accounting and tax depreciation
  renamed and reworked (1.10.0 to 1.11.4), the Slovak disposal months and
  the vehicle add-back, the *Compute Tax Depreciation* wizard, and the tax
  depreciation of a period by depreciation group (1.14.0), which the Czech
  income tax return reads Příloha č. 1 tabulka B from.
- The migration of 19.0.1.11.2 runs here as 18.0.1.11.2.

Differences from 19.0
~~~~~~~~~~~~~~~~~~~~~

- The unique depreciation-group code stays a ``_sql_constraints`` entry,
  which Odoo 18 reads; 19.0 declares it with ``models.Constraint``.

[19.0.1.14.0] — 2026-11-25
--------------------------

Added
~~~~~

- **Tax depreciation of a period by depreciation group.**
  ``res.company._cssk_asset_book_tax_difference`` also returns
  ``tax_group_<number>`` for every group that has depreciation in the
  period and ``tax_ungrouped`` for assets with a tax board and no group.
  The keys add up to ``tax``. The Czech income tax return reads Příloha
  č. 1 tabulka B from them.

[19.0.1.13.1] — 2026-11-18
--------------------------

Fixed
~~~~~

- **The unique depreciation-group code was never created on Odoo 19.**
  Odoo 19 no longer reads ``_sql_constraints``, so duplicates went in
  silently; the key is now declared with ``models.Constraint`` under its old
  SQL name and message. Groups are shared statutory data (``CZ-1``…,
  ``SK-0``…), so the key is global. An upgrade keeps every group and asset
  reference; a database that already holds a duplicate code logs that the
  key could not be added and needs the duplicate merged first. Odoo 18 keeps
  its ``_sql_constraints`` declaration, which it still reads. Contributed by
  votrelec (cssk-public#58).

Carry-over to 18.0: 19.0.1.13.0 (§ 52zzzk vehicle VAT). DISCHARGED (18.0.1.10.0).

[19.0.1.13.0] — 2026-11-11
--------------------------

Changed
~~~~~~~

- Hooks for a country module: ``_tax_entry_value_excluded()`` (part of the
  accounting value kept out of the proposed tax entry price, 0 here) and the
  bridge contract ``_tax_source_move_lines()``; the proposed entry price is
  ``_tax_default_entry_value()`` wherever the accounting value was used
  before (switching tax depreciation on, an empty entry price, the backfill
  wizard).
- ``account.move.line._tax_capitalised_tax_by_line()``: the non-deductible tax
  a bill line books on its own account.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **19.0.1.12.0 (2026-11-09), not yet on 18.0:** the tabuľka B breakdown
  keys and ``_tax_is_tangible``.

- **19.0.1.11.0 (2026-10-27), not yet on 18.0:** the backfill residual check
  replays lifecycle events, and Czech accelerated depreciation takes the §
  32 odst. 2 písm. a) first-year increase (engine, mixin constraint and
  help). Port the engine and wizard changes and their tests.

[19.0.1.12.0] — 2026-11-09
--------------------------

Added
~~~~~

- ``res.company._cssk_asset_book_tax_difference`` also returns the Slovak
  DPPO tabuľka B breakdown, for tangible assets only: ``b_book`` (r. 1),
  ``b_tax_gross`` (r. 2), ``b_suspended`` (r. 4, the charge a § 22 ods. 9
  suspended year would have carried), ``b_sale`` (r. 5, the § 22 ods. 12
  part in the year of sale) and ``b_tax`` (the board's own figure). The
  existing keys are unchanged.
- ``_tax_is_tangible()`` on the asset: not on a 01x account (dlhodobý
  nehmotný majetok). The bridges supply the account through
  ``_tax_asset_account_code()``.

[19.0.1.11.4] — 2026-11-05
--------------------------

Fixed
~~~~~

- Slovak and Czech catalogues: translated the strings that were still English.

[19.0.1.11.3] — 2026-11-04
--------------------------

Changed
~~~~~~~

- The shared model of the *Depreciation Analysis* (formerly *Book vs Tax
  Depreciation*) is described by its new name.

[19.0.1.11.2] — 2026-11-04
--------------------------

Fixed
~~~~~

- After an upgrade to 1.11.1 the menu, action and report of the comparison
  kept their old Slovak and Czech names (*Rekonciliácia daňových odpisov*):
  Odoo does not overwrite an existing translation when it reloads a
  catalogue. A migration drops the old names it shipped, so the new ones load.

[19.0.1.11.1] — 2026-11-04
--------------------------

Changed
~~~~~~~

- **"Accounting vs Tax Depreciation"**, formerly *Tax Depreciation
  Reconciliation*: the screen compares the accounting depreciation with the tax
  depreciation, and *reconciliation* means matching entries in Odoo. Slovak
  *Porovnanie účtovných a daňových odpisov*, Czech *Porovnání účetních a
  daňových odpisů* (menu, wizard, PDF and its title), replacing *Rekonciliácia
  / Rekonciliace*. Technical names (model, xmlids) are unchanged.

[19.0.1.10.0] — 2026-10-27
--------------------------

Fixed
~~~~~

- **Slovak disposal year.** An asset disposed of during the year no longer
  gets a pro-rated tax depreciation in that year: § 22 ods. 11 zákona
  595/2003 Z. z. allows the annual charge only for an asset still recorded on
  the last day of the tax period, so the whole remaining tax residual is the
  § 19 ods. 3 písm. b) expense. The whole-month charge of § 22 ods. 12 is kept
  only for assets ticked *Depreciate Whole Months in Disposal Year*.
- **Slovak cars from 48 000 €.** *Apply Vehicle Depreciation Cap* no longer
  caps a Slovak board at 48 000 €. § 17 ods. 34 is a conditional add-back, not
  a cap: the car is depreciated in full, and the new *Vehicle Add-back (SK
  §17(34))* column shows, per year, the excess over straight-line depreciation
  of 48 000 €. The reconciliation, its PDF and XLSX show it in a separate
  column and total, and the DPPO helper returns it as ``vehicle_addback``. The
  Czech § 30e limit works as before.
- **Czech rounding.** Czech straight-line, accelerated and extraordinary
  depreciation, the increased-price charges after a technical improvement and
  the half-year charge on disposal are rounded up to whole crowns (§ 31 odst.
  9, § 32 odst. 5, § 30a odst. 2 zákona 586/1992 Sb.); the next year's
  residual is computed from the rounded charges. They were rounded to the
  haléř.
- **Czech disposal in the first year.** An asset put into use and disposed of
  in the same year gets no depreciation in that year (§ 26 odst. 7 písm. a)
  grants the half-year charge only for an asset held at the start of the
  period).
- **Czech return rows.** The reconciliation labelled its columns with the
  Slovak rows (150 / 250) for every company. The rows now follow the
  company's country — SK r. 150 / r. 250, CZ ř. 50 / ř. 150 (DPPDP9) — in the
  wizard, the PDF and the XLSX.
- **§ 30a monthly boards.** The year's accounting depreciation was shown on
  every monthly line, so the board's and the register's book total and
  difference were multiplied by the number of months. It now sits on the
  year's last line only, the register shows the asset once per year, and the
  per-year book-versus-tax merge sums the months instead of taking the last.
- **Deferred tax true-up.** The 481 balance it trues up is now the balance at
  the end of the period; entries dated later no longer distort it.
- **Tax Depreciation Register** could not be opened by anyone but the
  superuser: the wizard had no access rule. Accounting administrators can now
  use it.

Added
~~~~~

- *Depreciate Whole Months in Disposal Year* on the asset (Slovakia,
  § 22 ods. 12).

Changed
~~~~~~~

- Boards with filed years computed by an earlier version keep their filed
  figures; recomputing such an asset is refused where the rules above change a
  filed year — correct it with *Backfill (migration)* if needed.

Removed
~~~~~~~

- The two July-era HTML cheat sheets in ``static/description``; nothing
  linked to them and they repeated the rules corrected above.

[19.0.1.11.0] — 2026-10-27
--------------------------

Added
~~~~~

- **Czech accelerated depreciation takes the first-year increase.** A first
  depreciator may raise the first accelerated charge by 10, 15 or 20 % of the
  entry price (§ 32 odst. 2 písm. a) zákona 586/1992 Sb.), as straight-line
  already could. *Increased First-Year Rate* is now offered and accepted for
  accelerated depreciation too; its help lists which assets may take which
  increase (§ 31 odst. 2 to 6).

Fixed
~~~~~

- **Backfill refused a correct residual when the asset had events.** The
  *Expected Tax Residual* check computed the board without the recorded
  technical improvements and suspensions, so it disagreed with the board the
  wizard then built. It now replays them. Its message no longer advises
  recording an event inside a filed year, which is refused; it explains how
  to do it on an asset with filed years.

[19.0.1.9.4] — 2026-09-13
-------------------------

Fixed
~~~~~

- **Terms the translation catalogue never carried.** Strings that reach the
  user were absent from the template — a field with no ``string=``, a mixin
  field addressed to the abstract model's ``ir.model.fields`` row rather
  than each concrete one, or a whole category the offline exporter never
  emitted. An absent term cannot be translated and shows English in an
  otherwise Slovak or Czech screen. The template and the catalogues now carry them,
  and the Slovak or Czech is written.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.1.9.3] — 2026-07-04
-------------------------

Added
~~~~~

- Combined **book-vs-tax depreciation** report (``account.asset.book.tax.report``):
  one row per (asset, fiscal year) comparing ``book_amount`` (all book
  depreciation) vs ``book_amount_posted`` (posted subset — the statutory figure)
  vs ``tax_amount``, with ``difference = book − tax`` as the DPPO add-back
  (pripočítateľná / § 23 ods. 3) or deduction. Implemented here as an abstract
  SQL-view mixin (``account.asset.book.tax.report.mixin``, tax-side CTE + FULL
  OUTER JOIN); each bridge supplies the concrete model and the book side. Exposed
  as pivot / graph / list under *Accounting → Reporting → Book vs Tax
  Depreciation*, with a company ``ir.rule`` and read ACL.

[19.0.1.7.0]
------------

Added
~~~~~

- Deferred-tax posting: optional *Post immediately* (else draft).
- DPPO Table B PDF report (QWeb) alongside the XLSX export.
- Interactive cheat-sheet: CZ §31 increased-first-year selector (verified vs Python engine).
- Comprehensive cs/sk translations (122/190 strings).
- Cheat-sheet note on component depreciation (accounting method; tax keeps the asset whole).

Verified
~~~~~~~~

- Full re-validation on 19CE-TEST + 19EE-TEST; engine 20 tests, OCA 12, EE 14 — all green.

[19.0.1.6.0]
------------

Added
~~~~~

- Close-fiscal-year wizard: freeze (file) the board up to a year across all assets + lock method.
- Vehicle base cap (CZ §30e 2M CZK / SK §17(34) 48k EUR): company cap amount + per-asset flag + engine cap. (SK is a documented conservative base-cap of the add-back rule.)
- Deferred-tax POSTING: company 481/592 + journal config; reconciliation button creates a reviewable DRAFT JE truing the 481 balance to the closing position.
- DPPO Table B XLSX export from the reconciliation (xlsxwriter, no extra module dep).
- Tax-default fields plumbing (read by bridges from asset model / profile).
- Module icon; cs/sk translations (i18n/cs.po, sk.po — key UI strings).

Verified
~~~~~~~~

- Full validation on 19CE-TEST + 19EE-TEST after each feature; translations load.

[19.0.1.5.0]
------------

Added
~~~~~

- Disposal hook helper ``_tax_register_disposal`` (idempotent) + ``tax_residual_on_disposal()``.
- Deferred tax in the DPPO reconciliation: ``tax_rate`` input (default 21 %), per-asset accounting NBV vs tax residual → temporary difference → deferred tax (DTL/DTA), with totals. New abstract reader ``_tax_accounting_residual(date)``.
- CZ §31 increased-first-year rates (+10/15/20 %, groups 1–3, first depreciator): engine ``CZ_INCREASED_FIRST_YEAR`` tables (verified vs zákon 586/1992 Sb.), ``tax_increased_first_year`` selection on the asset, constraint (CZ + linear + groups 1–3). Engine tests added (17 total).

[19.0.1.4.2]
------------

Fixed
~~~~~

- Double-count bug (found via EE integration test on 19EE-TEST): a technical-improvement event both raised ``tax_entry_value`` AND was replayed by the board recompute, so an improved asset over-depreciated by the improvement amount. ``_add_tax_event`` no longer touches ``tax_entry_value`` — the event is the single source of truth; the increase shows in the board/residual.

[19.0.1.4.1]
------------

Fixed
~~~~~

- Load fixes found installing on a real DB (19CE-TEST, CE):

  - abstract mixin Monetary fields failed standalone setup → added own ``tax_currency_id`` (compute, no depends); moved the ``tax_line_ids``-dependent ``tax_value_residual``/``tax_value_depreciated`` computes to the bridges; dropped ``@api.depends`` referencing non-owned fields.
  - search view: removed the ``<group expand=…>`` "Group By" wrapper (invalid in Odoo 19) → top-level group-by filter.

Verified
~~~~~~~~

- Installs clean on Odoo 19 CE (19CE-TEST); registry loads, 0 errors.

[19.0.1.4.0]
------------

Added
~~~~~

- Statutory method/group lock enforced server-side: ``write()`` blocks changing ``tax_method`` / ``tax_class_id`` while ``tax_method_locked`` (CZ §30(2) / SK §26(3)).
- Guard: a technical-improvement event on a §30a (extraordinary) asset is refused — under §30a(3) it is a separate asset (engine raises; ``_add_tax_event`` raises a clear UserError). Engine test added (15 total, green).

[19.0.1.3.0]
------------

Added
~~~~~

- Interactive accounting cheat-sheet (``static/description/cheat_sheet.html``): a self-contained HTML/JS app (matching the Method A / Advance Invoice ones) that builds the depreciation board year-by-year with a Play/Next/Reset stepper, CZ/SK + group + method + in-service-month + entry-value controls, a lifecycle-event toggle (improvement/suspension/disposal), and a live accounting-vs-tax DPPO 150/250 tally. Its tax math is a JS port of the Python engine, verified to match all 14 golden values (incl. events) via node.

Changed
~~~~~~~

- Store-page ``index.html`` links both cheat sheets and uses the correct ``account_asset_tax_oca`` bridge name.

[19.0.1.2.0]
------------

Added
~~~~~

- Backfill wizard (``account.asset.tax.backfill``) for migrating mid-life assets: lays out the full statutory board, freezes years up to the filed fiscal year, leaves the open tail. Optional expected-residual cross-check refuses to backfill on a statutory mismatch (points to an unmodelled past event or wrong in-service date).
- ``tax_in_service_date_override`` on the asset (tax in-service date may differ from the accounting start); used by the engine spec and surfaced on the form.
- *Backfill (migration)* button on both bridge asset forms.

[19.0.1.1.0]
------------

Added
~~~~~

- Lifecycle events (``account.asset.tax.event``): technical improvement (CZ increased-price rate / increased-residual coefficient; SK increased price / residual), suspension (CZ calendar-shift / SK life-extension), disposal (CZ half-year §26(7) / SK monthly pro-rata). Events are persisted and replayed so recompute is idempotent.
- Engine functions ``apply_technical_improvement``, ``apply_suspension``, ``apply_disposal`` with 5 added golden tests (13 total, all green).
- DPPO reconciliation wizard (``account.asset.tax.reconciliation``): per-asset accounting-vs-tax comparison for a period → add-back (line 150) / deduction (line 250), under Accounting ▸ Reporting.
- Event wizard launched from the asset form.

Renamed
~~~~~~~

- OCA bridge ``account_asset_tax_cssk_oca`` → ``account_asset_tax_oca``.

[19.0.1.0.0]
------------

Added
~~~~~

- Country-neutral core for CZ/SK dual depreciation.
- ``account.asset.tax.class`` — statutory depreciation group (life, rates, coefficients, allowed methods).
- ``account.asset.tax.line`` — non-posted tax-depreciation board line (asset relation added by the bridge).
- ``account.asset.tax.mixin`` — tax fields + engine orchestration mixed into ``account.asset`` by a bridge.
- ``engine.depreciation`` — pure-Python calculator for CZ §31/§32/§30a and SK §27/§28, verified against the 2026 consolidated statutes; 8 golden tests in ``tests/test_engine.py``.
- Compute wizard, tax-group configuration views and menu.
- Accounting cheat sheet (``docs/``, rendered to ``static/description/``).
