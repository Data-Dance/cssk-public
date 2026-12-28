=========
Changelog
=========

All notable changes to **l10n_cz_kh** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Changed
~~~~~~~

- **The section of a draft in the statutory footprint preview** (19.0.1.16.1).
  Nothing is stored on the draft; the statement still reads posted documents
  only.

Added
~~~~~

- **The new kinds of correction in A.4 and B.2** (19.0.1.16.0, vyhláška
  č. 254/2026 Sb.). For periods from 1. 1. 2027 ``zdph_44`` states S (small or
  overdue receivable), F (§ 46fa, A.4 only) and L (§ 42a / § 74a) apart from
  P. The period decides, not the day of filing: a statement for an earlier
  period keeps N, P and A. All of them are reported whatever the amount,
  except a former payer's correction for a customer without a Czech DIČ,
  which stays in A.5. The bundled ``dphkh1_epo2.xsd`` is the published
  structure 03.01.17 of 20. 11. 2026 and ``verzePis`` states it.
  Ported to 18.0 as 18.0.1.12.0 on 2026-12-21.

- **Print → … (PDF)** (19.0.1.15.0): a readable copy of the filing read from the
  filed XML, with the file's SHA-256 (layout in ``l10n_cz_statutory``).
  Ported to 18.0 as 18.0.1.11.0 on 2026-12-09.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- ``pomer`` from the taxes (below). DISCHARGED 2026-11-26 (18.0.1.10.0) —
  do not port this again. ř. 42 out of the statement: 18.0.1.10.1.

- **Triangular trade out of the statement** (19.0.1.14.1, below). 18.0 ships
  the middle party's 0 % taxes in ``l10n_cz_ec_sales`` as well, so its A.2
  takes the ř. 30 acquisition too. Owed to 18.0 with its migration.

Fixed
~~~~~

- **Triangular trade stays out of the statement** (19.0.1.14.1). The middle party's
  acquisition (ř. 30 of the přiznání) went to A.2 like any acquisition from an
  EU supplier, although it is none of the rows A.2 sums: § 17 odst. 5 puts the
  tax on the final customer. Its supply (ř. 31) belongs on the souhrnné
  hlášení. A line that reports only those rows is now left out, whichever
  direction; the upgrade recomputes lines already posted.

- **An import the customs office assessed (ř. 42) is not reported**
  (19.0.1.12.1). A bill with the chart's *0% EX G.Custom* was listed in B.3
  with its base and no tax; the kontrolní hlášení does not carry imports,
  and B.2 and B.3 are the deduction of ř. 40 and 41.

Added
~~~~~

- **``VetaB2/pomer`` follows the bill.** It was always written N. A purchase
  tax can be ticked *Poměrný odpočet (§ 75)*, and a B.2 row whose bill
  carries such a tax is filed with ``pomer="A"``. The flag is shown on the
  row and a value set on an overridden row survives a recompute.


Changed
~~~~~~~

- **The date of supply of a received document is its delivery date** where the
  company keeps the VAT period of its bills in the taxable supply date
  (``l10n_cssk_core`` 19.0.1.22.0, *VAT period of received documents*).
  Without that setting, and on every issued document, nothing changes.

Fixed
~~~~~

- **The tax of a row is the tax the bill or invoice posted**, also on a
  document with a discount line and on self-assessed acquisitions (A.2,
  B.1), through ``l10n_cssk_kv_kh_base`` 19.0.2.4.3. They were computed line
  by line and could differ from the ledger, and from the DPH return, by a
  haléř.

- **Installing Slovak or Czech failed.** One code message (the bad-debt correction on A.4) had no ``#. module:``
  comment in the template and both catalogues, and Odoo 19's PoFileReader
  stops on such an entry, so loading either language failed in every
  database with this module installed. The line is restored; the same
  defect as cssk-public#33 in l10n_sk_vat_return.

Added
~~~~~

- **``zdph_44`` from the document** on A.4 and B.2 (N, P or A) instead of a
  hard-coded N, and a flagged correction is reported on its own A.4 / B.2 row
  **whatever its amount** — the A.5 / B.3 aggregate has no ``zdph_44`` to
  carry the flag.

- The filer block (``VetaP``) comes from ``l10n_cz_statutory``.
- **Answering a výzva**: *Č.j. výzvy* (``c_jed_vyzvy``) and *Odpověď na výzvu*
  (``vyzva_odp`` B — no obligation to file, P — last filing confirmed). An
  answer carries no rows in A, B or C, as the form requires.
