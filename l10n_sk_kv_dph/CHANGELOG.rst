=========
Changelog
=========

All notable changes to **l10n_sk_kv_dph** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Carry-over to 18.0: the posted D and O of 19.0.2.12.1.

Carry-over to 18.0: the FO / FP correction of 19.0.2.6.0. DISCHARGED (18.0.2.4.0).

Carry-over to 18.0: the posting check and the B.1 / B.2 rule of 19.0.2.9.0. DISCHARGED (18.0.2.7.0; debit notes not held there, as they still report in B.2).

Carry-over to 18.0: internal credit notes left out of the statement (19.0.2.10.0). DISCHARGED (18.0.2.8.0).

Carry-over to 18.0: the full IČ DPH column and the column totals of 19.0.2.11.0. DISCHARGED (18.0.2.9.0).

[19.0.2.14.2] — 2026-12-22
--------------------------

Changed
~~~~~~~

- The KV DPH section of a draft is shown in the statutory footprint preview.
  Nothing is stored on the draft; the statement still reads posted documents
  only.

[19.0.2.14.1] — 2026-12-14
--------------------------

Changed
~~~~~~~

- The export's message about a missing IČ DPH in A.2, B.2 or B.3.2 no longer
  only tells the user to fill it in. For a counterparty not registered for VAT
  it says to correct the tax on the document, and never to enter the DIČ.

[19.0.2.14.0] — 2026-12-03
--------------------------

Changed
~~~~~~~

- **A taxed sale booked straight into a cash journal goes to D.1, not
  D.2.** A move of type *entry* in a journal of type *cash*, to a customer
  who is not a taxable person, is a pokladničný doklad. A payer takes cash
  for a sale only through eKasa, so it is eKasa turnover (§ 78a ods. 8
  písm. a)), and a refund through the register nets against it. KROS
  Omega defaults its cash book the same way. An invoice paid in cash stays
  in D.2: eKasa records that payment as "úhrada faktúry", which is not
  turnover. A sale journal used for eKasa still needs the journal override,
  and Point of Sale still goes through ``l10n_sk_kv_dph_pos``. Like every
  entry, the move must declare ``cssk_vat_direction = sale``.

[19.0.2.13.1] — 2026-12-01
--------------------------

Fixed
~~~~~

- **A received credit note for a purchase outside the scope of VAT is not a
  C.2 row.** Under an untagged 0 % purchase tax (a flight, a foreign toll;
  ``l10n_sk_vat_return``'s *0 % MIMO*) it corrects no deduction and nothing
  B.1 / B.2 / B.3 could have reported, yet a credit note from a domestic or
  non-EU supplier reached C.2 with no tax, and posting asked for the
  supplier's numbers. Narrower than a rate test on C.2, which stays
  undecided: a 0 % tax carrying a tax grid still reports in C.2 as before.

[19.0.2.13.0] — 2026-11-29
--------------------------

Changed
~~~~~~~

- The kind of statement shows as *Druh kontrolného výkazu*, as tlačivo
  KVDPHv23 prints it, instead of the shared *Filing Type*.

[19.0.2.12.1] — 2026-11-25
--------------------------

Fixed
~~~~~

- **D and O of a row equal the posted tax lines of the document**, so the
  statement adds up to the DP DPH of the same period. Three cases filed a
  cent off (``l10n_cssk_kv_kh_base`` 19.0.2.4.3): a bill with discount or
  deposit lines whose VAT was pinned to the supplier's printed figure (B.2,
  B.3), a self-assessed acquisition rounded per line (B.1), and their
  credit notes (C.2).
- **O of a partial deduction is the tax line on the VAT account**, not D
  times the share of the tax. On a VAT of 32.91 deducted at 50 % the ledger
  holds 16.46 or 16.45 depending on the bill, and O now files that figure;
  B.3.1 / B.3.2 and the § 78a ods. 6 limit of 3 000 € count it the same way.

[19.0.2.12.0] — 2026-11-24
--------------------------

Changed
~~~~~~~

- **Dátum dodania of a received document is its delivery date** where the
  company keeps the VAT period of its bills in the taxable supply date
  (``l10n_cssk_core`` 19.0.1.22.0, *VAT period of received documents*). The
  taxable supply date then names the period B.1 / B.2 report the document
  in, and may not be the day of the supply. Without that setting, and on
  every issued document, nothing changes.

