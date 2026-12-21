=========
Changelog
=========

All notable changes to **l10n_cz_vat_return** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Added
~~~~~

- **The small and the overdue receivable are told apart by themselves**
  (19.0.1.26.0). In the kontrolní hlášení for periods from 1. 1. 2027 a
  credit note under § 46 odst. 1 písm. i) and a document of § 74b odst. 3 or
  4 are S; what follows the creditor's correction (§ 74b odst. 1 and 2) stays
  P. No document needs to be changed. A credit note flagged S by hand is
  checked like ground i). A former payer's correction (L) is no bad debt and
  stays off ř. 33 / ř. 34. Ported to 18.0 as 18.0.1.20.0 on 2026-12-21.

- **Print → … (PDF)** (19.0.1.25.0): a readable copy of the filing read from the
  filed XML, with the file's SHA-256 (layout in ``l10n_cz_statutory``).
  Ported to 18.0 as 18.0.1.18.0 on 2026-12-09.

- **§ 46 odst. 1: the creditor's ground, and the small receivable checked**
  (19.0.1.24.0). A customer credit note flagged as the creditor's correction
  takes the ground of § 46 odst. 1 it relies on. Under ground i) it is
  checked on posting against the invoice it reverses: the amount, the time
  past due, the yearly cap per debtor, the two written demands and, to
  2026, the last tax period of the year (odst. 9). From 1. 1. 2027
  zákon č. 180/2026 Sb. (část třetí, body 3 až 7) raises the amount to
  20 000 Kč, shortens the time to three months, caps the year at 100 000 Kč
  per debtor and repeals odst. 9, for a supply made from 1. 1. 2025 (§ 33
  odst. 2 of the act). Ported to 18.0 as 18.0.1.17.0 on 2026-12-09.

Changed
~~~~~~~

- **§ 74b: three months for a supply made from 1. 1. 2027** (19.0.1.23.0).
  Zákon č. 180/2026 Sb., část třetí, bod 10 shortens the debtor's time limit
  of § 74b odst. 3 from six to three calendar months after the month the bill
  fell due, and the quarterly payer's limit with it. The wizard and the
  bill's deadline use three months for a bill whose taxable supply was made
  from 1. 1. 2027 and keep six for an earlier supply, also when it falls due
  in 2027. The act's transitional provision (§ 33 odst. 1) does not name
  § 74b; reading it by the day of the supply is our interpretation and sits
  in one method (``_l10n_cz_par74b_months``) to change if the tax
  administration reads it otherwise.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- The three-month § 74b limit from 2027 (19.0.1.23.0).

Fixed
~~~~~

- A Czech company created by an ordinary administrator gets the ř43/ř44
  deduction tags and the refund accounts: the steps after the chart load run as
  superuser, as the load does. Before, they found no taxes and did nothing.

- **The main activity (``c_okec``) is written as EPO's code list has it**
  (19.0.1.21.3, with ``l10n_cz_statutory`` 19.0.1.3.5): six digits, 621010
  for CZ-NACE 62.10.1. The same list refused the five-digit code on the
  income tax return as a critical error.

Fixed
~~~~~

- **ř. 53 is left out where it is empty** (19.0.1.21.2). The export wrote the
  vypořádací koeficient and the změna odpočtu as 0 in every period, and the
  tax portal's check reports that outside the last period of the year
  (chyba 35, a warning). Found by loading a return into the portal's form;
  nothing was filed.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **The § 74b wizard of 19.0.1.19.0 is not on 18.0.** Port ``models/l10n_cz_par74b.py``, its views, access row
  and tests; check ``account.partial.reconcile`` field names and the lock
  date helper there. With it the instalments of 19.0.1.20.0: check that
  18.0 also puts one payable line per instalment on the bill and that
  ``invoice_date_due`` is the last of them. And the creditor wizard of
  19.0.1.21.0 with its access row and the ``button_draft`` guard.

[19.0.1.22.0] — 2026-11-29
--------------------------

Changed
~~~~~~~

