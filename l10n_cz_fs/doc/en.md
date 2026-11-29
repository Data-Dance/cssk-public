---
title: CZ Financial Statements (Rozvaha / VZZ)
summary: The Czech rozvaha, výkaz zisku a ztráty, přehled o peněžních tocích and přehled o změnách vlastního kapitálu computed from the ledger, ready to be filed with the corporate income tax return.
verified: 19.0.1.4.0
---

## What it is for {#purpose}

The Czech country layer of the financial statements described in
[module:l10n_cssk_fs_base](module:l10n_cssk_fs_base). It installs six
statement versions, valid from 1 January 2025:

| Version | Statement |
|---|---|
| Rozvaha 2025 (plný rozsah) | balance sheet in full scope; assets in brutto / korekce / netto |
| Rozvaha 2025 (zkrácený rozsah) | balance sheet in abridged scope |
| Výkaz zisku a ztráty 2025 (plný rozsah) | income statement by nature (*druhové členění*), full scope |
| Výkaz zisku a ztráty 2025 (zkrácený rozsah) | the same in abridged scope |
| Přehled o peněžních tocích 2025 | cash flow statement, indirect method |
| Přehled o změnách vlastního kapitálu 2025 | statement of changes in equity |

Every account of the Czech chart of accounts reaches exactly one row, so
*AKTIVA CELKEM* equals *PASIVA CELKEM* and the result in the výkaz zisku a
ztráty equals revenue minus costs. The rozvaha and the výkaz zisku a ztráty
are what [module:l10n_cz_dppo](module:l10n_cz_dppo) files as the výkazy of the
corporate income tax return.

## Legal background {#legal}

- **Components.** The účetní závěrka consists of the rozvaha, the výkaz zisku
  a ztráty and the příloha; a commercial company also includes the přehled o
  peněžních tocích and the přehled o změnách vlastního kapitálu, which small
  and micro entities are not obliged to prepare —
  [§ 18 odst. 1 and 2 of the Accounting Act](law:cz/1991/563).
- **Full or abridged.** The závěrka is prepared in full or abridged scope
  (*plný* / *zkrácený rozsah*); an entity that is not obliged to have it
  audited may use the abridged scope —
  [§ 18 odst. 4 of the Accounting Act](law:cz/1991/563). The implementing
  [vyhláška č. 500/2002 Sb.](law:cz/2002/500) sets the layout: an abridged
  rozvaha of a small entity has the items marked with letters and Roman
  numerals, plus C.II.1–C.II.3; a micro entity's has the lettered items only
  ([§ 3a odst. 2](law:cz/2002/500)). A commercial company always prepares the
  výkaz zisku a ztráty in full scope; the abridged one (items marked with
  Roman numerals, letters and the computed items) is open only to small and
  micro entities that are not commercial companies and are not audited
  ([§ 3a odst. 3 and 4](law:cz/2002/500)). The order of items is in its
  příloha č. 1 (rozvaha) and č. 2 (výkaz zisku a ztráty, druhové členění).
- **Kind of závěrka.** A závěrka drawn up to the last day of the accounting
  period is *řádná*, otherwise *mimořádná* —
  [§ 19 odst. 1 of the Accounting Act](law:cz/1991/563).
- **Publication.** Entities entered in the public register publish the
  závěrka by depositing it in the collection of documents (*sbírka listin*) —
  [§ 21a of the Accounting Act](law:cz/1991/563).

## Setting it up {#setup}