[19.0.2.11.0] — 2026-11-17
--------------------------

Changed
~~~~~~~

- **The section lists show the counterparty's IČ DPH in full**, country code
  included (``IE1234567WA``, not ``1234567WA``), which is how the statement
  files it. Asked for by accountants checking the statement against documents.
- **Every amount column has a total** at the foot of each section list, and
  the aggregate sections total their document counts.

[19.0.2.10.0] — 2026-11-10
--------------------------

Changed
~~~~~~~

- **Internal credit notes are left out of the statement.** A Slovak
  accountant confirmed that they do not belong in it: a wrongly booked bill
  is put right by the supplier's credit note, or by reopening the period,
  correcting it and filing a supplementary return and statement. A reversal
  of a received bill, credit note or entry that carries no supplier's number
  (Odoo's "Modify" or full cancellation, typically) is no longer reported, and
  neither is the document it cancels when it cancels it in full within the
  same period. A cash-basis entry's reversal is not affected.
- A new warning, ``KV_INTERNAL_STORNO``, names an internal credit note dated
  in another period than the document it cancels, or cancelling it only in
  part: the statement then disagrees with the VAT return, which still carries
  its tax.

[19.0.2.9.0] — 2026-11-10
-------------------------

Changed
~~~~~~~

- **A supplier's credit or debit note bound for C.2 does not post without the
  supplier's numbers**: its own (*Bill Reference*) and that of the invoice it
  corrects. Discovered missing only when the statement is prepared, the
  supplier's documents may no longer be at hand. Journal entries and Odoo's
  full cancellation are not held; an accounting administrator can pass
  ``l10n_sk_kv_skip_supplier_numbers`` to post historical documents.
- **B.1 and B.2 no longer fall back to internal numbers** either. The export
  refuses a row without the supplier's invoice number and names the document
  by our number.

Fixed
~~~~~

- **"Reversal of: BILL/…" was filed as the supplier's number.** Odoo's credit
  note wizard writes our number of the bill into the reference; on a Slovak
  supplier's bill it now leaves the reference empty, and a reference
  containing our number of the corrected bill is not taken as the supplier's.

[19.0.2.8.0] — 2026-11-09
-------------------------

Fixed
~~~~~

- **C.2 no longer falls back to internal numbers.** FO and FP are the
  supplier's; the tax administration cannot match our own. The export refuses
  a row without them and says which document needs the number. Confirmed by
  the accountant.

[19.0.2.7.0] — 2026-11-09
-------------------------

Fixed
~~~~~

- **§ 69 ods. 12 písm. a) až e) no longer reach A.2.** Only the recipient reports
  scrap, emission quotas, opted or forced property sales and collateral goods
  (B.1). A new sale tax, ``vs_rc_out_ae``, carries them; assign it to such
  supplies, including invoices of an open period.

Added
~~~~~

- Invoice warning for the 5 000 € base per category of mobile phones and
  integrated circuits (§ 69 ods. 12 písm. h) and i)).

[19.0.2.6.1] — 2026-11-09
-------------------------

Removed
~~~~~~~

- The old FO / FP layout kept for cancellation rows: no statement was filed
  with it. A C.1 / C.2 row of any kind now needs the corrected invoice's number.

[19.0.2.6.0] — 2026-11-09
-------------------------

Fixed
~~~~~

- **C.1 / C.2: FO and FP were filed the wrong way round.** Every vzor defines
  FO as the number of the corrective invoice and FP as the number of the
  original one. Both are plain invoice numbers, so the XSD could not see it.
  A cancellation row (kód opravy 1) of a row filed before this version still
  repeats it as it was filed.

[19.0.2.5.2] — 2026-11-05
-------------------------

Fixed
~~~~~

- **The KV DPH form showed two sets of section tabs** in a database with a Czech
  company too: the Slovak sections now show only on a Slovak statement.

[19.0.2.5.1] — 2026-11-05
-------------------------

Fixed
~~~~~

- Czech catalogue: translated the strings that were still English.

[19.0.2.5.0] — 2026-10-27
-------------------------

Fixed
~~~~~