- The kind of return shows as *Typ daňového přiznání* instead of the shared
  *Filing Type* (tiskopis 25 5401 prints the boxes without a caption; this is
  EPO's term for the choice).

[19.0.1.21.1] — 2026-11-25
--------------------------

Fixed
~~~~~

- **A purchase tax that already reports on ř. 47 gets no "Majetek" twin.**
  The twin generator took every deductible purchase tax that was not a twin
  for a source; a tax another module copies from a twin (the car taxes of
  ``l10n_cz_vehicle_expense``) carries the ř. 47 tags itself and would have
  been twinned again; the tag is looked for on the refund side as well.
  Found by installing the two modules together.

[19.0.1.21.0] — 2026-11-25
--------------------------

Added
~~~~~

- **§ 74b odst. 1 and 2: the deduction after the creditor's correction.**
  *Oprava věřitele (§ 74b odst. 1, 2)* on a posted vendor bill prepares the
  document that reduces the deduction after the supplier corrected the tax
  base of an unrecoverable receivable, or raises it again after the
  supplier's later change, from the number of the supplier's opravný
  daňový doklad, the day and the tax entered. The module cannot find these
  cases, the trigger is outside the books; it keeps the arithmetic of
  odst. 6 over all four kinds of correction and the two calendar years of
  odst. 8. Odst. 5 (assignment) is not checked.
- The overdue-bill wizard takes only what the unpaid part still holds
  where a creditor's correction already reduced the deduction (odst. 6).

Changed
~~~~~~~

- A posted § 74b reduction cannot be reset to draft while a posted document
  gives it back.
- *Stav § 74b* reads "Odpočet snížen (§ 74b)" and "Odpočet zčásti nebo
  zcela vrácen (§ 74b)": it now covers both pairs of paragraphs.

[19.0.1.20.0] — 2026-11-25
--------------------------

Added
~~~~~

- **§ 74b for bills payable in instalments.** Each instalment has its own
  six months, counted from the month it fell due. The wizard prepares one
  document per instalment whose time limit ran out, dated on that
  instalment's last day, for the part of the instalment unpaid on the
  deciding day as a share of the whole bill. The document names its
  instalment (*Splatnost splátky (§ 74b)*); the bill stays in the wizard
  for its later instalments.

Changed
~~~~~~~

- **Vrátit odpočet (§ 74b odst. 4)** measures what is still owed on the
  corrected debts only, so paying a corrected instalment gives its deduction
  back although a later instalment is unpaid. Nothing changes for a bill
  due on one day.
- *Lhůta § 74b odst. 3* on a bill in instalments is that of its oldest
  instalment not corrected yet (it was that of the last instalment).
- The reclaim never exceeds the deduction claimed on the bill, and an
  exchange difference reconciled against the bill no longer moves the
  two-year limit of odst. 9.

Fixed
~~~~~

- **A bill due on the last days of a month was not offered on the last day
  of its six months** when that month is shorter (due 31. 8., asked on
  28. 2.): the search went six months back to the day. It was found from
  the next day on, so a correction could only be late, not lost.

[19.0.1.19.0] — 2026-11-24
--------------------------

Added
~~~~~

- **Oprava odpočtu daně (§ 74b odst. 3).** A wizard finds the vendor bills
  not paid in full by the last day of the sixth calendar month after the
  month they fell due and prepares, as drafts, the document that reduces the
  deduction in proportion to the unpaid part. It is a vendor credit note for
  zero carrying the bill's own tax and the bad-debt flag P, so it lowers
  ř. 40 / 41, shows on ř. 34 and is a B.2 row of the kontrolní hlášení, and
  the supplier's balance does not move. The second sentence of odst. 3 for
  quarterly payers and the transitional rule of zákon č. 461/2024 Sb. (no
  correction of a deduction that arose before 2025) are applied.
- **Vrátit odpočet (§ 74b odst. 4)** on a corrected bill prepares the mirror
  document for the tax of what was paid since, counting what was already
  given back (odst. 6), until the end of the second calendar year after the
  last payment (odst. 9).
- The correction is dated on the day the law names; where that period is
  locked the wizard refuses instead of letting Odoo move the date, and
  offers to date the corrections on the day entered.
- Bills payable in instalments are listed and left to the accountant.

[19.0.1.18.1] — 2026-11-22
--------------------------

Changed
~~~~~~~

- The base form's *Difference identification date* stays hidden on a return
  that is not an additional one, also where this module's view takes over
  its visibility (``l10n_cssk_vat_return_base`` 19.0.1.14.0). *Důvody
  zjištěny dne* is unchanged.

[19.0.1.18.0] — 2026-11-21
--------------------------

Changed
~~~~~~~

- **ř. 31 (třístranný obchod, dodání prostřední osobou) is computed**, from
  ``-VAT 31``, the tag of the middle party's supply tax ``l10n_cz_ec_sales``
  now adds; ř. 30 already read ``VAT 30``. It was a manual line because no
  tax in the l10n_cz chart carried the tag. Existing databases get the change
  by migration; a value typed into ř. 31 of an existing return survives as an
  override.

[19.0.1.17.1] — 2026-11-21
--------------------------

Fixed
~~~~~

- **A return for a period with nothing in it is marked as such in the XML.**
  ``VetaD/@trans`` was never written. It is now ``A`` when the period has any
  figure and ``N`` when every row is zero ("Vznikla-li daňová povinnost,
  uveďte A. Nevznikla-li daňová povinnost uveďte N.", DPHDP3 03.01.04). On a
  dodatečné it follows the period's own figures, not the differences filed.

[Unreleased]
------------

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **19.0.1.15.0 (2026-11-05), not yet on 18.0:** DPHDP3 row captions,
  ``row_names.py`` and the 1.15.0 migration. 18.0's data file carries the same
  placeholders.
- **19.0.1.17.0 (2026-11-12), not yet on 18.0:** deductions rounded down.
  18.0's ``_cz_whole`` still rounds every amount half up, in either direction.

Open
~~~~

- **Rows 14 and 48 of the form have no line definition.** The pinned schema
  (current, byte-identical to EPO's) has ``opr_dane_zd`` / ``opr_dane_dan``
  (ř. 14, oprava základu daně osobou povinnou k dani) and ``kor_odp_zd`` /
  ``kor_odp_plne`` / ``kor_odp_krac`` (ř. 48, korekce odpočtů podle § 74a),
  but no row of the version computes them or writes them to the XML.

Carried over
~~~~~~~~~~~~

- **ř. 47 for periods already booked is derivable, and deliberately not
  derived.** ``account_asset_management`` sets ``asset_id`` on a vendor
  bill's own line at post time, so where that module is in use the asset
  acquisitions are a recorded fact and ř. 47 could be computed for history.
  The 1.14.0 migration's first note claimed otherwise and has been
  corrected. Doing it needs a reviewable wizard rather than an unattended
  upgrade — the asset module is optional, the link is absent for assets
  entered by hand or imported from a legacy register, ``tax_tag_ids`` is
  lock-date protected, and re-tagging a filed period adds reporting to a
  return that was already filed.

[19.0.1.17.0] — 2026-11-12
--------------------------

Changed
~~~~~~~

- **Deductions round down, output tax up.** A deduction row (ř. 40 – 47, the
  amounts of ř. 52 and 53, ř. 60, and the total ř. 63) is now rounded down to
  the crown, towards minus infinity; output tax and ř. 61, 62, 64 – 66 still
  round up. § 146 odst. 1 daňového řádu says only "Daň se zaokrouhluje na celé
  koruny nahoru", and rounding a deduction up let it grow by up to a crown per
  row; the accountant confirmed the practice as "výstup nahoru, odpočet dolů".
  A return already filed is not affected; one computed again files up to a
  few crowns more tax than before. A dodatečné přiznání of a return filed
  before this version differences against that return rounded the new way,
  its total rows summed again to match, so the dodatečné adds up. On a row
  the old rounding raised by a crown, that crown stays claimed.

[19.0.1.16.1] — 2026-11-09
--------------------------

Fixed
~~~~~

- A document flagged as a bad-debt correction stays on ř. 1/2 or ř. 40/41 as
  well as ř. 33/34 (GFŘ information of 4. 12. 2019). It used to leave the
  ordinary rows and, since ř. 62/63 do not add ř. 33/34, the correction never
  changed the tax due and the return disagreed with the kontrolní hlášení. A
  return already filed with such a document may need a dodatečné přiznání.

[19.0.1.16.0] — 2026-11-05
--------------------------

Fixed
~~~~~

- **An intra-Community sale got two taxes, and a service kept Czech VAT.**
  ``l10n_cz`` names the domestic *goods* sale taxes (``21% G``, ``12% G``) as
  the originals of ``0% EU S`` as well as of ``0% EU G``, so under the
  Intra-Community position a goods line got both ``0% EU G`` and ``0% EU S``,
  and the base was declared twice, on ř. 20 and ř. 21, in the kontrolní
  hlášení and in the souhrnné hlášení. The amounts stayed right, so the
  document looked fine. A service with ``21% S`` was not mapped at all and
  was invoiced with Czech 21 %. ``0% EU S`` now replaces ``21% S`` and
  ``12% S`` and no longer the goods taxes, on install, on loading the Czech
  chart and on upgrade. Posted documents keep the taxes they were posted
  with. The same defect is in Odoo's ``l10n_cz`` on 19.0 and master.

[19.0.1.15.0] — 2026-11-05
--------------------------

Changed
~~~~~~~

- **Every DPHDP3 row carries the caption of the form.** The 74 rows were
  named "R1 tax_base", "R40 in_full_amount" and so on. They now carry the
  wording of vyhláška č. 387/2025 Sb., příloha č. 1, for their row and
  column, joined to the EPO attribute through EPO's structure description —
  column, rate and row, most specific first, e.g. *Základ daně — základní
  sazba — Dodání zboží nebo poskytnutí služby s místem plnění v tuzemsku*.
- The upgrade renames rows, and lines of existing returns, still carrying a
  placeholder an earlier release shipped, and keeps any name a user typed —
  the same rules as ``l10n_sk_vat_return``.

[19.0.1.14.1] — 2026-11-05
--------------------------

Fixed
~~~~~

- Slovak and Czech catalogues: translated the strings that were still English.

[19.0.1.14.0] — 2026-10-29
--------------------------

Added
~~~~~

- **ř. 47 — hodnota pořízeného majetku.** ``l10n_cz`` declares
  ``VAT 47 Base`` and ``VAT 47 Total`` in its tax report and ships no tax
  carrying either, so *hodnota pořízeného majetku vymezeného v § 4 odst. 4
  písm. d) a e)* filed 0.00 on every return this module has produced.
  Checked against a Czech agenda's own filed returns for 11 periods between
  2021-09 and 2025-11, the row carried millions of crowns of base in a single
  month on every one of them — so the shipped chart could not produce a
  correct return for any taxpayer that buys fixed assets.

  The missing fact is per-document and binary — is this purchase a long-term
  asset? — and Odoo has nowhere to put it, so it goes where the return
  already reads from: the tax. Every purchase tax whose acquisition is
  deductible on ř. 40–44 now has a *Majetek* twin (``21% G Majetek``,
  ``21% EU G Majetek``, …; 16 of them on the shipped chart), identical to its
  source in rate, repartition, accounts and deduction tags, and additionally
  carrying the ř. 47 tags: ``VAT 47 Base`` on the base repartition and
  ``VAT 47 Total`` on the **positive** tax leg, so ``od_maj``'s unsigned
  formula is unchanged. Picking a twin reports the acquisition on ř. 47 as
  well as on ř. 40–44, with no other change to the return.

  The twins follow the historical-rate generator, so each exists at every
  Czech rate since 2004 (56 archived clones) and a history import can report
  a 15 % asset purchase on ř. 47. ř. 9 (new means of transport), ř. 42 (daň
  zaplacená celnímu orgánu, shipped at 0 %) and ř. 32 (osvobozené dovozy)
  deliberately get no twin — see ``CZ_ASSET_SOURCE_TAGS``.

[19.0.1.13.0] — 2026-10-29
--------------------------

Fixed
~~~~~

- **The Extra-Community position could not tell goods from services.**
  ``l10n_cz`` points BOTH extra-Community service taxes at the domestic
  **goods** tax, so one 1 000 CZK line carrying ``21% G`` was mapped onto
  three taxes — ``21% EX G``, ``21% EX S`` and ``0% EX G.Custom`` — and the
  same purchase was declared on ř. 7, ř. 12 and ř. 42 while ř. 43 deducted
  420.00 against a real 210.00. The bill still totalled 1 000.00, because
  each self-assessment cancels itself, so nothing on the document disagreed.
  In the other direction ``21% S`` mapped to nothing at all, so a service
  bought from outside the EU kept the Czech 21 % the supplier never charged
  and was never self-assessed. ``0% EX G.Custom``'s own auto-mapping is
  reported but deliberately left alone.

[19.0.1.12.0] — 2026-10-27
--------------------------

Fixed
~~~~~

- **Whole crowns by the rule, not by banker's rounding.** Tax rows (daň na
  výstupu, odpočet, ř. 62 – 66) are rounded up to the next crown, as § 146
  odst. 1 daňového řádu says ("Daň se zaokrouhluje na celé koruny
  nahoru"); bases and values to the nearest crown, half away from zero; the
  ř. 52 / 53 coefficients up to a whole percent (§ 76 odst. 3 ZDPH). The
  export used ``'%.0f'``, which rounds a half to the even crown: 1 002.50
  of base was filed as 1 002.
- **A dodatečné přiznání files the differences.** Every row now states the
  difference from the return it amends ("V dodatečném přiznání se uvádí
  pouze rozdíly od údajů, ze kterých byla stanovena poslední známá daň",
  pokyny 25 5412), and ř. 66 the difference from the last known tax. It
  filed the full values of the period, so ř. 66 claimed the whole period's
  tax again. The rows on screen keep the full values. A dodatečné/opravné
  (E) raised from a dodatečné differs from what that dodatečné amended.

- **The settlement of a dodatečné přiznání is ř. 66.** *To pay* read ř. 64 /
  65, which a dodatečné leaves empty, so it showed nothing to pay; it now
  shows the difference against the poslední známá daň.

Changed
~~~~~~~

- A dodatečné (D) or dodatečné/opravné (E) return must be created with
  *Amended / corrective* on the filed return: without the return it amends
  there is nothing to state differences from, and the export says so.

[19.0.1.11.0] — 2026-10-27
--------------------------

Fixed
~~~~~

- **ř. 46 and ř. 62 – 66 are computed.** They were manual lines, so a return
  filed vlastní daň, nadměrný odpočet and the totals as 0 unless every one
  was overridden by hand. They now follow the EPO structure's own
  definitions (ř. 62 = 1 … 13 − 61, ř. 63 = 46 + 52 + 53 + 60, ř. 64 / 65
  the positive difference, ř. 66 the difference on a dodatečné přiznání
  only), summed from the rows as filed so the totals foot. An override on
  any of them is kept. The § 108 odst. 4 písm. g) and h) tax, which has no
  row of its own, still has to be added to ř. 62 by override.
