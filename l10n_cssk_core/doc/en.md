---
title: CZ/SK Localization — Shared Core
summary: The common foundation of the Czech and Slovak statutory modules — settings, tax offices, IČO checking, the VAT period of a document, the life cycle of a statutory filing and the filed-versus-computed comparison.
verified: 19.0.1.33.1
---

## What it is for {#purpose}

Every Czech and Slovak statutory module of this localization — VAT returns,
control statements, EC sales lists, financial statements, income-tax returns
— builds on this module. You rarely install it on purpose: it comes with the
first of them, or with the full suites
[module:l10n_cz_datadance](module:l10n_cz_datadance) and
[module:l10n_sk_datadance](module:l10n_sk_datadance).

What it gives you directly:

- one **settings block** for the whole localization;
- the registry of **tax offices** and **entity types** the filings use;
- an **IČO check** on Czech and Slovak contacts;
- the **taxable supply date** on invoice lists and a **VAT period declared**
  date on documents, with optional VAT deferral entries;
- the **statutory footprint** of a posted document, and a preview of it on a draft;
- the **life cycle shared by all statutory filings** — compute, export,
  mark submitted, amend — with a **readiness panel** saying what the company
  still lacks to export each form, and the **filed vs computed** comparison
  screens;
- a **statement account mapping** for charts that do not use the standard
  account codes.

It depends only on Odoo's `account` and `mail`, so it works on Community and
Enterprise.

## Settings {#setup}

*Accounting → Configuration → Settings*, block **Czech / Slovak
Localization**:

