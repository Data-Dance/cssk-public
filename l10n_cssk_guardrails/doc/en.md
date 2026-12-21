---
title: CZ/SK Statutory Guardrails
summary: Finds the documents, partners and settings that would make a Slovak or Czech VAT filing, or the books, come out wrong, before the filing does, and says which record and why.
verified: 19.0.1.7.0
---

## What it is for {#purpose}

A fault in master data or in a document usually shows up only when a filing
comes out wrong, or comes out empty. By then the invoice is posted and sent,
and nothing says which record caused it. Typical cases:

- the EC sales list is empty although dozens of intra-EU invoices exist;
- the VAT return computes zeros because the taxes carry no tax tags;
- after the upgrade to Odoo 19 an EU business customer is charged domestic VAT.

This module checks the source instead of the result. It does not depend on
any of our filing modules: it reads Odoo's own data (taxes, tax tags, fiscal
positions, partners, invoices), so it works in any Slovak or Czech database,
whichever localization it runs.

## How to use it {#use}

1. **Accounting › Statutory checks › Run checks.** Pick the period (last month
   by default) and, if you like, only some rules.
2. The **Findings** list opens, grouped by rule. Each finding names the record
   (invoice, bill, contact, tax, fiscal position), says what is wrong and cites
   the statute. *Open the record* takes you to it.
3. Fix the record, or **Dismiss** the finding with a reason. A reason is
   required. It is kept with your name and the date, and shown in the
   finding's history.
4. Run the checks again whenever you like:
   - a dismissed finding stays dismissed as long as the data it judged stays
     the same, and **re-opens** if it changes, because you judged different
     data;
   - a finding whose record has been fixed becomes **Resolved**;
   - a finding that is still true but belongs to another period keeps its
     state; it is not shown as resolved just because you looked at a
     different month.

Each rule is either a **VAT** check or an **Accounting** check (**Category**
on the rule and on the finding). **Only** in **Run checks** runs one kind,
and the findings list filters and groups by it.

**Settings › Invoicing › Statutory checks:**

- **Statutory warnings on documents** shows the checks on the invoice or bill
  itself (see below). It is **off** by default, also after an update.
