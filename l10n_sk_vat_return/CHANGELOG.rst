=========
Changelog
=========

All notable changes to **l10n_sk_vat_return** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.23.1] — 2026-12-29
--------------------------

Fixed
~~~~~

- **An upgrade no longer logs a traceback for a company whose chart lacks a
  current rate.** A Slovak company whose chart was loaded before the 23 % rate
  has no ``23%`` purchase tax, and ``0% NP`` (the purchase from a supplier who
  is not a VAT payer) could not be created for it, because the tax is mapped
  from that one. Each upgrade logged the refusal with a traceback, which a
  hosting platform that reads the log reports as a failed upgrade and rolls
  back. The tax is now created and mapped from the domestic taxes the company
  does have; a missing tax group falls back to the default one. Both are
  noted in the log as information.
- Creating a Slovak company as an ordinary administrator no longer fails with an
  access error on its taxes, and its § 25a bad-debt taxes get r26/r27 on the
  refund legs: the steps after the chart load run as superuser, as the load does.

[19.0.1.23.0] — 2026-12-05
--------------------------

Added
~~~~~

- **Fiscal position "Domestic, not a VAT payer"** (``fp_sk_non_payer``,
  sk "Tuzemsko – neplatiteľ DPH") and tax **0% NP** (``vs_neplatitel_0``, sk
  "0 % NEPL", "Nákup od neplatiteľa DPH"). The position is marked **Partner
  not a VAT payer** (``l10n_cssk_core``), so it applies on its own to a
  Slovak contact without a VAT number, and maps every domestic purchase tax
  (``23%``/``19%``/``5%``, their ``S`` and ``K`` variants) to 0% NP, which
  carries no tag and no account: a bill from a živnostník who is not a VAT
  payer comes out with no VAT, on no row of the return and in no section of
  KV DPH, from the product's ordinary purchase tax. Sales are not mapped, so
  a Slovak customer without a VAT number is still charged VAT. Placed just
  before the stock "Domestic", which ships without ``vat_required`` and would
  otherwise take every Slovak contact; in an existing company, one below its
  own domestic position, since companies renumber their positions.
  Existing companies get both through the same per-xmlid loader as ``0% OUT``
  (install hook and the 19.0.1.23.0 migration); documents already booked
  keep their fiscal position.

[19.0.1.22.0] — 2026-12-03
--------------------------

Fixed
~~~~~

- **A § 25a bad-debt relief reaches the DP DPH.** Stock ``l10n_sk`` tags the
  ``vy_bad_debt_*`` taxes (oprava základu dane pri nevymožiteľnej pohľadávke)
  r26/r27 on the invoice legs only, which is the ods. 8 re-increase. The relief
  itself is an opravný doklad booked as a dobropis (``out_refund``), and its
  refund legs were untagged, so it reached no row of the return while the
  kontrolný výkaz already put it in C.1 or D.2. The refund legs now carry
  r26/r27 too, found by shape (base leg r26 and tax leg r27 on the invoice
  side), archived historical-rate clones included, at chart load and in a
  migration for existing companies. Lines already booked are backfilled in
  SQL, so a tax lock date does not abort the upgrade: tax lines from their
  repartition line, base lines through their taxes on the refund side (core's
  ``is_refund`` rule). A first version reached the tax lines only and would
  have left r26 empty for every relief booked before the upgrade.
- **The phone numbers of the return are written without spaces**
  (19.0.1.16.3). A return was loaded into Finančná správa's own form
  (DPHv25, the public catalogue of forms) and checked there: "+421 2 1234
  5678" was refused, "Maximálna dĺžka položky 'Telefónne číslo' musí byť:
  13". The schema says only ``xsd:string``. Nothing else was reported.

[19.0.1.21.0] — 2026-12-03
--------------------------

Added
~~~~~

- **§ 50 pomerné odpočítanie dane (proportional deduction).** New purchase
  taxes ``23% K`` / ``19% K`` / ``5% K``, each with a deductible tax line
  (input-VAT account, tag 21 / 20 / 20a, tag 28 on refunds) and an
  account-less one, which Odoo costs on the purchase. A coefficient record
  per company and year (*Accounting → Koeficient pomerného odpočtu*) writes
  the coefficient onto both lines, computes the year's final coefficient from
  the return rows (r01, r01a, r03, r14, r15, r24 against tag-13 exempt
  supplies, rounded up to a whole percent; § 50 ods. 4 exclusions entered by
  hand), posts the § 50 ods. 3 settlement on 31 December onto r19 / r18 /
  r18a, and carries the final coefficient forward as next year's. Existing
  Slovak companies get the taxes from the migration. Before this, a payer
  with exempt supplies deducted all input VAT. Found by comparing with KROS
  Omega, which keeps coefficient variants of its VAT types and settles the
  year on the same rows.

  ⚠️ Numbering: 19.0.1.20.0 is left to the § 25a branch.