- *Důvody zjištěny dne* (``d_zjist``) for a následné hlášení; the export
  refuses a následné one with neither it nor the č.j. výzvy.

Fixed
~~~~~

- **"Následné" exported E, which the form reads as "následné/opravné".**
  ``khdph_forma`` is B / O / **N** následné / **E** následné/opravné; N did not
  exist. Added, and E relabelled (migration 19.0.1.7.0). Statements already
  exported are not touched.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **19.0.1.6.6 (2026-09-21), not yet on 18.0.** The resolver reads a
  cash-basis entry through ``_cssk_vat_document`` (commit 02eda35); ports with
  the ``l10n_cssk_kv_kh_base`` change it depends on.

[19.0.1.14.0] — 2026-11-30
--------------------------

Changed
~~~~~~~

- "A legal person files monthly" (§ 101e odst. 1) is a blocking readiness
  item; a legal person's statement is not compared with the VAT return's
  period.

[19.0.1.13.0] — 2026-11-29
--------------------------

Changed
~~~~~~~

- **A legal person's new kontrolní hlášení opens monthly**, whatever its VAT
  period and its previous statements: § 101e odst. 1 ZDPH has it filed for
  each calendar month. A natural person's follows its previous statement or
  VAT return (odst. 2). A company whose person type is not set is left to the
  general rule. Only the default: a quarterly statement of a legal person is
  still not refused.

- **A quarterly statement of a legal person is refused at export**
  (§ 101e odst. 1). "Legal person" is what the XML states, ``typ_ds`` from
  ``l10n_cz_statutory``'s ``l10n_cz_epo_natural_person``; a company with no
  person type is filed, and so checked, as one. Saving is not refused.

- The kind of statement shows as *Druh kontrolního hlášení* (DPHKH1
  ``khdph_forma``) instead of the shared *Filing Type*.

[19.0.1.11.0] — 2026-11-09
--------------------------

Added
~~~~~

- section A.3, investment gold, from the chart's investment gold tax.

[19.0.1.10.3] — 2026-11-09
--------------------------

Fixed
~~~~~

- The 10 000 Kč split of A.4/A.5 and B.2/B.3 reads the document total in
  company currency. It compared the document's own currency with the limit.
- An old § 44 correction (``zdph_44="A"``) exports the tax only, as the GFŘ
  information of 4. 12. 2019 requires.
- A flagged bad-debt correction without a Czech DIČ is refused instead of
  dropping into the A.5 aggregate, where the flag is lost.

[19.0.1.10.2] — 2026-11-05
--------------------------

Fixed
~~~~~

- **The KH form showed two sets of section tabs** in a database with a Slovak
  company too: the Czech sections now show only on a Czech statement.

[19.0.1.10.1] — 2026-11-05
--------------------------

Fixed
~~~~~

- Slovak and Czech catalogues: translated the strings that were still English.

[19.0.1.10.0] — 2026-10-27
--------------------------

Fixed
~~~~~

- **A row override reaches the export.** Ticking *Override* on a section
  row and correcting its amounts now changes the standard / reduced-rate
  columns the XML files, and the correction survives *Compute*. The
  sections were read-only and the override changed two columns no Czech
  export reads. A.1 / B.1 rows of one document with two § 92a codes keep
  separate overrides.
- **The § 92a code set on the sale "0% RC" tax counts.** The supplied side
  of the reverse charge is recognised by its ř. 25 row as well as by the
  *Reverse charge* mark, and the code field appears on that tax. A code set
  on it was ignored, so a sale without a coded product could not be
  exported.
- The help of *KH commodity code (§92a)* lists the codes as the Pokyny
  k vyplnění KH do: 6 is goods originally provided as a guarantee, 7 goods
  after an assigned retention of title, 11 emission allowances, 12 – 21 the
  named commodities. It called 6 "emission allowances".

[19.0.1.9.1] — 2026-10-27
-------------------------

Fixed
~~~~~

- The bundled ``dphkh1_epo2.xsd`` is refreshed to the published structure
  03.01.15 of 11. 8. 2026 (documentation changes only) and ``verzePis``
  states it.
- The amendment button on a Czech statement reads *Opravné / následné*
  (§ 101f ZDPH) instead of the Slovak *Dodatočný / opravný*.