- **D.1 files the eKasa turnover and the rate split.** ``SumaObratov`` is
  the turnover including VAT ("obrat", zákon č. 384/2025 Z. z., § 2 písm.
  z); before 2026 zákon č. 289/2008 Z. z., § 2 písm. ag)) and Z / D /
  ZZn / DZn the bases and taxes at the basic and the
  reduced rate. It filed the base as the turnover and every reduced-rate
  sale at the basic rate, with ZZn / DZn always 0. The D.1 tab shows the
  turnover and the four columns, and an override corrects them.

Removed
~~~~~~~

- The section hint on the § 69 ods. 12 sale tax (the field it set no
  longer exists; the tax still reaches A.2 by its reverse-charge mark).

[19.0.2.4.0] — 2026-10-27
-------------------------

Fixed
~~~~~

- **B.3.1 / B.3.2 is decided on the DEDUCTED tax**, as § 78a ods. 6 says
  ("celková suma odpočítanej dane zo zjednodušených faktúr 3 000 eur a
  viac"). It compared the tax charged, so receipts deducted at 50 % (fuel, a
  vehicle) were listed per supplier in B.3.2 from 3 000 € of tax instead of
  from 3 000 € deducted.
- **Debit notes (ťarchopisy) are reported in C.1 / C.2**, with a positive
  difference and the corrected invoice as its number. A debit note is an
  opravná faktúra under § 71 ods. 2; it was filed in A.1 / B.2 as a new
  supply. Applies to debit notes raised with Odoo's *Debit Note* button
  (``account_debit_note``).

Changed
~~~~~~~

- **D.1 (eKasa) is reachable**: set ``D.1`` as the *VAT control statement*
  section on the journal of an eKasa register (journal form, *Advanced
  Settings*) and its sales are reported as eKasa turnover rather than in D.2.
- **A section row can be corrected from the statement**: every section tab
  except D.2 has an *Override* toggle; the row's amounts become editable and
  the correction survives a recompute. The mechanism existed, but every tab
  was read-only and did not show it.

  ⚠️ Recomputing a filed period can now move receipts between B.3.1 and
  B.3.2, and debit notes from A.1 / B.2 to C.1 / C.2.

[19.0.2.3.0] — 2026-10-04
-------------------------

Changed
~~~~~~~

- **Odpočítaná daň (``O`` / ``OR``) is taken from the tax's repartition**, on
  B.1, B.2, C.2 and the B.3 aggregates. It used to be the whole tax. A tax set
  up to deduct 50 % (a vehicle under the 2026 rule) now files half in ``O``,
  matching row 21 of the DP DPH. A self-assessed tax with no right to deduct
  files 0.00. A § 50 koeficient set on the tax works the same way. The
  deductible *share* is applied to ``D``, so a fully deductible tax still
  files ``O`` equal to ``D`` to the cent, and ``O`` never exceeds ``D``. The
  year-end koeficient true-up remains a manual override on the row. Asked for
  by a customer's accountant, who wanted it read from the tax setting rather than
  hard-coded.

  ⚠️ **Recomputing a period that is already filed now gives a different ``O``**
  wherever a partially deductible tax was used, and a dodatočný výkaz built on
  it will report the difference.

Fixed
~~~~~

- **A credit note to a customer who is not a taxable person goes to D.2**, not
  C.1, and reduces the D.2 totals. C.1 corrects what A.1/A.2 reported, and such
  a supply was never there. It uses the same test as the supply itself.
  Confirmed by a customer's accountant.
- **A vendor credit note's Source Document is read as the original invoice
  number** (C.2 ``FO``) when the credit note is not linked to the invoice and
  the Original document number field is empty. Some agendas require that field
  before posting. A purchase order name there is skipped, so the export still
  asks for the real number. Sales credit notes still do not read it, because
  there it holds the sales order number.

[19.0.2.2.2] — 2026-10-04
-------------------------

Fixed
~~~~~

- **A bare country code is "no VAT number" in a row's identity.** The form
  leaves the counterparty's IČ DPH optional and free-format where there is
  none (a third-country supplier on B.1), so ``US`` and an empty attribute
  file the same thing; Odoo and migrated sources each write either, depending
  on the partner. Such rows no longer read as two one-sided differences, and
  a dodatočný baseline keyed either way still matches. On the i6 agenda,
  with the importer's aggregate folding and a filed-side-only normalisation
  as the baseline, agreeing rows went from 21 330 to 22 639.


[19.0.2.2.1] — 2026-10-04
-------------------------

Fixed
~~~~~

