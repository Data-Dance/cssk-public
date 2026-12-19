---
title: SK VAT Return (Daňové priznanie k DPH)
summary: The Slovak VAT return computed from the tax tags of Odoo's Slovak chart, in the form vintage of each period, exported as the Finančná správa XML and validated against its XSD.
verified: 19.0.1.23.0
---

## What it is for {#purpose}

The Slovak layer of the [shared VAT-return engine](module:l10n_cssk_vat_return_base).
It supplies:

- every **vzor** (form vintage) of the *daňové priznanie k dani z pridanej
  hodnoty* published as an XSD since 2012, each with its rows, XML template and
  the official schema;
- the row definitions, wired to the tax tags of Odoo's Slovak chart
  (`l10n_sk`), and the Slovak content checks; every row carries its vzor's
  caption verbatim, in Slovak (column — rate — section, most specific first),
  so the same row code reads as what it means in that vintage;
- the difference row of a *dodatočné daňové priznanie* filled from the
  original return;
- purchase taxes for **services received from the EU**, which the stock chart
  lacks, and a 0 % purchase tax for [purchases outside the scope of Slovak
  VAT](#out-of-scope) (a flight, a foreign toll);
- a wizard for the **§ 53b correction** of deducted tax on unpaid bills;
- the **§ 50 proportional deduction**: purchase taxes that deduct by a
  coefficient, and a yearly coefficient record with its year-end settlement
  ([below](#par50));
- rows 26 and 27 on the credit-note side of the **§ 25a bad-debt** taxes
  ([below](#par25a));
- the archived pre-2025 rates (20 % and 10 %) for importing older documents.

How to create, compute, review, export and file a return is described on the
[engine's page](module:l10n_cssk_vat_return_base#usage); this page covers what
is Slovak.

## Legal background {#legal}

References are to the [VAT Act](law:sk/2004/222) unless stated otherwise.

- **Tax period.** The calendar month
  ([§ 77 ods. 1](law:sk/2004/222#paragraf-77.odsek-1)). A payer may choose the
  calendar quarter once more than 12 months have passed since it became a
  payer and its turnover for the preceding 12 consecutive months was below
  EUR 100 000 ([§ 77 ods. 2](law:sk/2004/222#paragraf-77.odsek-2)).
- **Deadline.** A payer established in Slovakia files the return within
  **25 days after the end of each tax period** and pays its *vlastná daňová
  povinnosť* in the same time
  ([§ 78 ods. 2 písm. a)](law:sk/2004/222#paragraf-78.odsek-2.pismeno-a));
  the *vlastná daňová povinnosť* is the positive difference between the tax
  due and the deductible tax
  ([§ 78 ods. 1](law:sk/2004/222#paragraf-78.odsek-1)).
- **Electronic filing.** A VAT payer must deliver its filings to the
  Financial Administration electronically —
  [§ 14 ods. 1 písm. a) of the Tax Procedure Act](law:sk/2009/563#paragraf-14.odsek-1.pismeno-a).
- **Excess deduction.** A *nadmerný odpočet* is offset against the next
  period's own tax liability and refunded if it cannot be
  ([§ 79 ods. 1](law:sk/2004/222#paragraf-79.odsek-1)); a monthly payer that
  meets the conditions of
  [§ 79 ods. 2](law:sk/2004/222#paragraf-79.odsek-2) has it refunded at once
  and marks this in the return
  ([§ 79 ods. 3](law:sk/2004/222#paragraf-79.odsek-3)).
- **Corrective and supplementary returns.** Before the filing deadline a
  payer may replace its return with an *opravné daňové priznanie*
  ([§ 16 ods. 1](law:sk/2009/563#paragraf-16.odsek-1)); after it, a payer that
  finds the tax should be higher or the excess deduction lower must file a
  *dodatočné daňové priznanie* by the end of the month following the discovery
  ([§ 16 ods. 2](law:sk/2009/563#paragraf-16.odsek-2) of the Tax Procedure Act).
- **§ 53b.** A payer must correct deducted tax to the extent it has not paid
  for a domestic supply, in the period in which the 101st day from the due
  date falls ([§ 53b ods. 1 písm. a)](law:sk/2004/222#paragraf-53b.odsek-1.pismeno-a)),
  and may correct the correction in the period it pays
  ([§ 53b ods. 4](law:sk/2004/222#paragraf-53b.odsek-4)).

## Form vintages {#versions}

Finančná správa publishes one XSD per vzor and keeps the old ones, and a
period is filed on the vzor that was in force for it. The module ships one
version per vzor:

| Version (as listed) | Periods | Schema |
|---|---|---|
| DPH (vzor 1. 1. 2012 – 31. 12. 2017) | 2012 – 2017 | `dph2012.xsd` |
| DPH (vzor 1. 1. 2018 – 31. 12. 2019) | 2018 – 2019 | `dph2018.xsd` |
| DPH (vzor 1. 1. 2020 – 31. 12. 2020) | 2020 | `dph2020.xsd` |
| DPH (vzor do 30. 6. 2025) | 1. 1. 2021 – 30. 6. 2025 | `dph2021.xsd` |
| DPH 2025 | from 1. 7. 2025 | `dph2025.xsd` |

All five are the official files, kept byte for byte with their checksums
recorded in the module. On a return, the *Version* list offers the one valid
for the period.

Three things about the vintages are worth knowing:

- **January to June 2025 is filed on the 2021 vzor**, although the rates
  changed on 1 January 2025. The 2021 form has a single reverse-charge row pair
  `r09`/`r10` and two domestic rate bands; the 2025 vzor split them by rate
  (`r01a`, `r09a`, `r09b`, `r11a`–`r11e`, `r18a`, `r23a`–`r23c` …). The 2021
  version therefore collects into each of its rows every tag the later form
  split it into.
- **The 2018 and 2020 schemas are identical**, but the forms are not: row 18
  is the tax on deregistration under § 81 in 2018–2019 and the tax under
  § 48ca, § 48d and § 48e in 2020. They are two versions so that each period
  carries its own meaning; schema validation cannot tell them apart.
- **The 2012–2020 vzory number their rows differently** from 2021 (from row 11
  onwards, by two), and report the reverse charge on services from a foreign
  supplier under [§ 69 ods. 3](law:sk/2004/222#paragraf-69.odsek-3) on rows
  `r11`/`r12`, apart from the other reverse charges on `r09`/`r10`. The Slovak
  chart has one reverse-charge tax family for both, so for those periods the
  module splits them by the **supplier's country**: a supplier outside Slovakia
  goes to `r11`/`r12`, a Slovak one (or one with no country) to `r09`/`r10`.
  A tax used for one paragraph only can say so in **SK § 69 paragraph
  (pre-2021 vzory)** on the tax form (*Advanced Options*, purchase taxes):
  a dedicated domestic-construction prenos tax is *§ 69 ods. 2 a 9 až 12*
  whoever the supplier is.

There is no version for periods before 2012.

## Setting it up {#setup}

Beyond the [engine's setup](module:l10n_cssk_vat_return_base#setup):

- **Company data used in the XML header**: the VAT number (*IČ DPH*, which must be
  `SK` and ten digits; the *DIČ* comes from the company's **DIČ** field, or is
  the same number without `SK` where that is empty), the tax office from **Daňový
  úrad** (its submission code), the name, the street and house number, ZIP,
  city, phone (written without spaces, as the form allows at most 13
  characters) and e-mail. The house number (*číslo*) is the number at the end
  of **Street** ("Mlynská 1234/5" gives *ulica* "Mlynská" and *číslo*
  "1234/5"), or the street-number fields where the address is kept split.
  **Street 2** is filed as the house number only when it holds nothing but a
  number — a building, a floor or a c/o line there never is; a street that
  does not end in a number is written whole with *číslo* empty.
- **A filer with no IČ DPH**: a person who is not registered for the tax and
  files as *Iná osoba povinná podať priznanie* or *Zdaniteľná osoba podľa § 3
  ods. 5* leaves the company's Tax ID empty and fills in the **DIČ** (a
  citizen the rodné číslo). The return then files the IČ DPH box empty and
  that number, nine or ten digits, as the form's instructions prescribe. For
  the other four statuses an IČ DPH is required.
- **Service products bought from the EU** need the right vendor tax; see
  [below](#eu-services).

## The Slovak return {#usage}

The kinds of return, under *Druh priznania* as the tlačivo prints it, are *Riadne*, *Opravné* and *Dodatočné*. Rows `r01` to
`r29` (with their lettered variants on the 2025 vzor) come from the tax tags of
the Slovak chart, which are named after the rows. In addition:

| Row | How it is filled |
|---|---|
| r17 (daň celkom) | Sum of the tax rows. |
| r18, r18a, r19 | The XML carries the **total** deduction per rate. On screen these totals are the rows named *(internal) odpočet — …*; the rows coded `r18`, `r18a`, `r19` show only their own tag. |
| r30, r31 | Manual: deduction at registration, refunds to travellers. |
| r32 / r33 | Computed: own tax liability or excess deduction, whichever the net comes to. |
| r34 | Manual: the excess deduction of the previous period being offset. |
| r35 | Computed: r32 − r34, not below zero. |
| r36 | On a *dodatočný* return, filled on **Compute** as (r32 − r33) of this return minus (r32 − r33) of the return it amends, unless you overrode it. |
| r37 | Manual. |

Rows named *(internal) …* are working rows; they are not boxes of the form.

**Content checks at export.** The export stops if r32 or r33 is negative, if
both are positive, or if r34 is higher than r32. It also checks that each tax
row is its base row times one of the rates valid for the vzor (19, 5 and 23 %
on the 2025 vzor); that check only warns, on the return's form.

The export also stops if the company has no **Daňový úrad** with a submission
code, because the schema would otherwise accept the return with the tax office
empty. These master-data checks (the IČ DPH or DIČ format and the tax office)
are also shown beforehand on the return's
[readiness panel](module:l10n_cssk_vat_return_base#readiness), marked *Blocks
export*. If no *Oprávnená osoba* is filled in, it warns: that is correct when the
filer files for itself.

**The amended return** carries its *Deň zistenia rozdielu*
(*datumZisteniaDdp*) into the XML only when its kind is *Dodatočné*.

## The first page of the form (Hlavička) {#header}

A Slovak return has a **Hlavička** tab, editable while the return is a draft
or a preview:

| Field | What it fills |
|---|---|
| Postavenie osoby | Who files, as ticked on the first page: *Platiteľ dane (§ 4)* (the default), *Osoba registrovaná pre daň podľa § 7 alebo § 7a*, *Iná osoba povinná podať priznanie (§ 78 ods. 3, 4 a 9)*, *Zdaniteľná osoba podľa § 3 ods. 5*, *Daňový zástupca podľa § 69a* or *§ 69aa* (the last only for periods from 1. 1. 2018). |
| Splnenie podmienok § 79 ods. 2 | Tick it when you meet the conditions for a refund of the excess deduction within 30 days. Offered only to a VAT payer with a monthly period, and exported as 1 only when the return shows an excess deduction (`r33`). |
| Dátum vyhlásenia | The date of the declaration; left empty, the date of the XML export is used. |
| Oprávnená osoba | Name, phone and e-mail of a person filing on the company's behalf, for example a representative under § 9 daňového poriadku. Leave empty when the company files itself. |

Odoo cannot check the § 79 ods. 2 conditions (12 months as a payer, arrears
of at most 1 000 €); ticking the box is your declaration.

## Services received from the EU {#eu-services}

Odoo's Slovak chart maps every purchase tax, under the *Eu intra* fiscal
position, to the acquisition of **goods** (rows 07/08), so a service from an
EU supplier lands on the wrong row. This module adds:

- domestic purchase taxes **23% S**, **19% S** and **5% S** (scope Services);
- their EU counterparts **23 % EÚ S**, **19 % EÚ S** and **5 % EÚ S**, which
  self-assess the tax under § 69 ods. 3 on rows 09b/10b, 09/10 and 09a/10a and
  deduct it.

Set the *S* tax as the vendor tax of your service products. On a bill from an
EU supplier the fiscal position then replaces it with the *EÚ S* tax; goods
keep their usual tax and still go to rows 07/08. The taxes are added to every
Slovak company when the module is installed or upgraded, only where missing.

## Purchases outside the scope of Slovak VAT {#out-of-scope}

A flight is taxed where the transport takes place (§ 16 ods. 4), a foreign
toll or vignette carries the foreign state's VAT (§ 16 ods. 1): neither has
Slovak VAT, and neither is self-assessed. Booked with no tax at all, such a
line looks exactly like a forgotten self-assessment, and the guardrails flag
it. The module adds the purchase tax **0 % MIMO** (*0% OUT*, "Nákup mimo
predmetu dane v tuzemsku") for them:

- 0 %, for services and goods alike, mapped by no fiscal position;
- **no tax grid**, on purpose: the purchase is on no row of the return, in no
  section of KV DPH and not on the EC sales list. The readiness panel and the
  guardrails treat an untagged 0 % purchase tax as outside the scope, not as
  missing from the return.

Use it only for purchases with no Slovak VAT and no self-assessment. A
service from an EU supplier whose place of supply is Slovakia is *EÚ S*
(above), not this. The tax is added to every Slovak company when the module
is installed or upgraded, only where missing.

## Suppliers who are not VAT payers {#non-payer}

A sole trader below the registration threshold (*neplatiteľ DPH*) invoices
without VAT: there is nothing to deduct (§ 49 ods. 1, § 51 ods. 1 písm. a)),
and the bill is on no row of the return and in no section of KV DPH. The
module adds the fiscal position **Domestic, not a VAT payer** ("Tuzemsko –
neplatiteľ DPH") and the purchase tax **0 % NEPL** (*0% NP*, "Nákup od
neplatiteľa DPH"):

- the position is detected automatically for a Slovak contact **without a
  VAT number**, and never for one with a number (see
  [module:l10n_cssk_core](module:l10n_cssk_core)); it sits just before
  "Domestic", which ships without "VAT required" and would otherwise take
  every Slovak contact;
- it maps every domestic purchase tax (23 %, 19 %, 5 % and their *S* and *K*
  variants) to 0 % NEPL, which has **no tax grid** and no account, so the
  product's ordinary purchase tax gives a bill with no VAT on its own;
- sales are not mapped: a Slovak customer without a VAT number is charged
  VAT as before.

A VAT payer whose VAT number is missing on the contact would get this
position too, and lose the deduction: fill in the number, or let
[module:l10n_cssk_registry_verify](module:l10n_cssk_registry_verify) fill it
from the register. Both are added to every Slovak company when the module is
installed or upgraded, only where missing; documents already booked keep
their fiscal position.

## Exempt supplies: rows 13, 14 and 15 {#exempt-rows}

- **Row 14** is the base of **goods** supplied to another member state
  exempt under § 43 ods. 1 a 4, and nothing else. Stock Odoo also put B2B
  services to the EU (*0% EÚ S*) and the first buyer's triangular trade
  (*0% EÚ TRI*) on it. Neither belongs there: a service with its place of
  supply abroad (§ 15) is on no row of the return, only on the EC sales list,
  and the poučenie excludes the first buyer of a triangular trade from rows 13
  and 14. The module takes the row-14 tag off both taxes, and off the invoice
  lines already posted with them.
- **Row 13** is the total of **every** exempt supply (§ 28 to § 43, § 46,
  § 47, § 48 ods. 8), so it includes what rows 14 and 15 itemise: domestic
  exempt supplies, goods to the EU and exports. The vzory up to 2020 number
  the same rows 15, 16 and 17.

A return for a period with EU services that was computed before this change
recomputes with a lower row 14. If such a return was filed, the figure filed
was too high and a dodatočné priznanie corrects it.

## Debit notes received (ťarchopis) {#debit-notes}

A debit note from a supplier corrects a deduction you have already claimed,
so it goes on **row 28** with a minus sign, not on rows 19 to 21 as a new
deduction (§ 53, poučenie bod 43). Where you self-assessed the tax, the base
and the tax are corrected on rows 24 and 25 as well. The return treats a
bill as a debit note when it was created with *Debit Note* (it links to the
bill it corrects) or when its *VAT correction* is set to *Yes*. Set that by
hand on an imported debit note whose original bill is not in Odoo, and set
it to *No* on a linked bill that is not a correction. Supplier credit notes
already reach row 28 through their taxes and are unchanged.

## § 53b correction of deducted tax {#par53b}

*Accounting → Accounting → Oprava odpočítanej dane (§ 53b)* opens a wizard:

| Field | Meaning |
|---|---|
| As of date | The day the overdue period is measured to; the correction entries get this date. |
| Days overdue | Default 100. |
| Denník opráv | A general journal for the entries. |
| Protiúčet (náklad) | The account the corrected tax is moved to, usually 548. |

It lists posted vendor bills, unpaid or partly paid, whose due date is at least
that many days before the date, that deducted tax and have not been corrected
yet. **Vygenerovať opravy** posts one entry per bill: the deducted tax times
the unpaid share, credited to the input-VAT account with the row 29 tag and
debited to the chosen account. Row `r29` of the return picks it up.

Once a corrected bill is paid (fully or in part), the bill shows the button
**Znovu uplatniť odpočet (§ 53b ods. 4)**: it posts the mirror entry for the
tax of what was paid since the correction, dated today, never more than was
corrected. Until version 19.0.1.16.2 a bill partly paid before its
correction was given back too much; check such bills. The bill's *Other
Info* tab shows its *Stav § 53b* and the correction entries.

## § 50 proportional deduction {#par50}

A payer whose purchases serve both supplies with the right to deduct and
supplies exempt without it (§ 28 to § 42) deducts their VAT only in
proportion: during the year by the previous year's coefficient, and in the
last tax period of the year it settles the year with the coefficient
computed from that year's own supplies
([§ 50](law:sk/2004/222#paragraf-50)).

The module adds the purchase taxes **23% K**, **19% K** and **5% K**
(*pomerný odpočet*). Each splits the VAT of the bill: the deductible share goes
to the input-VAT account on its deduction row (r21, r20, r20a; r28 on a credit
note), the rest is added to the cost of the purchase. Use them on bills for
purchases that serve both kinds of supplies. Existing Slovak companies get
them on upgrade.

*Accounting → Accounting → Koeficient pomerného odpočtu (§ 50)* keeps one
record per company and year:

| Field | Meaning |
|---|---|
| Coefficient used (%) | The previous year's final coefficient, used for the whole year; in the first year, the one estimated and agreed with the tax office. |
| Supplies with the right to deduct | Computed: the bases on r01, r01a, r03, r14, r15 and r24 of the year. |
| Exempt supplies without the right to deduct | Computed: the bases of § 28 to § 42 exempt supplies (row 13's own tag). |
| Excluded under § 50 ods. 4 | Entered by hand: supplies the coefficient leaves out (sale of the payer's own investment assets, incidental real-estate and financial transactions). A positive amount is taken from the supplies with the right to deduct, a negative one from the exempt supplies. |
| Final coefficient (%) | Computed from the year's own supplies and rounded **up** to a whole percent; it can be typed. |
| Settlement journal, Cost account for the difference | Where the settlement is posted. |

1. **Apply to the § 50 taxes** writes the coefficient used onto the three
   taxes. Bills already posted keep what they were posted with.
2. After the year, **Compute final coefficient**.
3. **Post year-end settlement** posts an entry dated 31 December: per rate,
   the difference between the tax the final coefficient allows and the tax
   deducted during the year moves between the input-VAT account and the cost
   account, on row r19, r18 or r18a. It also creates the next year's record
   with the final coefficient as the coefficient used.

## § 25a bad-debt relief: rows 26 and 27 {#par25a}

Odoo's Slovak chart has taxes for correcting the tax base of an
uncollectible receivable ([§ 25a](law:sk/2004/222#paragraf-25a)):
*23% BAD DEBT*, *19% BAD DEBT* and *5% BAD DEBT* (*23 % POH*, *19 % POH*,
*5 % POH* in Slovak). The stock chart puts rows 26 and 27 on their invoice
side only, which is the later increase of the base under ods. 8. The relief
itself is an opravný doklad booked as a customer credit note, and on that side
the taxes carried no row, so the relief reached no row of the return, while
KV DPH already listed it in C.1 or D.2.

The module adds rows 26 (base) and 27 (tax) to the credit-note side of these
taxes, archived older-rate copies included, whenever the chart is loaded and on
upgrade. On the upgrade to 19.0.1.22.0 it also tags the lines already booked,
in locked periods too. A return for such a period computed before the upgrade
changes when it is recomputed; if it was filed, a dodatočné priznanie corrects
it.

## Historical rates {#historic-rates}

On install and whenever a company loads the Slovak chart, the module creates
the rates no longer in force as archived taxes (see the
[engine's page](module:l10n_cssk_vat_return_base#historic-rates)):

| Rate | In force | Cloned from |
|---|---|---|
| 20 % | 1. 1. 2011 – 31. 12. 2024 | today's 23 % taxes; their reverse-charge tags are moved from 09b/10b back to 09/10, the rows that existed then |
| 10 % | 1. 1. 2007 – 31. 12. 2024 | today's 19 % taxes |

The 19 % standard rate of 2004–2010 is not generated: today's 19 % taxes are
the reduced rate, and a second family with the same name would collide.

## Limitations {#limitations}

- The filer status only sets the box on the first page. The rows are computed
  the same way for every filer: a person registered under § 7 or § 7a has no
  right of deduction, so check that its return shows none.
- The § 79 ods. 2 conditions are declared by you, not verified.
- The *Settlement* tab tracks the carry-forward of an excess deduction for
  the amount to pay, but does not fill `r34`: enter the amount being offset
  on `r34` with **Override**. Rows r30, r31 and r37 are manual too.
- The § 53b wizard dates its entries on the day you choose; run it for the
  period in which the 101st day falls.
- The reduced-rate row mapping of the 2021 vzor (r01/r02 collecting 19 % and
  5 %) is derived from the structure of the forms, not from a filed return;
  have it confirmed before importing a reduced-rate history.
- Nothing is filed from here: export the XML and submit it on the portal of
  Finančná správa, then mark the return submitted.