- **One discovery date.** The return had two (the shared one, asked for on
  an amendment, and the Czech *Důvody zjištěny dne* the XML read); they are
  now the same field, and existing values of the Czech one are kept.
- The settlement (*To pay / (refund)* and the excess carry-forward) now
  works for Czech returns: the version names ř. 64 and ř. 65.
- Content checks: ř. 64 and ř. 65 must not be negative and are never both
  filled.
- The bundled ``dphdp3_epo2.xsd`` is refreshed to the published structure
  03.01.04 (documentation changes only), ``verzePis`` states that version,
  and both are pinned in ``data/SCHEMA_VERSION`` with a test.

[19.0.1.10.0] — 2026-09-29
--------------------------

Fixed
~~~~~

- **DPHDP3** ``VetaD`` now carries ``c_okec`` (the company's CZ-NACE 2025 code) and
  ``d_poddp`` (the filing date); EPO reports both missing as serious errors
  (checked live in test mode, 2026-09-29).

Added
~~~~~

- **ř. 33 / ř. 34 from flagged documents.** A document marked as a bad-debt
  correction leaves every ordinary row — figure and drill-down alike — and its
  tax goes to ř. 33 (creditor, positive for the § 46 reduction) or ř. 34
  (debtor, positive for the § 74b return of the deduction), on top of any
  hand-tagged ``VAT 33`` / ``VAT 34`` entry. ř. 34 was a manual line and
  becomes a tag line (migration 19.0.1.9.0; a typed value survives as an
  override).

- The filer block (``VetaP``) comes from ``l10n_cz_statutory``: typ_ds F for a
  natural person, address, oprávněná osoba, sestavil, zástupce.
- ``d_zjist`` (*Důvody zjištěny dne*) on a dodatečné return, required before
  export; ``typ_platce`` from the company's VAT status.

Fixed
~~~~~

- **"Dodatečné" exported E, which the form reads as "dodatečné/opravné".**
  The XSD's ``dapdph_forma`` is B / O / **D** dodatečné / **E**
  dodatečné/opravné; the type labelled *Dodatečné* carried E and D did not
  exist, so every dodatečné přiznání filed through this module declared itself
  a correction of a dodatečné one. D now exists and E is labelled for what it
  is (migration 19.0.1.8.0). Returns already exported are not touched.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **Intra-Community purchase-tax mapping (2026-09-27): does NOT port as-is.**
  18.0 ``l10n_cz`` has no Intra-Community fiscal position at all (only
  Domestic and Private-EU, mapping via ``tax_ids/tax_src_id``), so an EU vendor
  bill there has nothing to map through. What 18.0 needs is a position with
  ``21% G``→``21% EU G`` etc. as ``account.fiscal.position.tax`` rows; decide
  with Radovan before building it.

Fixed
~~~~~

- **An EU vendor bill kept the domestic VAT instead of self-assessing it.**
  ``l10n_cz`` ships ``21% EU G``, ``12% EU G``, ``21% EU S`` and ``12% EU S``
  with an empty ``original_tax_ids`` (the Extra-Community taxes are mapped), so
  the Intra-Community fiscal position mapped nothing: ``21% G`` stayed
  ``21% G`` and 30.00 of goods from a Slovak supplier was billed at 36.30. The
  four are now linked to ``21% G`` / ``12% G`` / ``21% S`` / ``12% S`` on
  install, on every Czech chart load and by the 19.0.1.7.0 migration. Links
  are only added, so a hand-made mapping survives; posted moves are not
  rewritten.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.1.0.1] — 2026-07-04
