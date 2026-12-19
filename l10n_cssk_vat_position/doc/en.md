---
title: CZ/SK VAT Position
summary: The VAT of the open period before the return - posted so far, drafts, bills expected to arrive, the payment and its due date.
verified: 19.0.1.0.0
---

## What it is for {#purpose}

The VAT return is computed once the period is closed. Until then the
question "how much VAT will we pay on the 25th?" has no answer in Odoo,
and the answer matters: it is money that has to be on the bank account,
and a figure far from last month's usually means a document is missing or
wrong.

**Accounting → Reporting → VAT position** answers it for any month or
quarter, from the documents already in Odoo. It works with the
[VAT return framework](module:l10n_cssk_vat_return_base) and the
country's return ([SK](module:l10n_sk_vat_return),
[CZ](module:l10n_cz_vat_return)): the figures come from the return's own
form version and its own computation, so the position and the return
cannot disagree about what a row means, only about which documents exist
yet.

Nothing is booked and nothing is filed.

## What it shows {#shows}

It opens on the period whose return comes next: the previous month (or
quarter) while its return is not exported yet and still due, otherwise the
current one. Pick another period in the *Period* field.

| Figure | Meaning |
|---|---|
| Posted so far | VAT to pay (positive) or to refund (negative) on the posted documents of the period alone |
| With drafts | the same, with the draft invoices and bills of the period counted as they are |
| Expected bills | input VAT of the bills that arrive every period and have not arrived yet (see below) |
| Expected payment | *With drafts* less *Expected bills* |
| Excess deduction carried in | what the previous return carried forward to this period, which lowers the payment |
| Due date | the 25th day after the period, moved to the next working day when it falls on a weekend or a day of rest |
| Bank balance | the posted balance of the company's bank accounts today; a warning appears when the expected payment is higher |

Documents belong to a period by the same rule as on the return: a sale by
its taxable supply date, a bill by its deduction date where one is entered
and otherwise its accounting date. Drafts follow the same rule.

The tabs below:

- **Return rows**: every row of the form that has a value, posted, from
  drafts and together, with the tax and excess deduction rows in bold.
- **Expected bills**: suppliers with a bill in at least three of the last
  four periods and none in this one, posted or draft, with the last bill
  and the average VAT of their bills. Telecom, hosting, rent and leasing
  typically appear here until their bill is entered.
- **Deducted elsewhere**: bills booked in this period whose deduction date
  falls in a later one, and bills booked earlier deducted in this one.
- **Readiness**: what the company still lacks for the return, as the return
  itself shows it.

The *Drafts* button opens the draft documents counted, and *Open the
return* / *Create the return* go to the return of the period.

## Weekly digest {#digest}

Pick a Discuss channel in **Accounting → Settings → Taxes → VAT position
digest**. Every Monday morning the position of the open period is posted
there by OdooBot: the figures above, the due date, and what needs a person:

- the expected payment is higher than the bank balance;
- the return is not exported yet and is due within a week;
- regular suppliers whose bill for the period has not arrived;
- the company lacks data the return needs;
- how many drafts the figure counts.

*Post to the digest channel* on the screen posts the period shown at once.
Without a channel nothing is posted.

## Limits {#limits}

- The expected bills are an estimate: the average of the supplier's
  earlier bills, whatever this period's will say.
- Manual values entered on a return (corrections, carried amounts) are not
  read; only the excess deduction carried in from the previous return is.
- Once the return is exported or submitted the figures still follow the
  books, so they show what a correction would change.