- **A KV DPH row is identified by the reference the form carries**, whitespace
  removed (``_kv_identity_ref``). A filed statement can only hold that form
  (``\S{1,32}``), so a comparison keyed on the stored spelling reported every
  spaced reference as two one-sided rows with the money agreeing — 3 694 on one
  migrated i6 agenda. A chained dodatočný baseline snapshotted before this
  still matches (``_kv_identity_key``).
- **B.3 of the vzor that ran to 31. 3. 2016 is exported.** The section was
  computed (it is listed on ``kvdph_version_2014``) but missing from
  ``_collect_sections_by_code``, which the XML template, the comparison and
  the materialising of a migrated statement all read — so every KV DPH for
  2014-01 … 2016-03 was exported without its simplified invoices, and a
  migrated i6 agenda could place none of its 2 047 filed B.3 rows. New
  ``sk_section_b3_ids`` and a B.3 tab, shown only when it has rows. The test
  that claimed to cover it created no receipt; it now does.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- B.3 in ``_collect_sections_by_code``; the whitespace-free row identity
  (19.0.2.2.1, 2026-10-04).

[19.0.2.2.0] — 2026-10-03
-------------------------

Added
~~~~~

- **The A.2 commodity code is checked against § 69 ods. 12.** Písm. f) takes
  chapters 10 and 12 of the Spoločný colný sadzobník, písm. g) chapter 72 and
  headings 7301, 7308 and 7314. A code typed on the product is refused outside
  them. A code reused from the product's HS / intrastat classification cannot
  be refused on the product, so the export names it instead: that is the
  realistic failure, a phone (8517) flagged písm. f) filed in a cereals row,
  and FS SR accepts any four digits. Checked at chapter level on purpose, not
  against a list of codes, which would refuse a heading the tariff adds.
  Raised from a customer's accountant review.

[19.0.2.1.1] — 2026-10-03
-------------------------

Fixed
~~~~~

- **The A.2 product fields had no label.** *Tovar podľa § 69 ods. 12 písm. f)/g)*
  and the CN code were put straight into the product form's ``accounting``
  group, which becomes an outer group once another module adds a sub-group
  there. An outer group renders a bare field as an unlabelled column slot, so
  on a real database they could not be found. They now sit in a group of their
  own, *Kontrolný výkaz DPH*. Reported from a customer's development database.

[19.0.2.1.0] — 2026-09-28
-------------------------

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **FO of an unlinked credit note (19.0.2.1.0, 2026-09-28).** 18.0's template
  still falls back to the credit note's own number. Port with
  ``l10n_cssk_kv_kh_base`` 19.0.2.2.0 (the field it reads).

Fixed
~~~~~

- **A credit note created by hand filed its own number as the corrected
  invoice.** C.1 / C.2 take FO from the linked original, and the template fell
  back to the credit note's own number when there was none — silently, since
  the attribute is required and was always filled. FO now comes from the link,
  else from the *Original document number* typed on the credit note, and the
  export refuses a C.1 / C.2 row with neither, naming the documents. A row
  with kód opravy 1 is exempt and keeps the old fallback: it re-files a row
  exactly as it was filed before, which may have been filed that way. A kód 2
  row is new data and needs the real original.
- Debit notes (``debit_origin_id``) now count as linked to their original.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **19.0.2.0.7 (2026-09-21), not yet on 18.0.** Five items from one
  accountant review, in commits 02eda35, d61f9f5, ca4de2c, 7c85090, d380b99:
  cash-basis taxes reported once and when paid (the one that changes filed
  figures: an unpaid "Based on Payment" document was reported, and its
  payment reported again in B.3.1); 0 % purchases kept out of B.2/B.3;
  drill-down on B.3.1/B.3.2/D.1/D.2; A.2 TK/TD/Mn/MJ with a product field;
  the ``vs_eu_s_*`` xmlids added to the reverse-charge flag list. Check on
  18.0 that ``tax_cash_basis_origin_move_id`` / ``always_tax_exigible`` exist
  as on 19.0 before porting the first, and that ``uom._has_common_reference``
  does (18.0 still has UoM categories) before porting A.2.
- **19.0.2.0.8 (2026-09-21), not yet on 18.0.** EU private customers go to
  D.2 (drop the ``not is_eu`` from the D.2 test), with its recompute
  migration.

[19.0.2.0.8] — 2026-09-21
-------------------------

Fixed
~~~~~