-------------------------

Changed
~~~~~~~

- Export/validation now flows through the shared statutory submission pipeline of
  ``l10n_cssk_vat_return_base`` (kontroly run before render; XML rendered → validated →
  attached in one path). (Wave 3)

[2026-07-02] — Wave 2 (robustness)
----------------------------------

Added
~~~~~

- Pre-export preflight checks (``_cssk_preflight_export``) run before the DPHDP3 XML is generated.

Changed
~~~~~~~

- Locked filed copy retained on submit (filed-history integrity).

[2026-07-01] — Wave 1 (correctness)
-----------------------------------

Changed
~~~~~~~

- Statutory rounding unified to HALF-UP (``l10n_cssk_core`` ``statutory_round()``/``statutory_whole()``),
  replacing banker's ``round()`` / truncation.
- Multi-company ``ir.rule`` (``company_id in company_ids``) added so returns no longer leak across companies.

Fixed
~~~~~

- EPO Pisemnost/DPHDP3 XML: empty attributes now emitted as ``None`` (omitted) instead of ``""``
  (which was XSD-invalid).

[2026-06-30] — Baseline & i18n
------------------------------

Added
~~~~~

- Czech VAT return (přiznání k DPH / DPHDP3) on the shared VAT-return framework
  (``l10n_cssk_vat_return_base``), CE-clean — computes from the core l10n_cz tax tags
  (no Enterprise ``account_reports``).
- 48 tag-based base/tax lines (obrat23/dan23/…) auto-computed from move-line tags.
- EPO Pisemnost/DPHDP3 XML export (VetaD / VetaP / Veta1–Veta6), mirroring the Odoo EE structure.
- cs_CZ jsonb translations (i18n sweep).