Nothing is specific to this module beyond the
[framework setup](module:l10n_cssk_fs_base#setup). Two company fields are
needed for the export:

- *DIČ* (the company's tax number), required by every export;
- *Tax Authority* (finanční úřad), required as well when the Czech statutory
  module ([module:l10n_cz_statutory](module:l10n_cz_statutory)) is installed.

**Account tags for the full výkaz zisku a ztráty.** A few items of the full
scope cannot be told apart by account number, so they read an account tag
(*Accounting → Configuration → Chart of Accounts*, field *Tags*). Open an
analytic account for the flow and give it the tag:

| Tag | Item | Account |
|---|---|---|
| VZZ IV.1 | income from shares, controlled or controlling person | 661…, 665… |
| VZZ V.1 / V.2 | income from other long-term financial assets (bonds, loans), controlled person / other | 665… |
| VZZ VI.1 | interest income, controlled or controlling person | 662…, 666… |
| VZZ J.1 | interest expense, controlled or controlling person | 562… |
| VZZ E.1.2 | temporary impairment of intangible and tangible fixed assets | 559… |
| VZZ E.2 | impairment of inventories | 559… |

Untagged amounts go to IV.2, VI.2, J.2 and E.3 (and 558, the *zákonné
opravné položky*, which the law allows for receivables only, is always
E.3), so an entity without such flows needs no setup. An account can carry
only one of these tags.

## Preparing the statements {#usage}

*Accounting → Reporting → Statutory Reports → Balance sheet* (or *Income
statement*, *Cash flow statement*, *Statement of changes in equity*), *New*.
The matching 2025 version is preselected for a period from 2025 on — for
the rozvaha and the výkaz zisku a ztráty the **full scope**, which every
entity may use and every commercial company must use for the výkaz zisku a
ztráty. To prepare the abridged scope, pick the *(zkrácený rozsah)* version
in the *Version* field before computing. Click
**Compute** and review the tree as described in
[the framework guide](module:l10n_cssk_fs_base#review).

**What the rows contain:**

- **Rozvaha, full scope.** Every item of příloha č. 1, in its order, down to
  B.I.2.1. Software or C.II.2.4.3. Stát – daňové pohledávky. A few accounts
  are reported on the side their own balance dictates: an overdrawn bank
  account (221) under C.II.2. Závazky k úvěrovým institucím, a debit balance
  of 336 or 341–347 under C.II.2.4.2 / C.II.2.4.3, a credit balance of 373
  under C.II.8.7, a deferred tax asset (debit 481) under C.II.1.4. The chart
  has no long-term receivable accounts, so the C.II.1. items other than
  C.II.1.4 — and C.I.4., C.I.9.1., C.I.9.2. and the convertible bonds —
  are *manual* rows: zero until you enter an amount over them (remember to
  lower the short-term item by the same amount).
- **Rozvaha, abridged scope.** The items marked with letters and Roman
  numerals: A., B.I.–B.III.,
  C.I.–C.IV., D. on the assets side; A.I.–A.VI., B., C.I., C.II., D. on the
  liabilities side. Both scopes: assets carry *Brutto* and *Korekce* (oprávky and opravné
  položky). Accrued items are reported in D. Časové rozlišení aktiv / pasiv.
  **A.V. Výsledek hospodaření běžného účetního období** is the movement of
  classes 5 and 6 within the period — the same figure as the result in the
  výkaz zisku a ztráty — so the rozvaha balances before the year's result is
  closed to 431.
- **Výkaz zisku a ztráty, full scope.** Every item of příloha č. 2,
  including D.2.1–D.2.2 (524–526 / 527–528), E.1.1 (551, 557), and the items
  read from account tags described under [Setting it up](#setup).
  Proceeds from selling shares and securities (661) are reported under IV.
  Výnosy z dlouhodobého finančního majetku – podíly, against G. Náklady
  vynaložené na prodané podíly (561); losses on revaluing securities (564)
  under K. Ostatní finanční náklady, beside their gains (664) in VII.
- **Výkaz zisku a ztráty, abridged scope.** The lettered and Roman-numbered
  items with some of their sub-items (A.1–A.3, D.1–D.2, III.1–III.3, F.1–F.5,
  L.1–L.2), the computed results and *Čistý obrat za účetní období*. Accounts
  661 and 665 are reported entirely under IV., 564 under K.
- **Přehled o peněžních tocích.** Every non-cash account falls into
  operating (A), investing (B) or financing (C) activity, so A + B + C equals
  the change in cash between *P.* (start) and *R.* (end); row *G. Kontrola*
  shows any difference.
- **Přehled o změnách vlastního kapitálu.** Opening and closing equity and
  the year's movements by component; *Kontrola* shows any difference.

## The účetní závěrka as one PDF {#pdf}

The *sbírka listin* takes the závěrka as a PDF. *Accounting → Reporting →
Statutory Reports → Účetní závěrka (PDF)*, *New*, puts its parts into one
document ([§ 18 of the Accounting Act](law:cz/1991/563)):

1. **Link the statements.** *Rozvaha* and *Výkaz zisku a ztráty*, computed,
   for the same period; picking the rozvaha fills the period. The *Přehled
   o peněžních tocích* and the *Přehled o změnách vlastního kapitálu* are
   optional: small and micro units need not compile them.
2. **Fill the heading** on the first tab, the facts § 18 odst. 3 lists.
   Name, seat and IČO come from the company. *Zápis ve veřejném rejstříku*
   is proposed from the company's *Trade registry*, *Právní forma* from its
   entity type, the *podpisový záznam* from the signatory of the Czech tax
   forms where that is set; all stay editable here. Add *Předmět podnikání*
   and *Okamžik sestavení*.
3. **Write the příloha** on the two other tabs: one field for each item
   [§ 39 odst. 1 of the decree](law:cz/2002/500) asks of every unit
   (valuation, depreciation and adjustments, foreign currency, fair value,
   receivables and debts due after more than five years, security,
   advances and loans to members of the bodies, exceptional items,
   commitments not in the rozvaha), the average number of employees, own
   shares (odst. 2), events after the rozvahový den, and *Další informace*
   for what a medium or large unit owes beyond that (§ 39b, § 39c). A field
   left empty prints no heading.
4. **Vytvořit PDF.** The document is kept on the record and downloaded.

The PDF opens with the heading, then each statement on its own pages (the
rozvaha as AKTIVA with *Brutto*, *Korekce*, *Netto* and the netto of the
previous period, and PASIVA), then the příloha with the heading again and
the signature block. Amounts are in **whole thousands**, as [§ 4 odst. 9 of
the decree](law:cz/2002/500) says, each rounded on its own, a half away
from zero; *v celých milionech* is accepted only where total assets reach
10 000 000 000. Every part is headed with the unit and the currency.

It refuses to print: without both statements, with a statement not computed
or of another period, without the legal form, the business, the moment of
compilation or the signatory, with a moment of compilation before the
rozvahový den, and where AKTIVA and PASIVA of the rozvaha differ.

The signature is put on the PDF outside Odoo. The same file can go to the
register court directly or be attached to the request in the corporate tax
return ([module:l10n_cz_dppo](module:l10n_cz_dppo#registry)) as the
*příloha*.

## Filing {#filing}

- **With the corporate income tax return.** Link the computed rozvaha and
  výkaz zisku a ztráty on the return in
  [module:l10n_cz_dppo](module:l10n_cz_dppo); it files them as the return's
  výkazy, in the scope of the linked statements. Both must be of the same
  scope.
- **Export XML** on a statement produces a structured file of the module's own
  design. No official schema exists for the Czech statements on their own, so
  the versions declare that and the file is exported without XSD validation.
  It is not a filing format; use the screen and the XLSX export
  ([module:l10n_cssk_fs_xlsx](module:l10n_cssk_fs_xlsx)) as working papers.
- **To the sbírka listin directly:** the [PDF of the závěrka](#pdf).

## Limitations {#limitations}

- **The PDF is not a form.** No official layout of the statements exists;
  the document follows the decree's order of items and prints every row of
  the scope, zero rows included. The příloha is what you write: the module
  does not judge whether it is complete for your category, compiles no
  table of movements of fixed assets (§ 39a, § 39b) and takes the average
  number of employees as typed. Rounding each row to thousands on its own
  can leave a sum one thousand off its parts; AKTIVA and PASIVA are
  compared as printed. The file is not signed and not sent anywhere.
- **Only the D. placement of accruals.** The decree lets an entity report
  accruals either in C.II.3. / C.III. or in D. ([§ 3 odst. 3 and
  4](law:cz/2002/500)); both scopes use D.
- **The abridged and full versions differ on a few accounts.** The abridged
  rozvaha reports 491 under A.IV. (the full one under A.I.1, as § 14 of the
  decree says) and reports 221, 336, 341–347, 373 and 481 net on one side
  only. Totals agree; prefer the full scope where those accounts matter.
- **The micro scope** (lettered items only) is not offered; a micro entity
  may use the abridged scope.
- **Earlier years' results must reach A.IV. through the books.** A.IV. reads
  426, 428, 429 and 431 (and 491 in the abridged scope). If a previous year was never closed — its result
  not carried to 431 by the year-end closing and the opening of the books —
  that result is on no row, and **AKTIVA and PASIVA differ by exactly that
  amount**. Post the closing and opening (or the transfer to 431) for that
  year rather than adjusting a row. Until version 19.0.1.1.1 A.V. read the
  cumulative balance of classes 5 and 6, which kept the totals equal by
  putting earlier years' results into A.V.
- C.II. Pohledávky is not split into long-term and short-term by the ledger
  (the chart has no accounts for it); enter long-term amounts over the manual
  C.II.1. rows of the full scope.
- Collective allowances (*opravné položky*) 091, 092, 095, 096 and 391 are
  shown with B.I.4, B.II.4.3, B.II.5.1, B.III.5 and C.II.2.1. If one relates
  to another item, discuss the presentation with your accountant.
- Statements can be created only from 2025; there is no earlier version.
- Off-balance-sheet accounts of class 7 belong on no statement; if they carry
  balances they can appear under *Unmapped accounts* and can be ignored there.
- The account mapping follows the standard Czech chart and must be reviewed
  with your accountant, especially the split of receivables and payables and
  the allocation of opravné položky.