- **A private person from another EU state goes to D.2, not A.1.** A supply
  taxed at Slovak rates to a customer with neither an IČ DPH nor an IČO went
  to D.2 only when the customer was outside the EU. Confirmed by an
  accountant: "Fyzické osoby nepodnikatelia idú do D2", whatever the
  country — § 72 imposes no invoice obligation towards a private individual
  anywhere. An EU business recorded with its registry number stays in A.1.
  The upgrade recomputes the affected sales lines; recompute unfiled
  statements afterwards.

[19.0.2.0.7] — 2026-09-21
-------------------------

Fixed
~~~~~

- **A tax "Based on Payment" was reported twice.** With cash-basis taxes
  (customs VAT, issued advance invoices) the statement reported the document
  as soon as it was posted, unpaid, and after payment reported Odoo's
  cash-basis entry again — in **B.3.1**, because that entry carries no partner
  and a received document with no counterparty is treated as a simplified
  invoice. The document now stays out until it is paid; each payment is
  reported once, in the section of the document it settles (B.2, A.1, C.1 …),
  under that document's number and counterparty and dated by the payment. A
  payment that is un-reconciled within the period cancels out rather than
  filing +x and −x. The upgrade re-resolves the affected lines.
  Reported by an external accountant.
- **A 0 % purchase reached B.2.** B.2 and B.3 report the tax the recipient
  deducts, and a received supply bearing no tax (exempt supply, duty-only
  customs line, a 0 % purchase tax) deducts none — its B.2 row filed
  ``D="0.00"``, which FS SR rejects. It now stays out, as a 0 % supply already
  did on the A.1 side. C.2 is unchanged.

Added
~~~~~

- **Drill-down on the aggregate sections.** B.3.1, B.3.2, D.1 and D.2 name no
  document in the form, so there was no way to see which receipts or sales a
  total was made of. Their rows now keep the source lines, and the tabs show
  a list with the same *Documents* button as the detail sections. D.2 also
  counts its documents (``row_count``) and no longer claims in its docstring
  that the resolver never assigns it.
- **A.2 reports what was supplied.** For goods under § 69 ods. 12 písm. f)
  to i) the A.2 row now carries the commodity code (TK, písm. f, g), the kind
  of goods (TD = MT / IO, písm. h, i), the quantity (Mn) and its unit (MJ).
  The schema has had these attributes in every vzor since 2014; the template
  never wrote them. The category is set on the product (*Tovar podľa § 69
  ods. 12*); the code comes from the product's own field or, failing that,
  from its OCA / Enterprise / CE customs code. Quantities are converted into
  kg, t, m or ks, a document mixing commodities files one row per commodity,
  and the export names any row missing its code or a convertible unit.

[19.0.2.0.6] — 2026-09-17
-------------------------

Fixed
~~~~~

- **An Administrator could not open it.** An accounting **Administrator**
  could reach a control statement (KV DPH) but not its sections and hit *not
  allowed to access*. On Community, ``account.group_account_manager`` does not
  imply ``account.group_account_user`` (and on Enterprise
  ``account_accountant`` only adds ``group_account_basic``), so a model
  granted to ``group_account_user`` alone is closed to an Administrator who
  lacks "Show Full Accounting Features". The control statement already granted
  it; the section models did not. ``group_account_manager`` now has the same
  access as ``group_account_user`` on the sections A.1–D.2. Takes effect on
  module update.

[19.0.2.0.5] — 2026-09-17
-------------------------

Fixed
~~~~~

- **A statement computed on existing accounting came out empty.** Every line's
  control section was computed when ``l10n_cssk_kv_kh_base`` installed, before
  this module's resolver was loaded, and nothing recomputed it afterwards — so
  on a database with history every line kept no section and the statement
  had nothing to populate, with no error. The install hook now recomputes the
  section on all posted lines of the SK companies, and the upgrade to
  19.0.2.0.5 repairs databases that were already installed.

[19.0.2.0.4] — 2026-09-13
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

[19.0.2.0.3] — 2026-09-13
-------------------------

Fixed
~~~~~

- **Terms the translation catalogue never carried.** Strings that reach the
  user were absent from the template — a field with no ``string=``, a mixin
  field addressed to the abstract model's ``ir.model.fields`` row rather
  than each concrete one, or a whole category the offline exporter never
  emitted. An absent term cannot be translated and shows English in an
  otherwise Slovak screen. The template and the catalogues now carry them,
  and the Slovak is written.