[19.0.1.9.0] — 2026-10-27
-------------------------

Fixed
~~~~~

- **Section C (VetaC) totals were crossed.** The A.1 total was written as
  ``rez_pren23`` and the B.1 total as ``pln_rez_pren``; ``rez_pren5`` (B.1 at
  the reduced rate) was never written and ``celk_zd_a2`` held only A.2's
  standard rate. They now follow the structure: ``pln_rez_pren`` = A.1 (ř. 25),
  ``rez_pren23`` / ``rez_pren5`` = B.1 (ř. 10 / 11), ``celk_zd_a2`` = all of
  A.2 (ř. 3, 4, 5, 6, 9, 12, 13).
- **The second reduced rate (10 %, until 31. 12. 2023) is reported in
  ``zakl_dane3`` / ``dan3``**, not merged into ``zakl_dane2``. A 10 % line in a
  later period — a correction of such a supply — goes there too, as the form
  requires. Section C's reduced-rate totals include it.
- **A.1 / B.1: one row per §92a commodity code.** A document carrying two kinds
  of reverse-charge supply was filed on one row under the first code. A row
  without a code now blocks the export, naming the document — it used to be
  filed as code 1 (gold).
- **A.1 from the stock "0% RC" sale tax.** The supplied side of a § 92a
  reverse charge is recognised by its VAT-return row (ř. 25) as well as by the
  reverse-charge flag, which only the purchase taxes carry; A.1 used to stay
  empty, and its base was reported in a reduced-rate column A.1 does not have.
- **Czech VAT charged to an EU customer is a domestic supply** (A.4 / A.5); it
  used to be dropped as an intra-EU supply. A.4 now requires a Czech DIČ, so a
  customer known only by another member state's VAT number is reported in A.5.
- **A service from outside the EU (ř. 12 / 13) is reported in A.2**, not B.2,
  with no supplier identification. **An import of goods (§ 23, ř. 7 / 8) is
  not reported at all**, as the Finanční správa's guidance on the form says.
- **A.2 uses the VIES country code**: Greece is ``EL`` and Northern Ireland
  ``XI``, not ``GR`` / ``GB``.
- The A.2 section label cited § 108 odst. 1; it is § 108 odst. 2 a 3.
- The upgrade re-assigns the section of existing posted lines. Statements
  already computed keep their rows until you recompute them.

[19.0.1.6.6] — 2026-09-21
-------------------------

Fixed
~~~~~

- **Cash-basis entries are classified by the document they settle.** Shares
  the ``l10n_cssk_kv_kh_base`` fix: a tax "Based on Payment" no longer puts an
  unpaid document into the KH, and Odoo's cash-basis entry is read with the
  settled document's type and partner instead of as a partnerless entry. The
  upgrade re-resolves the affected lines.

[19.0.1.6.5] — 2026-09-17
-------------------------

Fixed
~~~~~

- **An Administrator could not open it.** An accounting **Administrator**
  could reach a control statement (KH DPH) but not its sections and hit *not
  allowed to access*. On Community, ``account.group_account_manager`` does not
  imply ``account.group_account_user`` (and on Enterprise
  ``account_accountant`` only adds ``group_account_basic``), so a model
  granted to ``group_account_user`` alone is closed to an Administrator who
  lacks "Show Full Accounting Features". The control statement already granted
  it; the section models did not. ``group_account_manager`` now has the same
  access as ``group_account_user`` on the sections A.1–A.5 and B.1–B.3. Takes
  effect on module update.

[19.0.1.6.4] — 2026-09-17
-------------------------

Fixed
~~~~~

- **A statement computed on existing accounting came out empty.** Every line's
  control section was computed when ``l10n_cssk_kv_kh_base`` installed, before
  this module's resolver was loaded, and nothing recomputed it afterwards — so
  on a database with history every line kept no section and the statement
  had nothing to populate, with no error. The install hook now recomputes the
  section on all posted lines of the CZ companies, and the upgrade to
  19.0.1.6.4 repairs databases that were already installed.

[19.0.1.6.3] — 2026-09-13
-------------------------

Fixed
~~~~~