[19.0.1.19.0] — 2026-12-01
--------------------------

Added
~~~~~

- **0 % MIMO** (*0% OUT*, ``vs_mimo_0``), a purchase tax for purchases
  outside the scope of Slovak VAT: a flight (place of supply where the
  transport takes place, § 16 ods. 4), a foreign toll or vignette carrying
  the foreign state's VAT (§ 16 ods. 1). 0 %, services and goods, mapped by
  no fiscal position, and **no tax grid**: it is on no row of the return, in
  no section of KV DPH and not on the súhrnný výkaz. Until now such lines
  carried no tax at all, which reads the same as a forgotten EU
  self-assessment (3 of 7 guardrail findings on one database); the
  guardrails leave a 0 % purchase tax alone. New companies get it with the
  chart, existing ones on upgrade, only where missing.

Changed
~~~~~~~

- The loader that brings this module's taxes to existing companies loads
  them one at a time, so a company without the *Eu intra* fiscal position
  loses the EU-service taxes and still gets 0 % MIMO.

[19.0.1.18.0] — 2026-11-30
--------------------------

Changed
~~~~~~~

- The IČ DPH / DIČ format and tax office checks are blocking readiness items
  (shown on the form, raised by the export with the same words).

[19.0.1.17.0] — 2026-11-29
--------------------------

Changed
~~~~~~~

- **The kinds of return agree with *priznanie***: *Riadne* / *Opravné* /
  *Dodatočné*, as tlačivo DPHv25 prints them (*Druh priznania*), not
  *Riadny* / *Opravný* / *Dodatočný*, the gender of a výkaz. The types are
  inline rows of each version, so a post-migration renames them in place by
  code within the Slovak versions — a re-load would append duplicates — and
  only where the name is still the one this module wrote. Codes and XML
  values are unchanged.
- The kind of return shows as *Druh priznania* instead of the shared *Filing
  Type*.

[19.0.1.16.2] — 2026-11-24
--------------------------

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

[19.0.1.16.1] — 2026-11-18
--------------------------

Fixed
~~~~~

- A person with no IČ DPH can export again. The check of 19.0.1.16.0 demanded
  a Slovak IČ DPH from every filer, but the form's instructions (poučenie
  DPHv25, bod 10 with body 4 to 6, 54 and 55) have a person who is not
  registered for the tax leave that box empty and fill in the DIČ, or the
  rodné číslo for a citizen. With *Postavenie osoby* set to *Iná osoba povinná
  podať priznanie* or *Zdaniteľná osoba podľa § 3 ods. 5* and the company's
  Tax ID empty, the return now files an empty IČ DPH and the company's DIČ,
  which must be nine or ten digits; a rodné číslo typed with its slash is
  filed without it. The other four statuses keep the strict check, and a Tax
  ID that is filled in must be a Slovak IČ DPH for every filer.
  Reported as cssk-public #53.
- A DIČ on the company that is not nine or ten digits is refused at export
  also when the IČ DPH is right: it is filed in its own box next to it.
- Both checks count ASCII digits only.

[19.0.1.16.0] — 2026-11-17
--------------------------

Fixed
~~~~~

- A return is refused at export when the company's Tax ID is not a Slovak
  IČ DPH (``SK`` and ten digits). The XSD types the number as a plain string,
  so a registry number (IČO) typed there exported, and only the tax office's
  form rejected it.
- ``<dic>`` files the company's own DIČ field where it is filled in, and the
  digits of the IČ DPH otherwise. Both numbers are filed without whitespace.

[19.0.1.15.2] — 2026-11-10
--------------------------

Fixed
~~~~~