[19.0.2.0.2] — 2026-09-13
-------------------------

Fixed
~~~~~

- Slovak catalogue completed. Terms already stated in Slovak in the source are
  deliberately left untranslated — the source IS the translation, per the
  hybrid convention for these modules — so an empty ``msgstr`` there is correct
  rather than missing.

[19.0.2.0.1] — 2026-09-13
-------------------------

Fixed
~~~~~

- The collapse of the twelve per-version types moved here, into a
  pre-migration, because it could not work from the base module — see
  ``l10n_cssk_kv_kh_base`` 19.0.2.0.1. A post-migration asserts the result.

[19.0.2.0.0] — 2026-09-12
-------------------------

Changed
~~~~~~~

- The three submission types are declared **once**, against Slovakia, with
  xmlids (``kv_dph_type_rdp`` / ``_odp`` / ``_ddp``) — replacing the inline
  ``statement_type_ids`` payload that was repeated on all four version records.
  See ``l10n_cssk_kv_kh_base`` 19.0.2.0.0 for the reasoning and the migration.

[19.0.1.11.0] — 2026-09-10
--------------------------

Fixed
~~~~~

- **Odpočítaná daň was a dead field: the row said 0.00 while the XML filed the
  full tax.** ``deducted_amount`` has been declared on the detail rows since
  the module was written and was never populated; the QWeb template rendered
  attribute ``O`` (``OR`` on C.2) straight from ``tax_amount`` instead. The
  filed figure was therefore right and the record disagreed with it — which
  surfaced when a filed statement was compared against a computed one and
  every B.1/B.2 row was reported as a difference in that position with nothing
  wrong in the XML at all (146 rows, 5 037.77, on one real agenda).

  The received sections (B.1, B.2, C.2 — including the § 53b bad-debt
  corrections) now write the deduction, and every vzor's template renders
  ``O``/``OR`` from it. **No filed figure moves** for a company deducting in
  full, which is what the template already asserted. The issued sections
  (A.1, A.2, C.1) have no such attribute and keep 0.00.

  A ``post-migration`` carries the old rendering into the data, so a statement
  computed before this version does not start exporting zeros. It matches only
  rows whose deduction is zero while tax was charged, so a hand-set § 50
  figure is never overwritten.

  Making the field honest is what makes the **§ 50 koeficient** case visible:
  a company that deducts only a fraction of its input VAT can now override
  ``deducted_amount`` on the row (it is in ``_KV_OVERRIDE_FIELDS``, so the
  override survives a recompute) and the override reaches the XML. Deriving
  the coefficient itself is still not modelled — it is a fact about the
  company and its year, not about the document.

[19.0.1.10.0] — 2026-09-08
--------------------------

Fixed
~~~~~

- **Supplies to private individuals were reported in A.1 instead of D.2.**
  A.1 carries "údaje z vyhotovenej faktúry"; D.2 (§ 78a ods. 2 písm. d) is the
  aggregate for domestic taxable supplies the platiteľ was not obliged to
  invoice, and § 72 obliges an invoice only towards a zdaniteľná osoba or a
  právnická osoba. The resolver now sends a domestic supply to a customer with
  neither IČ DPH nor IČO to D.2.

  **The test is the IČO, not the IČ DPH.** A Slovak neplatiteľ business — a
  živnostník or an s.r.o. under the registration threshold — holds no IČ DPH
  and *is* a taxable person, so it stays in A.1 with ``Odb`` omitted, which
  ``A1/@Odb use="optional"`` permits in every vzor we ship (2014/2016/2023/
  2025); only ``A2/@Odb`` is required. Keying the rule on the IČ DPH instead
  would misfile that population, which is larger than the one being fixed.

  Measured on a Slovak s.r.o.'s 2016–2019 agenda against the 32 control
  statements it actually filed (PREMIER import, cross-session report):
  86 moves with IČ DPH (18 835.98) and 3 with an IČO but no IČ DPH (148.62)
  were filed in A.1 — together the filed A.1 total to the cent — while 5 to
  private individuals (731.48) were filed in D.2. After the change A.1,
  B.3.1 and D.2 all reproduce the filed figures exactly and 92 of 95
  section-periods agree; the residual is two documents where the source's own
  ledger and filing disagree.

  ⚠️ **Depends on the IČO being recorded.** Until ``l10n_cssk_core`` 7babaf6
  (2026-09-08) core hid ``company_registry`` behind
  ``invisible="parent_id or not is_company"``, so on a CZ/SK partner stored as
  a natural person — what ``website_sale`` creates, and what a živnostník is —
  the field could not be entered. On a database predating that fix an
  unregistered business can carry an empty IČO and will be read as a private
  individual. Check domestic customers with sales history and no IČO before
  trusting the split; ``l10n_sk_trade_registry`` can fill it from the name.

  Still open with the accountant: whether a *voluntarily* issued faktúra to a
  private individual changes the answer. On the measured agenda it did not —
  all five were ordinary invoices and still went to D.2 — but that is one
  agenda.