| Setting | What it does |
|---|---|
| Extra accounting menus (Community) | Installs OCA `account_usability`, which adds the accounting menus Enterprise has (general ledger, journals, aged balances…). Shown on Community only. |
| Financial reports (Community) | Installs OCA `account_financial_report`: general ledger, trial balance, partner ledger, aged balance, journal ledger. Shown on Community only. |
| Default tax authority | The tax office (*daňový úrad* / *finanční úřad*) your filings are addressed to. Only offices of the company's fiscal country are offered. |
| VAT declared in a later period | An account for VAT deferral entries — see [VAT deferral](#vat-deferral). Empty: off. |
| VAT period of received documents | The date that puts a vendor bill, refund or receipt into a VAT period: its *accounting date* (the default) or its *taxable supply date* — see [VAT period declared](#vat-period-declared). |
| Accounting date from the taxable supply date | Slovak companies only: books a customer invoice issued after the supply in the period of the supply — see [Accounting date](#accounting-date). |
| Statutory footprint on drafts | Shows the *Statutory footprint* on drafts as well, as a preview — see [Statutory footprint](#footprint). On by default. |
| Filing readiness | Read-only: what the company still lacks for each installed statutory form — see [Filing readiness](#readiness). |
| Year-end closing journals | The journals holding the year-end closing and reopening entries (e.g. *UZAVIERKA*, *OTVORENIE*). Their entries are left out of the financial statements, the income-tax return and the financial reports, so that closing the year does not wipe out the balance sheet and the profit and loss. Leave empty if the year is never closed in this database. |

The full suites add their own switches to this block, one per optional module.

**Slovak date format.** Installing the module sets the Slovak language to
write dates as dd.mm.yyyy (31.12.2026), the way Slovak documents do; Odoo
ships it as 31/12/2026. Czech already uses dd.mm.yyyy.

## Your company {#company}

On the company form (*Settings → Companies*), after *Country*:

- **Tax Authority** — the same field as *Default tax authority* above.
- **Entity Type** — legal entity or natural person, from the
  [entity types](#registries) of the company's country; some forms change
  with it.

The commercial-register entry (*Spoločnosť zapísaná v obchodnom registri…* /
*zapsaná v obchodním rejstříku…*) goes in Odoo's own **Trade Registry** field
on the company, which the Slovak and Czech localizations print on the invoice.
This module used to offer a separate *Registration Info* field that no
document printed; it is gone from the form, and upgrading copies a value
entered there into *Trade Registry* if that was empty.

## Contacts and the IČO {#partners}

On contacts whose country is the Czech Republic or Slovakia:

- The **IČO** is shown beside the VAT number, whichever country's Odoo
  localization is installed: a Czech customer on a Slovak database has it
  there as well. It is shown on individuals too (Odoo normally shows it only
  on companies), because a sole trader buying online is created as a person
  and still has an IČO, and on a contact person of a company, read-only,
  because there it is the company's own number. The copy Odoo keeps under
  *Sales & Purchase → Misc* is hidden for these partners.
- The IČO is **checked when you save**: it must have 6 to 8 digits and a
  valid check digit (the weighted modulo-11 used by both countries). A wrong
  value is refused with a message naming the company — typing the company name,
  the VAT number or `Test` into the field is no longer possible.
- A valid IČO is stored **with leading zeros to eight digits**: `580007`
  becomes `00580007`.
- **Entity Type** appears before the VAT number, for classifying the partner
  in statutory forms. It offers only the types of the partner's country, and
  is hidden for partners of other countries.

On a Slovak contact the **VAT number** (Tax ID) must be an IČ DPH with its `SK`
prefix. Ten digits without it are a DIČ and are **refused when you save**. Odoo
would otherwise add `SK` by itself and turn the DIČ of a company that is not
registered for VAT into a VAT number it does not have. For such a company
leave the field empty.

Contacts of other countries are not checked: a German `HRB 12345` is accepted
as it is.

## Partners who are not VAT payers {#non-payer}

A fiscal position can be marked **Partner not a VAT payer**. Detected
automatically, it then applies only to a contact **without** a VAT number;
Odoo can require a VAT number ("VAT required") but not its absence, so
without this a position for non-payers would either catch every VAT payer
or never be reached. It can therefore share its country with the domestic
position and come before it. The bare VAT field decides, not the VIES
answer: a VAT payer whose VIES check failed stays a payer.
[module:l10n_sk_vat_return](module:l10n_sk_vat_return) ships such a position
for Slovakia, and the guardrails and the AI bill extraction read the mark. A
Czech neplátce often holds a DIČ in the VAT field, so in Czechia the
position is assigned on the contact by hand.

## Tax offices and entity types {#registries}

*Accounting → Configuration → CZ/SK Localization*:

- **Tax Authorities** — the offices filings are addressed to, each with a
  stable code, the code written into the XML (*Submission Code*) and, for a
  Czech territorial workplace (*územní pracoviště*), the regional office it
  belongs to. The Czech and Slovak statutory modules load the offices; you
  normally only pick one. The offices listed are those of the fiscal
  countries of the companies currently **selected** in the company switcher:
  working in a Czech and a Slovak company at once, you see both.
- **Person / Entity Types** — legal entity and natural person for each of
  the two countries (codes SK-PO, SK-FO, CZ-PO, CZ-FO), installed with this
  module, so they exist whichever country's statutory module is installed.
- **Statement account mapping** — see [below](#account-mapping). Visible to
  accounting administrators.

## VAT period of a document {#vat-period}

### Taxable supply date

The customer invoice and bill lists get a **Taxable Supply Date** column
(optional, shown by default), and the search gets a filter and a grouping by
it. The taxable supply date (*deň dodania* / *DUZP*) decides the VAT period of
a sale.

On a **Slovak customer invoice or credit note**, the date may be left empty
when the supply was made on the invoice date; the law asks for it only when
the two differ. The empty field says *Invoice Date* in grey, and confirming
the document fills that date in. A date you entered is never changed. If you
delivered on another day, enter that day before confirming: Odoo cannot know
it. The field stays empty on vendor bills, and on a document whose accounting
date is in another month than its invoice date (for example because the month
is locked), so that confirming never moves its VAT to a closed period. Czech
documents are not affected: Odoo fills in today's date when they are created.

### Accounting date of Slovak sales {#accounting-date}

The general ledger, the profit and loss and the other ledger reports go by the
**accounting date**, which Odoo takes from the invoice date. An invoice issued
on 5 December for a supply of 30 November would therefore be December revenue.
In a Slovak company, a **customer invoice or credit note** whose *Taxable
Supply Date* is earlier than its invoice date is booked on the taxable supply
date instead, so revenue, receivable and VAT fall in the same period. The
draft shows the resulting *Accounting Date* before you confirm; to change it,
change the taxable supply date. The due date still runs from the invoice date.

- **The number follows the accounting date.** An invoice issued in January for
  December gets a number of the old year.
- **A locked period wins.** The document is then booked in the first open
  period, while the VAT return still reports it by the taxable supply date.
- **A supply after the invoice date** changes nothing: the document is booked
  on the invoice date. Revenue of a later period is a matter of deferrals.
- **The rule follows the date, not the content.** Where the taxable supply
  date is not the period the service belongs to, as with a yearly
  subscription, use deferrals as before.

The switch **Accounting date from the taxable supply date** is on for a new
company and off for one that already had posted customer invoices when the
feature arrived. To switch over existing books, turn it on and set **For
supplies made since** to the first day of a financial year. Posted documents
keep their accounting date. A draft made before the change takes the new rule
when one of its two dates is changed.

### VAT period declared {#vat-period-declared}

On invoices, credit notes and bills, after the due date, **VAT period
declared** names the period in which the VAT is reported when that differs
from the usual date. Leave it empty in the normal case.

The statutory returns choose the period of each document like this:

| Document | Period |
|---|---|
| Customer invoice, customer credit note | *VAT period declared* if filled; otherwise the taxable supply date; otherwise the accounting date |
| Vendor bill, refund, any other entry | *VAT period declared* if filled; otherwise the accounting date |

Fill it on a bill whose deduction you claim later than the period it is booked
in, on a correction declared in a later period, or on a document entered late.
The legal background is in [Legal background](#legal).

**Books locked early.** If you lock a period before all its bills have
arrived, a late bill is booked in the open period while its deduction still
belongs on the return of the locked one. Set **VAT period of received
documents** to *Taxable supply date* and the second row of the table changes:

| Document | Period |
|---|---|
| Vendor bill, refund, receipt | *VAT period declared* if filled; otherwise the taxable supply date; otherwise the accounting date |

The *Taxable Supply Date* of a bill then names its VAT period on the VAT
return and the control statement, and its *Delivery Date*, where filled in, is
the date of supply the control statement prints and the date that decides the
VAT rate. An advance tax document keeps its taxable supply date (the day the
advance was paid) for both. Customer documents are not affected. The VAT
deferral entries below still follow *VAT period declared* only.

### VAT deferral entries {#vat-deferral}

When *VAT period declared* falls in a later month than the accounting date,
the VAT return reports the tax later, but account 343 still carries it in the
month of booking, so 343 no longer agrees with the return. If you set an
account in **VAT declared in a later period**, posting such a document also
creates two journal entries in the first miscellaneous journal:

1. on the accounting date, the tax is moved from the VAT account to the
   deferral account;
2. on the declared date, it is moved back. If that date is still ahead, the
   entry is posted automatically when it comes.

Only tax lines that take part in the tax closing are moved. The entries carry
no taxes or tax tags, so no return reads them. The document shows
**VAT deferral: *n* entries** with a link to them; each entry shows the
document under *VAT Deferral Of*. Resetting the document to draft, cancelling
it, or changing the declared date cancels the entries (and creates new ones
where still needed).

## Legal background {#legal}

The *VAT period declared* exists because the deduction may be claimed later
than the supply:

- **Czech Republic** — the deduction may be claimed at the earliest for the
  period in which its conditions (above all, holding the tax document) are met,
  and no later than the end of the second calendar year after the year the
  right arose: [§ 73 odst. 2 and 3 of the VAT Act No. 235/2004 Sb.](law:cz/2004/235).
- **Slovakia** — the deduction is made at the earliest in the period the right
  arose and at the latest in the last period of that calendar year, provided
  the payer holds the invoice by the deadline for that return; otherwise in the
  period the invoice arrives:
  [§ 51 ods. 2 of the VAT Act No. 222/2004 Z. z.](law:sk/2004/222#paragraf-51.odsek-2).

The *accounting date* of a Slovak sale follows the day of supply because that
is the day the accounting case takes place
([§ 2 ods. 1 of opatrenie 740/2002 Z. z.](law:sk/2002/740)) and because items
are booked in the period they relate to in time and substance
([§ 3 ods. 1 of the Accounting Act](law:sk/2002/431#paragraf-3.odsek-1)).

The module records the period you choose. It does not check that the choice
respects these limits.

## Statutory footprint {#footprint}

A posted invoice or journal entry has a **Statutory footprint** button
(accounting users only). It lists the statutory report rows the document feeds
— form, row code and description — and, where a filing for the period already
exists, the filing with a link to it. An empty *Filing* column means no return
for that period has been generated yet; the rows are what it would feed. Which
forms appear depends on the statutory modules installed.

A draft has the button too, unless *Statutory footprint on drafts* is switched off in Settings. Its list is a **preview**: the rows the document would feed if it were confirmed as it stands. No return is looked up for it, since every return reads posted documents; only a filing that already names the document, such as an Intrastat declaration made before it was reset to draft, still shows in *Filing*. Changing the document can change the rows, and so can *Confirm*, which may move the accounting date to another period (a locked one, for example). A cancelled document has no footprint.

## Statutory filings: the common life cycle {#filings}

The VAT return, control statement, EC sales list and the other forms are
separate modules, but they share one life cycle provided here:

| Step | Button | What happens |
|---|---|---|
| Draft → Preview | *Compute* | the rows are computed from the ledger |
| Preview → Exported | *Export XML* | content checks run, the XML is produced and validated against the official schema, and attached. A failed check blocks the export; a **warning** does not, but it is shown in a notification, posted to the chatter and kept in *Export warnings* until the next export — read it before filing |
| Exported → Submitted | *Mark Submitted* | the exported XML is frozen as the **filed copy** (*Filed XML*), the date is recorded and the filing is locked: it can no longer be recomputed, re-exported or deleted |
| | *File it* | opens a delivery record for the authority's receipts — see [module:l10n_cssk_submission_base](module:l10n_cssk_submission_base) |
| Submitted → Draft | *Reset to Draft* | accounting administrators only; the filed copy is kept |
| | *Dodatočný / opravný* | on a submitted filing: creates a draft amendment linked to the original |

Every XML ever marked submitted stays in **Filed history**, so after a reset,
recompute and resubmit the originally filed copy is still there. Enter the
confirmation number from the portal in **Submission reference**.

**The period.** The VAT return, the control statement and the EC sales list
are filed for a calendar month or a calendar quarter, and pick it the same
way: *Period Type*, then *Period* — one control showing "October 2026" or
"Q4 2026" that offers the months or quarters of a year, with arrows to change
the year. A new filing opens on the last closed period, and the form version
valid for the period, with the regular kind of filing, is selected from it.
The Slovak withholding and transaction tax notices, which are monthly, pick
their month in the same control. A filing whose period is not a whole
calendar month or quarter, or whose version is not valid for it, saves (a
draft, or a historical filing as it was filed) but its XML is not exported.

**Filing deadlines.** Where a form computes its filing deadline (the VAT
return, for instance), a deadline falling on a Saturday, a Sunday or a public
holiday of the country moves to the next working day:
[§ 27 ods. 4 of the daňový poriadok No. 563/2009 Z. z.](law:sk/2009/563#paragraf-27.odsek-4)
and [§ 33 odst. 4 of the daňový řád No. 280/2009 Sb.](law:cz/2009/280). A
memorial day (*pamätný deň* / *významný den*) is a working day. The OSS
return is the exception: its deadline is set by EU law and does not move.

**Historical filings.** A filing migrated from a previous system is in state
*Historical filing*: it records what was actually filed and cannot be
computed, exported or submitted. It can be amended, and it can be compared
with what Odoo computes for its period (*Compare with computed*, see below).

## Filing readiness {#readiness}

The VAT return, the control statement, the EC sales list, the OSS return, the
income-tax return, the financial statements and several forms of the country
modules show a yellow panel at the top of the form when the company is not
ready to file it: *What this company still lacks for this form*, one line per
item, each with a link that opens the record to fix (the company, a tax).

| Mark | Meaning |
|---|---|
| **Blocks export** | A check the export enforces. While it stands, *Export XML* refuses with the same words — the company's VAT number, for instance, or the tax office the country module requires. |
| **Check** | Advisory; it never stops the export. |

The advisory items this module adds: the company's fiscal country is not the
Czech Republic or Slovakia; a form that identifies the company by its IČO
finds no valid one; a form that differs between a legal entity and a natural
person finds no *Entity Type* on the company; a VAT return or control
statement is monthly while the company's previous VAT return was quarterly,
or the other way round. Each form adds the taxes used in its period that it
cannot read; its own page says which. With
[module:l10n_cssk_guardrails](module:l10n_cssk_guardrails) installed, the VAT
return, the control statement and the EC sales list also list what the
statutory checks find in their period, as advisory items.

The panel covers the company's master data and the set-up of the taxes it
used. Checks on the statement's own rows (a missing customer VAT number, the
form's control rules) still run at export, as before. A historical filing
shows no panel.

*Accounting → Configuration → Settings*, block **Czech / Slovak
Localization**, **Filing readiness** shows the same for every installed form
at once: one line per form, either *nothing missing in the master data* or the
number of items, which unfolds to the items with their links. No period is
chosen there, so the tax checks read the documents of the last twelve months.

## Filed vs computed {#comparisons}

*Accounting → Reporting → Statutory Reports → Filed vs computed*:

- **Comparisons** — one line per filing and per basis of comparison, with the
  counts of rows that agree, findings, rows still to review, and the totals.
- **Rows to review** — the individual rows across all comparisons, filtered to
  those needing an answer.

A comparison is created by a button on a filing. *Compare with computed* on a
historical filing puts it beside what Odoo computes for the same period; the
Slovak suite adds comparisons of one filing with another and with account 343
(see [module:l10n_sk_datadance](module:l10n_sk_datadance)). **Compared against**
says which of these the right-hand column holds:

| Compared against | Right-hand column |
|---|---|
| The filing, recomputed | what Odoo computes for the filing's period |
| The ledger | the balance in the accounts, e.g. 343 |
| Another filing | a different filing for the same period |

Each row has a **result**:

| Result | Meaning |
|---|---|
| Agrees | same figure on both sides |
| Amount differs | same row, different amount |
| Same amount, different row | the two sides put the same amount on different rows (shown as a linked pair) |
| Only the filing has it / Only we compute it | the row exists on one side only |
| Vocabularies not mapped | the two sides use row codes that cannot be matched |
| Difference is expected | a structural gap, e.g. the control statement covers less than the return |
| Informational, not a control | shown for information, never a finding |

Work through the findings by setting a row's **status** — *Asked the
accountant*, *Filing was right*, *Filing was wrong*, *We are wrong*,
*Understood, no action* — and writing what the accountant said in **Note**.
The answer and the note survive a re-run: re-running updates the figures only.
A row that no longer appears on either side is kept and marked *No longer
compared* rather than deleted.

The comparison's own state follows its rows — *Everything agrees*, *To
review*, *Being worked through*, *Every difference answered* — and cannot be
set by hand. When you have reviewed the whole comparison, click **Sign off**;
*Withdraw sign-off* removes it. A re-run does not remove a sign-off.

## Statement account mapping {#account-mapping}

The statutory statements read balances by **account code**, using the codes
of the standard chart of accounts. A chart taken over from another system often
uses its own analytical codes — `461001` for a long-term bank loan where the
Slovak balance sheet expects `461100` — and such an account lands on no row.

*Accounting → Configuration → CZ/SK Localization → Statement account mapping*
(accounting administrators) lets you keep your chart and say under which code
an account is reported:

| Field | Meaning |
|---|---|
| Account | your account |
| Balance side | *Any balance*, or *Debit balance only* / *Credit balance only* — e.g. a bank account reported as a short-term bank loan only when it is overdrawn |
| Reported code | the code the statement reads it as, e.g. `461200`; a plain code, no spaces or operators |

A side-dependent mapping applies only to balance-sheet (as-of) balances; in
the profit and loss the account keeps its own code. An account can have either
one *Any balance* mapping or debit and/or credit mappings, not both. The
mapping applies to the preview, the XML and the drill-down alike.

## Limitations {#limitations}

- The IČO check proves the number is well formed, not that it exists; checking
  against the register is done by other modules.
- *VAT period declared* is not checked against the statutory time limits.
- VAT deferral entries go to the first miscellaneous journal of the company;
  the journal cannot be chosen. A company with none gets an error on posting.
- The readiness panel says what the company's master data and taxes lack. It
  does not promise that the export will pass: the checks on the statement's
  rows and the schema validation come only at export.