- Restore the module comment on the two tax-office/authorised-person messages
  in the POT and Slovak/Czech catalogs. Missing metadata made Odoo 19 language
  installation fail in PoFileReader before the VAT translations could load.
  Contributed by votrelec (cssk-public#33).

[19.0.1.15.1] — 2026-11-09
--------------------------

Fixed
~~~~~

- A return no longer exports with an empty ``danovyUrad``: a company without a
  tax office (or one with no submission code) is refused at export, naming the
  field. The XSD types the element as a plain string, so it validated before.
- An export with no *Oprávnená osoba* warns, since the XML then carries that
  block empty. Correct for a filer filing for itself, so it does not block.

[19.0.1.15.0] — 2026-11-05
--------------------------

Changed
~~~~~~~

- **Row names lead with what tells rows apart.** 1.14.2 named a row "code —
  section, rate — column", and the Lines list cuts a long name at its end:
  r01, r02, r01a, r02a, r03 and r04 all read "Dodanie tovaru a služby podľa
  § 8 a 9 zákona a daň…", base and tax, every rate. The names are now column —
  rate — section, verbatim from the Financial Administration's eForm of each
  vzor (DPHv12, v18, v20, v21, v25), and the row number is left to the Code
  column: "Základ dane — základná sadzba dane — Dodanie tovaru a služby podľa
  § 8 a 9 zákona a daň podľa § 81 zákona".
- The upgrade renames definitions and return lines that still hold a name this
  module shipped (1.14.2's, frozen next to the migration, or an older one);
  a name someone typed stays. ``row_names.py`` reads the captions from the
  data files for the migration and the tests.

[19.0.1.14.2] — 2026-11-05
--------------------------

Fixed
~~~~~

- **Every row of the return says what it is.** The rows of all five vzory were
  named by their number alone (``r01``, ``r02``, …), so nobody could tell them
  apart without the paper form. Each row now carries the text of its tlačivo,
  with the rate and whether it is the základ dane or the daň:
  "r09b — Tovar a služba, pri ktorých príjemca platí daň podľa § 69 ods. 2, 3
  a 9 až 12 zákona, základná sadzba dane — základ dane". Sources: the vzory
  MF/007833/2025-731, MF/017342/2020-731, MF/014640/2019-731,
  MF/016923/2017-731 and the one in 439/2011 Z. z. Existing returns are
  renamed by the upgrade too; a row someone renamed by hand keeps its name.

[19.0.1.14.1] — 2026-11-05
--------------------------

Fixed
~~~~~

- Czech catalogue: translated the strings that were still English.

[19.0.1.14.0] — 2026-11-04
--------------------------

Fixed
~~~~~

- **r14 is § 43 goods only.** Stock ``l10n_sk`` tags row 14 on *0% EÚ S*
  (a § 15 service, which is on no row of the return) and *0% EÚ TRI* (the
  first buyer of a trojstranný obchod, whom the poučenie excludes from r13
  and r14). The tag comes off both taxes, after every load of the Slovak
  chart, and off the lines already booked with them — in SQL, since
  ``tax_tag_ids`` is lock-date protected. Measured on a POHODA SK agenda:
  23–57 k€ a month on r14 against 0.00 in all nine filed returns. **Periods
  with EU services recompute lower on r14**; a return filed from Odoo for one
  of them overstated r14.
- **r13 totals every exempt supply** (§ 28 – § 43, § 46, § 47, § 48 ods. 8),
  tags 13, 14 and 15, as stock Odoo's own report does. It read tag 13 alone,
  so goods to the EU and exports never reached it. The same on r15 of the
  vzory to 2020.
- **A received debit note (ťarchopis) corrects the deduction on r28**, with a
  minus (§ 53, poučenie bod 43), and a self-assessed one also r24 / r25 — the
  rows its tax's refund legs name. It was filed on r20 / r21 (r09 / r10 /
  r19 when self-assessed) as a new deduction; r33 was right either way. A
  bill is a debit note when it has ``debit_origin_id`` or *VAT correction* =
  *Yes* (``l10n_cssk_kv_kh_base``), the rule KV DPH uses for oddiel C.2. Only
  the return reads it so: the lines, the VAT closing and other reports keep
  the debit note's own tags.

[19.0.1.13.1] — 2026-10-27
--------------------------

Fixed
~~~~~

- The seat's *ulica* / *číslo* are read by the shared helper of
  ``l10n_cssk_core``, the same as on every other Finančná správa form. A
  *Street 2* that holds nothing but a house number (``Hlavná`` / ``12``) is
  now filed as the *číslo* (it was left empty); a building, a floor or a c/o
  line there is still never filed. A street that is only a number
  (``č. p. 123``) files an empty *ulica*.

[19.0.1.13.0] — 2026-10-27
--------------------------

Added
~~~~~

- **The first page of the DPH is filled from the return**: a new *Hlavička*
  tab sets who files (platiteľ § 4, osoba registrovaná § 7 / § 7a, iná
  povinná osoba, zdaniteľná osoba § 3 ods. 5, daňový zástupca § 69a /
  § 69aa), the § 79 ods. 3 box for a refund within 30 days, the oprávnená
  osoba and the dátum vyhlásenia (the export date when left empty). The XML
  used to hardcode a VAT payer, never tick the § 79 ods. 3 box and leave the
  oprávnená osoba and the date empty.
- The § 69 paragraph of a reverse-charge tax (pre-2021 vzory) is on the tax
  form, and a § 53b-corrected bill has a button to re-claim the deduction
  once paid, with its § 53b state shown. Both existed with no way to reach
  them.

Fixed
~~~~~

- **The seat's house number is no longer Street 2.** ``cislo`` is the
  number split off the street ("Mlynská 1234/5" → "Mlynská", "1234/5"), or
  the street-number fields where the address is kept split; Street 2 (a
  building, a c/o line) is never filed as the súpisné / orientačné číslo.

[19.0.1.12.1] — 2026-10-27
--------------------------

Fixed
~~~~~

- The § 53b re-claim message cited § 53b ods. 6, which is the adjustment of
  deducted tax under § 54. The re-claim after payment is § 53b ods. 4 (in
  force in that form since 1. 1. 2023).

[19.0.1.12.0] — 2026-09-21
--------------------------

Added
~~~~~

- **Services received from the EU (§ 69 ods. 3).** Stock ``l10n_sk`` maps
  every purchase tax under the *Eu intra* fiscal position to the acquisition
  of **goods** (row 07/08), so a service from an EU supplier was filed in the
  wrong row, and there was no tax for it at all. New domestic purchase taxes
  ``23% S`` / ``19% S`` / ``5% S`` (scope *Services*) map under *Eu intra* to
  ``23% EÚ S`` / ``19% EÚ S`` / ``5% EÚ S``, which self-assess in rows
  09b/10b, 09/10 and 09a/10a — the repartition of the chart's own
  ``vs_rc_*`` — and reach KV DPH B.1. Set the ``S`` tax as the vendor tax of
  service products; goods keep theirs and still map to row 07. The same split
  the chart already makes on the sale side. Loaded on install and upgrade into
  existing SK companies, only where missing. Reported by an external
  accountant.

[19.0.1.11.3] — 2026-09-13
--------------------------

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

[19.0.1.11.2] — 2026-09-13
--------------------------

Fixed
~~~~~

- **Terms the translation catalogue never carried.** Strings that reach the
  user were absent from the template — a field with no ``string=``, a mixin
  field addressed to the abstract model's ``ir.model.fields`` row rather
  than each concrete one, or a whole category the offline exporter never
  emitted. An absent term cannot be translated and shows English in an
  otherwise Slovak screen. The template and the catalogues now carry them,
  and the Slovak is written.

[19.0.1.11.1] — 2026-09-13
--------------------------

Fixed
~~~~~

- Slovak catalogue completed. Terms already stated in Slovak in the source are
  deliberately left untranslated — the source IS the translation, per the
  hybrid convention for these modules — so an empty ``msgstr`` there is correct
  rather than missing.

[19.0.1.11.0] — 2026-09-10
--------------------------

Added
~~~~~

- **``r_deduction_total`` — a rate-agnostic deduction total on every SK vzor.**
  The tlačivo has no such row: the form carries six disjoint deduction rows
  (three kinds × two rates) and r01–r38 hold nothing that sums them, which is
  why the per-rate halves are internal too. The new line is internal for the
  same reason.

  It exists because legacy systems file "odpočítaná daň celkom" as **one**
  number. Mapped onto a single per-rate half — which is what a comparison
  against an imported filing will reach for — such a figure agrees on an
  agenda whose purchases are all standard-rated and **silently drops every
  reduced-rate deduction**. Found while ruling on exactly that mapping against
  a real imported agenda.

  Excludes r29/r30, which ``r_net`` subtracts separately. Purely additive:
  ``r_net`` still reads the two halves, no computed figure moves and no filing
  changes.

  The test is the invariant rather than a direction — the total must name
  **every** half its version defines. A vintage that adds a rate, as 2025 did
  with ``r18a_total``, fails there instead of quietly under-reporting for
  years.

  A ``post-migration`` adds the line to existing databases. Measured on a
  1.10.0 copy: all five version records still lacked it after the upgrade, so
  the data-file edit alone would have reached fresh installs only. The
  migration **derives** the formula from each version's own halves rather than
  carrying a table of them — an earlier draft did carry one, which was the
  same defect the line exists to repair.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **The three pre-2021 DPH vzory (19.0.1.9.0) and the § 69 ods. 3 split
  (19.0.1.10.0) are owed to 18.0.** Both are statutory, not version-specific.
  The row RENUMBERING is the part that matters: the 2021 vzor merged
  § 69 ods. 3 into r09/r10 and shifted every row from r11 down by two, so a
  2019 period filed on the 2021 grid puts daň celkom on an odpočet row and
  validates perfectly while doing it. The split needs ``line_filter`` on the
  shared line definition (l10n_cssk_vat_return_base) and the
  ``l10n_sk_dph_69_par`` marker with it.

[19.0.1.9.0] — 2026-09-09
-------------------------

Added
~~~~~

- **The three DPH vzory that precede 2021**, so a period before 2021 resolves
  to a version at all. It previously resolved to none — not a wrong figure but
  NO figure, the return refusing to compute.

  ::

      dph2012.xsd   1. 1. 2012 – 31. 12. 2017   (DPHv12)
      dph2018.xsd   1. 1. 2018 – 31. 12. 2019   (DPHv18)
      dph2020.xsd   1. 1. 2020 – 31. 12. 2020   (DPHv20)

  Probed across ``dph2009``..``dph2026``: those three plus 2021 and 2025 are
  ALL that Finančná správa publishes; every other year is a 404. The five
  vintages now tile every period from 1. 1. 2012 with no gap and no overlap.

- Two templates for them. The 2018 and 2020 vzory share one document shape —
  their schemas are byte-identical apart from a documentation string — while
  DPHv12 has a structured ``tel``/``fax`` where the later vzory have a plain
  ``telefon``/``email``, and no ``zastupca69aa``.

- ``data/SCHEMA_VERSION`` extended to pin all five, each verified
  byte-identical against the published copy.

Fixed
~~~~~

- **The row numbering.** These vzory are NOT the 2021 grid with an earlier
  date. The 2021 vzor merged § 69 ods. 3 into r09/r10 and so shifted every row
  from r11 down by two, then added the § 25a and § 53b rows and dropped the
  trojstranný obchod pair. Filing a 2019 period on the 2021 grid would put daň
  celkom on an odpočet row and the vlastná daňová povinnosť two rows off —
  while validating perfectly, because an XSD counts elements and does not read
  them. Verified row by row against the official tlačivá DPHv12, DPHv18,
  DPHv20 and DPHv21.

- **The § 69 ods. 3 split.** These vzory give § 69 ods. 3 — služba dodaná
  zahraničnou osobou — its own row pair r11/r12, apart from § 69 ods. 2 a 9 až
  12 on r09/r10. The ``l10n_sk`` chart has ONE reverse-charge purchase family
  (tags 09/10), because the current form merges the paragraphs, so no TAG can
  separate them. The rows share the tags and split on the new
  ``line_filter``, resolved per line from what the paragraph actually says:
  a § 69 ods. 3 service comes from a supplier not established in Slovakia.

  ``account.tax.l10n_sk_dph_69_par`` overrides that where a company uses a tax
  for one paragraph only — a dedicated domestic-construction prenos
  (§ 69 ods. 12) whoever the supplier is, or a § 69 ods. 2
  goods-with-installation tax whose supplier IS foreign but whose row is
  r09/r10. Nothing is preset: the shared ``vs_rc_*`` taxes carry both
  paragraphs, and marking them § 69 ods. 3 would move every domestic
  construction reverse charge onto r11/r12.

Known limitation
~~~~~~~~~~~~~~~~

- **r18 is manual in all three**, because it means different things in them
  (§ 81 deregistration in 2012/2018, § 48ca/§ 48d/§ 48e in 2020) and no
  ``l10n_sk`` tag routes to either.
- § 25a and § 53b have no row in these vzory at all — neither existed in law
  before 2021 — so a line carrying those tags in an old period reaches no row.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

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