Documented
~~~~~~~~~~

- C.2: recorded, from 134 filed statements of the same agenda, that **a filed
  C.2 correction can name an original that appears in no B.2 at all** — 4 of
  11, two suppliers with no B.2 row in any statement, the originals most
  likely inside the B.3.1 aggregate which carries no document numbers. The
  module's long-standing open question about C.2 over-production is unchanged,
  but the obvious-looking way to close it — only emit C.2 where the corrected
  invoice was itself reported — is now known to be wrong, and would have
  dropped 4 of those 11. No code change; a fence around a wrong fix.

Added
~~~~~

- ``KV_D2_BUSINESS`` — a **warning** where a D.2 supply's customer looks like a
  taxable person: flagged as a company, or previously reported in A.1, which a
  private individual never is. The IČO proxy fails in one direction that
  nobody can see from the statement, because D.2 is a total and the customer
  never appears in it — so a business whose IČO was simply never recorded is
  aggregated away silently. A warning and not an error on purpose: a genuine
  retail D.2 is ordinary and must still export.
- Test that ``KV_NO_TAX`` catches an aggregated B.3.1 base filed with no daň,
  covering the ``l10n_cssk_kv_kh_base`` 19.0.1.7.1 fix from the concrete
  Slovak section it was blind to.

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

- Section C.2 and B.3 selected by a raw accounting-date range instead of the
  shared period helper, so KV DPH could disagree with the VAT return it
  reconciles against.

[19.0.1.0.3] — 2026-07-14
-------------------------

Fixed
~~~~~

- Received-document sections **B.1, B.2, C.2** now export the supplier's poradové
  číslo faktúry (``move.ref``) instead of our internal move name; in C.2 the
  original-document column likewise uses the supplier's number of the reversed
  entry. Issued sections (A.1, A.2, C.1) keep our own number.
- Detail rows now report dátum dodania from ``taxable_supply_date`` when set
  (e.g. advance tax documents: the payment date), falling back to the invoice date.

[19.0.1.0.2] — 2026-07-04
-------------------------

Fixed
~~~~~

- Foreign-service §69/2 reverse charge and intra-EU §11 acquisitions now correctly land in section **B.1** — the section board reconciles **24/24** against the filed MRP reference.

Changed
~~~~~~~

- Manual section overrides now survive recompute (snapshot/re-apply) on KV sections (Wave 3).
- Export pipeline consolidated into the shared ``cssk.statutory.submission.mixin``; kontroly now run before render.
- ``normalize_vat()`` helper adopted for IČ DPH handling.

[2026-07-01] — Wave 1 (P0 correctness)
--------------------------------------

Fixed
~~~~~

- Reverse-charge routing: intra-EU acquisitions (§11, ``vs_nad_eu_*``) routed to KV section **B.1**.
- Multi-company leak closed with an ``ir.rule [('company_id','in',company_ids)]``.

Changed
~~~~~~~

- Statutory rounding unified on ``statutory_round()`` (HALF-UP).

[2026-06-30] — Initial baseline
-------------------------------

Added
~~~~~

- Slovak Kontrolný výkaz DPH (**KVDPHv17**) on ``l10n_cssk_kv_kh_base``: sections A.1, A.2, B.1, B.2, B.3.1, B.3.2, C.1, C.2, **D.1**, D.2 — D.1 is implemented (most vendors skip it).
- SK move-line section resolver (reverse-charge first).
- FS SR ``KVDPH`` XML export (QWeb template + XSD slot on the version record). CE-clean (no ``account_reports``).
- sk_SK translations (Odoo 19 jsonb) as part of the localization i18n sweep.
