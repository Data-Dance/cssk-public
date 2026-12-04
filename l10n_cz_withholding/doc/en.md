---
title: CZ Withholding Tax — Statement, Notice of Income Paid Abroad, Tax Securing Report
summary: The annual vyúčtování daně vybírané srážkou podle zvláštní sazby daně (§ 38d odst. 9 of the Income Tax Act), month by month from the withholding account, exported as the EPO DPSVD2 XML; the notice of income paid abroad (§ 38da, DPSHL1) and the report of tax secured (§ 38e, DPSZD1), one per payee and payment. Each is validated against the official XSD.
verified: 19.0.1.2.0
---

## What it is for {#purpose}

A payer who withholds tax at the special rate (on dividends and other
shares in profit, on small-scale and agreement income of employees, on
payments to non-residents) must file a statement of that tax for the
calendar year: [§ 38d odst. 9](law:cz/1992/586). The statement is a table of
the twelve months: how much tax should have been withheld, how much was,
and how much was paid.

The module fills that table from the account the tax is booked on, lets you
correct any figure, and produces the XML file the tax portal takes.

It does not withhold the tax, book it or pay it: that is done by your
payroll, dividend and payment entries as before.

## Legal background {#legal}

- **[§ 38d odst. 1 and 2](law:cz/1992/586).** The payer withholds the tax
  when paying the income; on a share in profit at the latest by the end of
  the third month after the month the distribution was decided.
- **§ 38d odst. 3.** The tax withheld is paid to the tax office by the end
  of the calendar month following the month in which the payer had to
  withhold it.
- **§ 38d odst. 9.** The payer files the vyúčtování; its time limit cannot
  be extended. The structure description of the form gives the ordinary
  time limit as three months after the end of the calendar year (§ 137
  odst. 2 of the Tax Code).
- **The form.** Tiskopis 25 5466 MFin 5466, vzor č. 19; filed
  electronically as the EPO structure **DPSVD2**, version 09.04.01 of
  21 October 2025. One statement for the income of legal persons (code 771)
  and one for the income of natural persons (code 772).

## Setting it up {#setup}

**Give each kind of income its own account.** The statement reads an
account and takes everything on it as withholding tax of one kind. The
Czech chart books other direct taxes on 342 as well, the advance tax on
wages among them, so create analytical accounts, for example 342771 for
the tax withheld from legal persons and 342772 for natural persons, and
book and pay each kind there.

The company needs its tax office (*Tax authority*, the finanční úřad), its
DIČ and address, and the signatory of the Czech tax forms: the same data as
for the VAT return, see
[module:l10n_cz_statutory](module:l10n_cz_statutory).

## Preparing the statement {#usage}

*Accounting → Reporting → Statutory Reports → Vyúčtování daně vybírané
srážkou*, *New*:

| Field | Meaning |
|---|---|
| Druh příjmu | 771 for legal persons, 772 for natural persons. |
| Zdaňovací období od / do | The calendar year, or a part of one. |
| Účty srážkové daně | The account or accounts of this kind of tax. |
| Úhrady do | Payments up to this day are taken as payments of the period's tax; the end of the month after the period by default, because the last month's tax is due then. |

**Compute** fills one row per month:

| Column | What it is | Where it comes from |
|---|---|---|
| sl. 1 Mělo být sraženo | tax that should have been withheld | proposed as sl. 2 |
| sl. 2 Bylo sraženo | tax withheld in the month | credits of the account, less debits that are not payments |
| sl. 3 | the part due by the deadline of a return filed within the period | entered |
| sl. 6 | tax that goes with a declaration made later (§ 38k); natural persons | entered |
| sl. 7 | assessed by the tax office for direct payment, with its č. j. | entered |
| sl. 8a Vyúčtovaná částka | sl. 1 − sl. 7 | computed |
| sl. 9 | the difference of a dodatečné vyúčtování | computed against the original |
| sl. 10 Odvedeno | paid for the month | payments set against the oldest tax |

**How entries are read.** A debit of the account against money going out
(a bank or cash account, or a payment waiting for its bank statement) is a
payment to the tax office; a credit against money coming in is a refund
from it. Everything else withholds tax or corrects a withholding, also the
credit in the entry that pays the payee the net amount.