- **Code translations that Odoo was never loading.** An entry whose references
  are ``code:addons/...`` is treated as a Python translation only if it carries
  the extracted comment ``#. odoo-python`` — ``_load_python_translations``
  filters on exactly that and never on the reference. Without it an entry can
  name the right ``.py``, carry a correct msgstr, pass ``msgfmt --check``, and
  be silently ignored for ever. This module's hand-added entries were in that
  state. Repaired by ``tools/fix_po_code_comments.py``, which is also the CI
  check; the offline exporter now emits the comment itself.

[19.0.1.6.2] — 2026-09-13
-------------------------

Fixed
~~~~~

- **Terms the translation catalogue never carried.** Strings that reach the
  user were absent from the template — a field with no ``string=``, a mixin
  field addressed to the abstract model's ``ir.model.fields`` row rather
  than each concrete one, or a whole category the offline exporter never
  emitted. An absent term cannot be translated and shows English in an
  otherwise Czech screen. The template and the catalogues now carry them,
  and the Czech is written.

[19.0.1.6.1] — 2026-09-13
-------------------------

Fixed
~~~~~

- The same pre-migration collapse and post-migration assertion as the
  Slovak side. Expected to be a no-op here — the Czech types always had
  xmlids on a single version — which is precisely why it is worth
  asserting rather than assuming.

[19.0.1.6.0] — 2026-09-12
-------------------------

Changed
~~~~~~~

- The three type records (``cz_kh_type_B`` / ``_O`` / ``_E``) point at
  ``country_id`` instead of ``version_id``. Their xmlids are unchanged, so
  they are updated in place and nothing here needs remapping — see
  ``l10n_cssk_kv_kh_base`` 19.0.2.0.0.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.1.1.1] — 2026-08-14
--------------------------

Fixed
~~~~~

- Section rows were selected by a raw accounting-date range instead of the
  shared period helper, so the control statement could disagree with the VAT
  return it reconciles against — in particular over a deduction claimed in a
  later period than the bill was booked.

[19.0.1.0.4] — 2026-07-14
-------------------------

Fixed
~~~~~

- Received-document sections **A.2, B.1, B.2** now export the supplier's evidence
  number (``move.ref``) as ``c_evid_dd`` instead of our internal move name — KH §101c
  requires the number as stated by the supplier. Issued sections (A.1, A.4) keep our
  own number.
- Detail rows now report DUZP from ``taxable_supply_date`` when set (e.g. advance tax
  documents: the payment date), falling back to the invoice date as before.

[19.0.1.0.3] — 2026-07-04
-------------------------

Changed
~~~~~~~

- Now inherits the shared ``cssk.control.statement.section.mixin`` — removed ~55 lines of
  duplicated section-classification code; the A5/B3 aggregate rows now carry their source
  detail lines. (Wave 3)
- Adopted ``normalize_vat()`` from ``l10n_cssk_core`` for DIČ handling.
- Manual section overrides now survive a recompute (snapshot/re-apply). (Wave 3)

[2026-07-02] — Wave 2 (robustness)
----------------------------------

Added
~~~~~

- Pre-export preflight checks (``_cssk_preflight_export``) before the DPHKH1 XML is generated.

Changed
~~~~~~~

- Locked filed copy retained on submit (filed-history integrity).

[2026-07-01] — Wave 1 (correctness)
-----------------------------------

Changed
~~~~~~~

- Statutory rounding unified to HALF-UP (``statutory_round()``/``statutory_whole()``).
- Multi-company ``ir.rule`` (``company_id in company_ids``) added so control statements no longer
  leak across companies.

Fixed
~~~~~

- EPO Pisemnost/DPHKH1 XML: empty attributes now emitted as ``None`` (omitted) instead of ``""``
  (XSD-invalid).

[2026-06-30] — Baseline & i18n
------------------------------

Added
~~~~~

- Czech VAT control statement (Kontrolní hlášení / DPHKH1) on ``l10n_cssk_kv_kh_base``:
  per-document A1–B3 sections with the 10 000 CZK split (A4/B2 detail vs A5/B3 aggregates),
  reverse-charge supplies/acquisitions to A1/B1, EU acquisitions to A2.
- EPO Pisemnost/DPHKH1 XML export (VetaD/VetaP, per-document VetaA1/A2/A4/B1/B2 rows, VetaA5/B3
  aggregates, VetaC control totals), validated against the official DPHKH1 XSD
  (``data/dphkh1_epo2.xsd``, ``schema.assertValid``).
- cs_CZ jsonb translations (i18n sweep).