- **Supply of the previous month** is the number of first days of a month in
  which an invoice is questioned (see
  [the rule](#supply-date-mismatch)). The default is 5; 0 switches it off.
- **VIES confirmation valid for** is the number of days after which a VIES
  confirmation counts as not checked. The default is 365; 0 accepts any age.
- **Statutory check rules** lets you switch a rule off for this company.
  Rules are on by default for the countries they apply to. **On the banner**
  takes a rule off this company's invoices while keeping it in the sweep.

## On the invoice or bill {#banner}

With **Statutory warnings on documents** switched on, an invoice or bill shows
a warning above the form when one of the rules **qualified for the banner**
fires on it or on its partner. A rule qualifies only once its findings were
checked on real data and fewer than 5 % were false alarms. As measured on
2026-11-30 (Data Dance's own data, 2023–2026) these are:

- Domestic VAT charged to an EU business;
- VAT number prefix does not match the country;
- VAT number not confirmed in VIES (warnings only: when no VIES check runs in
  the database at all, or a confirmation is merely old, it stays in the
  sweep);
- EU partner without a country.

On 2026-12-01 the owner put these on the banner as well, from the accountant's
list of her most common errors, before any measurement on real data (take one
off with **On the banner** if it is noisy for you):

- Invoice paid as soon as it is posted;
- Invoice line without a tax;
- Tax differs from the one Odoo proposes;
- with [module:l10n_cssk_guardrails_purchase](module:l10n_cssk_guardrails_purchase):
  Billed quantity not received, and Billed price differs from the purchase
  order.

Since 2026-12-19, also by the owner's decision and not measured: Taxable supply
date does not fit the other dates. Since 2026-12-21, on the same terms: Bill
booked in a later month than its supply.

The other rules stay in the period sweep. The document is checked again each
time it is saved, posted or reset to draft, for that document and its partner
only. The findings list is updated at the same moment.

**Dismiss with a reason** in the warning dismisses those findings exactly as
in the findings list: the reason, your name and the date are kept, and the
finding **re-opens** when the document changes. A finding about the partner
(VIES, VAT prefix, country) belongs to the partner, so dismissing it takes it
off every document of that partner. **Findings** lists everything ever found
on the document and its partner, dismissed and resolved included.

### What to check {#what-to-check}

Each finding in the warning lists **What to check**: the steps that lead to
the cause, most likely first. They follow one principle: Odoo is always right.
The tax on an invoice line is what the contact, the product and the fiscal
position make Odoo choose, so an unexpected tax means a wrong setting there,
or a wrong expectation (a customer whose VAT number VIES does not confirm
does get domestic VAT, and that saved you a fine). **Do not overwrite the tax
on the line by hand.** Correct the setting, then have Odoo recompute the
document: **Reset to Draft**, clear the customer and select it again (Odoo
then chooses the fiscal position anew), click **Update Taxes and Accounts**,
save and confirm. The same steps are shown on the finding, and the first one
on the filing readiness panels.

The accounting checks follow the same principle: an invoice that shows as paid
at once, a payment left beside the invoice, a bill that does not match its
purchase order all come from a setting (the account on the contact, the
reconciliation model, the receipt or the product's control policy). The steps
send you there, and then to recompute the document.

## The rules {#rules}

Each rule says what it deliberately leaves alone, because a check that fires
on correct documents gets ignored.

### Domestic VAT charged to an EU business {#sale-domestic-vat-eu}

A sale to a customer quoting a VAT number of another member state carries
domestic VAT. Goods dispatched there are exempt
([§ 43 zákona o DPH](law:sk/2004/222#paragraf-43) /
[§ 64 zákona o DPH](law:cz/2004/235)), and a B2B service is taxed where the
customer is (SK § 15 ods. 1, CZ § 9 odst. 1).

Not reported:

- goods delivered to a domestic address;
- a customer quoting a domestic VAT number;
- a document under a fiscal position with a foreign VAT number (OSS or a
  foreign registration);
- a customer without a VAT number;
- a customer whose VAT number VIES answered invalid on or before the
  document date: the exemption cannot be applied, so the domestic VAT is
  right, and "VAT number not confirmed in VIES" reports the number. A number
  never checked in VIES is still reported.

A service whose place of supply stays domestic under a special rule
(immovable property, admission to events, short-term hire) cannot be told
from the data; dismiss it with that reason.

When the document's delivery address is in the home country but the customer
is not, the finding also names that address and the fiscal position the
document got. Odoo takes the fiscal position from the delivery address, not
from the customer, so a delivery contact filed at home (a branch, a site
where a service is provided) makes the document domestic while the
customer's own record looks right. If the customer has no fixed
establishment there, correct that address or the document's fiscal position.

### Intra-EU 0 % goods without a valid VAT number {#sale-eu-goods-no-vat-id}

Since 1 January 2020 the customer's VAT identification in another member state
is a material condition of the exemption (Directive 2018/1910, the "Quick
Fixes"). The rule reports a 0 % supply of **goods** to another member state
where the customer has:

- no VAT number;
- a non-EU number;
- a number of the state the goods leave from;
- a number that fails the check-digit test;
- a number VIES answered invalid.

It covers goods only: a B2B service to another member state is not an exempt
supply. Exports to third countries are left alone. A number that was simply
never checked in VIES is reported by the VIES rule below.

### VAT number prefix does not match the country {#partner-vat-prefix}

A trading partner's VAT prefix names another state than its country. Greece is
**EL**, never GR. **XI** (Northern Ireland) goes only with the country United
Kingdom. A partner in another member state whose VAT number has no prefix is
reported too. Unprefixed numbers of domestic partners are left alone, since a
Slovak DIČ is often kept there. So is a partner outside the EU quoting an EU
number: a company registered for VAT in that state.

### VAT number not confirmed in VIES {#partner-vies}

An EU customer or supplier the company traded with in the period, whose VAT
number VIES answered invalid, never checked, or last confirmed longer ago than
the company allows. With [module:l10n_cssk_vies](module:l10n_cssk_vies) the
dated log of checks is used, the check nearest before the period end. Without
it, only Odoo's own yes/no VIES flag is available, and when no VIES check runs
at all the finding says so as information.

### EU partner without a country {#partner-eu-no-country}

A trading partner with an EU VAT number and no country. Filings list partners
by member state, and no fiscal position matches a partner without a country.

### EU supplier's bill without self-assessed VAT {#purchase-eu-no-self-assessment}

A bill from a supplier with a VAT number of another member state whose lines
carry no tax at all (SK § 69 ods. 2, 3 a 6; CZ § 108 odst. 2 a 3).

Some such purchases are rightly not self-assessed: passenger transport is
taxed where it takes place (SK § 16 ods. 4, CZ § 10a), and a hotel, fuel, a
motorway vignette or a conference abroad carry the supplier's own VAT. Book
those lines with a **0 % purchase tax** for supplies outside the scope of
domestic VAT (in Odoo's Czech chart "0% NA"), and the rule leaves them alone,
as it does an exempt import or the Czech middle person's acquisition in
triangular trade. Booked with no tax at all they look exactly like a
forgotten self-assessment; dismiss them with that reason. On real data 3 of 7
findings were such purchases, which is why the rule stays in the period
sweep.

### Tax without tax tags {#tax-no-tags}

A tax used in the period whose repartition lines carry no tax tag. The rule
reports a tax with no tag on invoices, on credit notes, or on both. Odoo's tax
reports select journal items by tag, so such a tax is left out of the return.

A 0 % purchase tax without tags is left alone: purchases outside the scope of
VAT are legitimately not reported, and Odoo's Czech chart ships its
"0 % not subject" tax that way. After adding tags, the posted journal items
need retagging too.

### Fiscal positions in the wrong order {#fpos-order}

Odoo 19 applies the **first** automatic fiscal position that matches, by
sequence; Odoo 18 preferred one that requires a VAT number. Two kinds of
finding:

- a position that an earlier one always pre-empts. The worst case is an EU
  consumer position placed before the EU business one: every business then
  pays domestic VAT;
- an automatic EU position that maps sales to 0 % without requiring a VAT
  number, which gives the exemption to consumers too.

### Taxable supply date does not fit the other dates {#supply-date-mismatch}

The taxable supply date (*deň dodania* / *DUZP*) decides the VAT period of a
sale. The rule compares it with the other dates of customer invoices and
credit notes; with no date entered, the invoice date stands for it.

| What it finds | Level |
|---|---|
| Supply date in a later month than the invoice date. Typical for Czech companies: Odoo fills in today's date, also on an invoice entered later with an earlier date. | Warning |
| Supply date in an earlier month, and the invoice issued more than 15 days after the end of that month. | Warning |
| Delivery date in another month than the supply date. | Warning |
| Invoice dated in the first days of a month (5 by default, set in Settings), and nothing shows when the supply was made. | Warning; information once the invoice was sent |
| No supply date, and the accounting date in another month than the invoice date. | Warning |
| Supply of the previous month invoiced within those 15 days. This is ordinary; it is not reported at all when the delivery date confirms it. | Information |
| Delivery on another day of the same month: the VAT period is right, the date shown is not. | Information |

The delivery date is not compared on credit notes and on tax documents for
advances received, whose date is the day of the payment. Vendor bills are not
checked here (see [the check of their month](#bill-supply-other-month)), nor are documents with **VAT period declared** filled in. An order delivered in several parts carries the date of its first
delivery on every invoice, so a finding there may be wrong: dismiss it
with a reason. The rule works in the period sweep and on the readiness panels
of the VAT return and the control statement, and on the document banner.

**The first days of a month.** An invoice dated 3 December often bills what was
supplied in November. The check asks about it when the supply date is empty or
is the one Odoo filled in. To answer: enter the day of the supply if it was in
the previous month, or dismiss the finding with a reason if it was not. An
invoice with a delivery date, or with a supply date somebody chose, is not
questioned.

The warning appears when the invoice is **saved**. If you type a new invoice
and click *Confirm* straight away, you see it on the confirmed invoice, before
you send it.

## Accounting checks {#accounting}

From the accountant's list of her most common errors. They make the books
wrong rather than a VAT filing, except the two tax-line checks, which are
VAT checks and are listed on the VAT return and control statement panels.

### Receivable or payable account of the wrong type {#partner-account-type}

A contact the company traded with in the period, or the company's default for
contacts, has a receivable account that is not of the type **Receivable**, or
a payable account that is not of the type **Payable**. The drop-down on the
contact offers only the right type, but an import, or an account whose type
was changed later in the chart, gets through. Odoo 19 then refuses to save a
new invoice to the contact with a message that does not name the cause ("Any
journal item on a receivable account must have a due date and vice versa"),
and the documents posted before the change show as paid. An empty field is
left alone: the contact takes the company default. Period sweep only.

### Invoice paid as soon as it is posted {#invoice-no-receivable}

An invoice or bill with a non-zero total whose amount due is not on a
receivable or payable account, or which has no line with the amount due at
all. Odoo counts what is left to pay on those accounts only, so the document
is **Paid** once posted and never reaches the payment run or the follow-up.
It arises when the account's type is changed after posting, or from an
import. On the banner a draft is checked too.

### Invoice line without a tax {#line-no-tax}

A line of an invoice or bill with no tax at all, in a company that is a VAT
payer: it reaches no row of the VAT return or the control statement. "No tax
on the product, or a wrong one, means an invoice that does not reach the VAT
return, or reaches the wrong row." A supply genuinely outside the scope of VAT
(a flight ticket, a hotel or fuel abroad, a foreign supplier's own VAT), or an
exempt one, takes the **0 % tax** for it, not an empty tax field. Left alone:
lines of zero amount; a rounding difference booked as a line (no product, at
most half a cent per line plus two cents, as the AI bill extraction adds
one); a down payment or an advance deducted (a negative line without a
product); lines on a receivable or payable account (a set-off); and a bill
from a supplier the data marks as not a VAT payer (below). A company counts as a VAT payer when it has a VAT
number; with [module:l10n_sk_vat_registration](module:l10n_sk_vat_registration)
or [module:l10n_cz_vat_registration](module:l10n_cz_vat_registration) the
recorded registration and its date decide.

### Suppliers who are not VAT payers {#bill-vat-from-non-payer}

A sole trader below the registration threshold invoices without VAT: there is
nothing to deduct and nothing to report. With
[module:l10n_cssk_core](module:l10n_cssk_core) a fiscal position can be marked
**Partner not a VAT payer**; detected automatically, it then applies only to a
contact **without** a VAT number. The Slovak chart
([module:l10n_sk_vat_return](module:l10n_sk_vat_return)) ships one, "Domestic,
not a VAT payer", which maps every domestic purchase tax to **0 % NP**, a 0 %
tax with no grids, so the product's ordinary purchase tax gives the right
result on its own. A bill under that position, or from a supplier the state
register ([module:l10n_cssk_registry_verify](module:l10n_cssk_registry_verify))
found without a VAT registration, is not reported for lines without a tax. The
rules themselves never read a missing VAT number as "not a payer", since it
is just as often a number nobody typed in. The automatic position does: a
VAT payer without a VAT number on the contact gets it and loses the
deduction, so keep the numbers filled in (the register check fills them).

**VAT deducted from a supplier who is not a VAT payer** reports such a bill
when a line deducts VAT anyway: only the VAT a payer charged can be deducted
(SK § 49 ods. 1, § 51 ods. 1 písm. a) ZDPH; CZ § 72 odst. 1, § 73 odst. 1
ZDPH). Either the tax is wrong or the supplier has registered since.

### Bill from a VAT payer booked as from a non-payer {#bill-non-payer-fpos-vat-payer}

The opposite: a bill under the non-payer fiscal position from a supplier who
has a VAT number, or whom the register showed as registered (for a Czech
contact only the register counts: a Czech neplátce holds a DIČ too). The position was
set by hand, or the contact got its number later; the VAT on the bill is not
deducted.

### Tax differs from the one Odoo proposes {#line-tax-overridden}

A product line whose taxes are not the ones Odoo itself computes from the
product and the document's fiscal position (the computation behind **Update
Taxes and Accounts**). Either the setting is wrong and Odoo will keep
proposing the wrong tax, or the tax was overwritten by hand and Odoo was
right. Judged only where the product has a tax of its own for the document's
side: products without a purchase tax of their own would be noise. Lines
without a product, lines with no tax at all (the rule above reports them)
and down-payment lines are left alone. A posted document is compared with
what Odoo proposes today, so a fiscal position or product tax changed after
posting makes the older documents differ as well: that is the setting to
question, but it makes the sweep of an old period long. A tax that books and reports exactly like the proposed one (same rate, accounts, tax grids and statutory settings, differing only in name or in the service / goods scope, such as "23%" and "23% S") is not reported: the line is not wrong.

### Payment not matched with the invoice {#payment-unmatched}

A payment or bank statement line left, wholly or in part, on the receivable or
payable account (311 / 321) while the same partner has an open invoice or bill
it could be matched with: the partner ledger does not agree. Odoo 19's
automatic matching does this when a payment is not the full amount. Matching
part of an invoice is right, and the rest stays open on the invoice; leaving
the payment beside it is the error. Such a line without a partner is always
reported; a payment with nothing open to match (an advance) is not. Works
with Odoo's reconciliation and with OCA's. Period sweep only.

### Bill booked in a later month than its supply {#bill-supply-other-month}

A vendor bill or refund whose accounting date is in a later month than its
taxable supply date. With no supply date entered, the bill date stands for it.
The general ledger and the profit and loss go by the accounting date, so a
November service billed on 5 December shows as a December cost. At the end of
the year it is in the wrong year.

The check does not change the date, because it also decides the period of the
VAT deduction, unless the company is set to go by the taxable supply date.
What to do depends on when the bill came:

- **In time to deduct the VAT in the month of the supply:** set the accounting
  date to that month. The cost and the deduction are then both there.
- **Later:** set the accounting date to the month of the supply and fill in
  **VAT period declared** with the later period. Our VAT return and control
  statement follow that field; the tax reports of Odoo itself do not.
- **You do not accrue such amounts:** dismiss the finding with a reason.

Once the month of the supply is locked, the bill cannot be booked there. The
finding is then information only: the period sweep lists it and the bill shows
no warning. Bills on which every line has a service period are left alone,
because the cost is spread by that period, and so are tax documents for
advances paid.

### Vendor bills against the purchase order {#purchase}

[module:l10n_cssk_guardrails_purchase](module:l10n_cssk_guardrails_purchase)
installs itself with Purchase and Inventory and adds two checks on bills
created from a purchase order: more billed than received ("after matching the
purchase order with the bill, the quantity and the amounts do not reach the
bill: the goods have not been received"), and a unit price different from the
order's.

## Adapters for the filing engines {#adapters}

Some faults show only against the engine that produces the filing. An adapter
lists the documents that look in scope but are not included, with the reason:

- [module:l10n_cssk_guardrails_ec_summary](module:l10n_cssk_guardrails_ec_summary),
  for our EC sales list (installs itself with it);
- [module:l10n_cz_reports_guardrails](module:l10n_cz_reports_guardrails), for
  the Czech reports of Odoo Enterprise (souhrnné and kontrolní hlášení);
- [module:l10n_cssk_guardrails_3way_match](module:l10n_cssk_guardrails_3way_match),
  so that the purchase checks follow Odoo Enterprise's 3-way match.

## On the filing readiness panels {#filing-panels}

Each rule names the filings its fault makes wrong (**Filings** on the rule). The readiness panel of each of our filings lists, one line per rule, what those rules find in the filing's company and period, with the number of records concerned and a link to them:

| Rule | VAT return | Control statement | EC sales list |
|---|---|---|---|
| Domestic VAT charged to an EU business | yes | yes | |
| Intra-EU 0 % goods without a valid VAT number | yes | | yes |
| VAT number prefix does not match the country | | yes | yes |
| VAT number not confirmed in VIES | | | yes |
| EU partner without a country | yes | | yes |
| EU supplier's bill without self-assessed VAT | yes | yes | |
| Tax without tax tags | yes | | |
| Fiscal positions in the wrong order | yes | | yes |
| Invoice line without a tax | yes | yes | |
| Tax differs from the one Odoo proposes | yes | yes | |

The other accounting checks make the books wrong, not a filing, and no panel lists them. The results are live; dismissed findings, rules switched off for the company and *info* notes are left out. Every line is advisory: the export refuses nothing it accepted before. A small module per filing does the work and installs itself:

- [module:l10n_cssk_guardrails_vat_return](module:l10n_cssk_guardrails_vat_return), for the VAT return;
- [module:l10n_cssk_guardrails_kv_kh](module:l10n_cssk_guardrails_kv_kh), for the control statement (KV DPH / KH);
- [module:l10n_cssk_guardrails_ec_summary](module:l10n_cssk_guardrails_ec_summary), for the EC sales list, which also lists its two rules there.