**Which month a payment is for** the books do not say. The module sets the
payments against the oldest unpaid tax first: what the account owed when
the period began (*Dluh z minulých období*), then month by month. So a
January payment of last December's tax is not counted, and this December's
tax takes the payment made in the following January. What is left over when
every month is paid stays on the last month, as an overpayment.

**Correct what the books cannot know.** Type over any figure of a row and
tick *Ručně*: the row then keeps what you typed when the statement is
computed again, and what you typed as paid is taken out of the payments
before the rest is allocated. *Withholding Account* opens the entries the
figures come from.

**Část II.** shows ř. 1 (sl. 1 in total), ř. 4 (sl. 10 in total) and ř. 5,
their difference: positive, more was paid; negative, tax remains to be
paid.

## Corrections and the dodatečné vyúčtování {#amendments}

- **Příloha** (natural persons only): corrections under § 38d of tax
  withheld wrongly, one row each, with the month and year of the wrong
  withholding and of the correction.
- **Dodatečné vyúčtování.** *Dodatečné vyúčtování* on a filed statement
  makes a copy linked to it. Choose type D, enter the day the reasons were
  found and the reasons themselves, and compute: sl. 9 is what is accounted
  now less what the original accounted, month by month.

## Exporting and filing {#filing}

**Export XML** checks the statement, renders the file and validates it
against the official `dpsvd2_epo2.xsd`; **Download XML** gives you the file
to load into the tax portal. **Mark as Submitted** keeps that file as the
filed copy and locks the statement.

Before rendering the export refuses, by name: a negative figure in sl. 1,
2, 3 or 6; sl. 6 or the příloha in a statement for legal persons; an
amount in sl. 7 without its č. j.; a dodatečné vyúčtování without the day
the reasons were found or without any difference in sl. 9, and a difference
in sl. 9 anywhere else; a period that ends in the future.

## Oznámení o příjmech plynoucích do zahraničí (DPSHL1) {#notice}

*Accounting → Reporting → Statutory Reports → Oznámení o příjmech do
zahraničí*. A payer who pays income from Czech sources to a tax
non-resident and withholds tax at the special rate files a notice of that
income (§ 38da of the Income Tax Act; tiskopis 25 5478). A licence fee, a
dividend or interest is notified also where it is exempt or a treaty leaves
it to the other state. One notice is one payee, one kind of income and one
payment.

1. Create a notice and choose the **Poplatník**: the contact fills the
   name, the address, the state of residence and the tax number. What is
   filed is what stands in the fields, so correct them there. Choosing a
   **Vendor Bill** instead fills the payee, the currency, the amount and
   the date from the bill, as a booked liability.
2. Choose the **Druh příjmu** (ř. 20; the kód rozlišení of ř. 21 follows)
   and type the **Sazba daně** as the treaty leaves it. A rate of 0 makes
   the income *osvobozený* for the form.
3. Type the **Hrubý příjem** in the currency of the payment. The module
   proposes the rate of the day, the base in crowns rounded down to whole
   crowns, the tax rounded down to whole crowns (§ 36 odst. 3), ř. 24 (what
   the payee got after the tax, or the liability with the tax) and the due
   date of the tax, which is also the deadline of the notice. Every one of
   them can be typed over.
4. For taxed income add the payments of the tax to the tax office under
   *Informace o úhradě* (ř. 32 to 34).
5. **Check** names what the form would refuse; **Export XML** checks,
   validates against the official XSD and attaches the file. Load it into
   the tax portal and **Mark as Submitted**.

| Income | Deadline | What the form carries |
|---|---|---|
| taxed | with the tax: the end of the month after the one it was to be withheld in | the date of the payment, the tax, ř. 29 and 29a, the payments |
| exempt licence fee, dividend, interest | 31 January of the next year | the year alone, rate 0, no tax and no payments |

A deadline that falls on a Saturday, a Sunday or a svátek moves to the next
working day (§ 33 odst. 4 of the daňový řád): the exempt income of 2025 was
due on Monday 2 February 2026. The deadline shown moves; ř. 29a keeps the
splatnost as § 38d odst. 3 states it.

Exempt interest is notified only for the months in which it exceeds
300 000 Kč for the payee (§ 38da odst. 5 písm. a); the form reminds you,
it does not add the month up. A **Následné oznámení** is made from a
submitted notice: it is a copy of type N that needs the day the reasons
were found and, in the poznámka, which notice it follows.

## Hlášení o provedení srážky zajištění daně (DPSZD1) {#securing}

*Accounting → Reporting → Statutory Reports → Hlášení o zajištění daně*.
Where income of a non-resident from outside the European Union and the
European Economic Area is NOT taxed by withholding, the payer secures tax
from it (§ 38e) and reports each securing with its payment (odst. 6;
tiskopis 25 5477).

1. Choose the payee, or a vendor bill, as above.
2. Name the kind of income by its provision of § 22 (ř. 06) and choose the
   rate: **A** 1 %, **B** 10 %, **C** and **D** the rates of § 16 and § 21
   for a partner of a v. o. s. or a general partner of a k. s.
3. Type the income in crowns (ř. 08). For A and B the securing (ř. 09) is
   proposed, rounded UP to whole crowns (§ 38e odst. 5); for C and D type
   it.
4. Fill the day of the accounting event (ř. 10), the decisive day (ř. 11)
   and, once paid, the day of the payment (ř. 12). The deadline shown is
   the end of the month after the decisive day, moved off a Saturday, a
   Sunday or a svátek to the next working day.
5. **Check**, **Export XML**, load, **Mark as Submitted**.

A regular report for a resident of the Union or the EEA is refused. The
rate **E** (0 %) exists for a **Následné hlášení** that takes back a
securing made wrongly, and only there.

## Filing readiness {#readiness}

The statement and both documents show, above the sheet, what the company still
lacks for them. Settings → Accounting → Filing readiness shows one
line per form.

- Blocks the export: no competent finanční úřad (c_ufo_cil) or one that cannot
  be filed, and no DIČ. The export refused these before; the documents' Check
  now names the same items, word for word, instead of a second test of the tax
  office.
- Check: who files (legal entity or natural person) is not set, and the name of
  the natural person or of the person entitled to sign is missing, as on the
  DPH forms, since all three carry the same filer block.
- Check, the statement only: journal entries still in draft on its withholding
  accounts between the start of the period and the payment cutoff, which the
  computation leaves out; and an account shared with the statement of the other
  kind of income in the same year, which would count the same tax in both.

## Limitations {#limitations}

- **One kind of tax per account.** The statement cannot tell the tax
  withheld from a company from the tax withheld from a person on a shared
  account, nor either from the advance tax on wages.
- **The allocation of payments is a proposal.** Oldest tax first is how a
  tax account is settled; it is not something the form or the act says
  about your payments. A payment made in the first month after the period
  for that month's own tax is taken as a payment of the period: shorten
  *Úhrady do* or type the row.
- **A correction booked in a later month lowers that month's tax**, not
  the month it corrects; move it by typing the two rows.
- **The portal's check, not a filing.** A yearly statement, a notice and a
  securing report were loaded into the tax portal's form on 26 November
  2026 and passed its *Protokol chyb* without a critical or a serious
  error. It still warns where the company has no územní pracoviště, where
  the payments of a notice (ř. 32 to 34) do not add up to the tax
  withheld, and where a securing report lacks the payee's full address or
  a permanent establishment in the Czech Republic. Nothing was filed.
- **The notice and the securing report are filled, not computed.** They
  propose amounts from what you type or from a bill; they do not read the
  withholding account, do not know a treaty rate and do not add up the
  exempt interest of a month. Nor do they feed the yearly statement, which
  reads the account.
- **A dividend of a share that is a security** has its base rounded to
  haléře, not to crowns: type the base over.
- **A credit note is not notified by a negative notice.** The portal
  refuses negative amounts; describe it in the poznámka of a následné
  oznámení.
- **Not included:** the bank account table of the yearly statement (not
  filled since 2012), the free text attachment of the notice, the payer
  that took the duties over under § 38c odst. 3, and the statement of
  advance tax on wages, which is a different form.
