---
title: CZ/SK Statutory Payments
summary: Recognise payroll, tax and insurance payments on bank statements, mark their type and period, and book them to the right account.
verified: 19.0.1.0.0
---

## What it is for {#purpose}

Most bank lines have a document behind them: an invoice, a bill, an expense.
Some never do. Net wages, social and health insurance, wage-tax advances, VAT,
income tax, road tax, the bank's fees and the transaction tax it withholds are
paid on the strength of a payroll run or a tax return, not of an invoice.

When the payroll and the returns are produced in Odoo, their journal entries
create the liabilities and these payments settle them. When they are produced
elsewhere (the accountant's payroll software, a return filed by hand), the
bank line is the only trace of them in Odoo. Left in the suspense account, the
ledger understates the company's costs and liabilities all year, and every
figure built on it, from the profit-and-loss statement to a tax forecast, is
wrong by exactly those payments.

This module recognises them, marks each with its **type** and the **period**
it belongs to, and books it to the right account.

It depends on Odoo's `account` and on
[CZ/SK Payment Symbols](module:l10n_cssk_payment_symbols) only, so it works on
Community and Enterprise alike and needs no reconciliation widget. The rules
for each country come in a separate module:
[SK Statutory Payments](module:l10n_sk_statutory_payment).

## How it works {#how}

**Payment types** say what a payment is: *Net wages*, *Social insurance*,
*Health insurance*, *Wage tax advances*, *Withholding tax*, *VAT*, *Income
tax*, *Road tax*, *Other taxes and charges*, *Penalties and default interest*,
*Bank fees*; country modules add their own. Each type books to the company's
first account whose code starts with its prefix (the Czech and Slovak charts
share their classes: 331, 336, 341, 342, 343, 345, 538, 545, 568), unless an
account is set for the company on the type.

**Recognition rules** say how to tell. A rule can look at:

| Condition | Example |
|---|---|
| the counterparty IBAN | the tax office's account prefix that names the tax |
| the constant symbol | `3118` social insurance, `0038` wages |
| the variable or specific symbol | `999` for the bank's transaction tax |
| the label and the payee's name | *Dôvera zdravotná poisťovňa* |
| no counterparty account | the bank's own fees |
| the payee is an employee | the employee's bank account (Employees app) |

Every condition a rule sets must hold; the rules are tried in order and the
first that matches wins. A rule also says where the payment states its period
(a symbol and a pattern: a month, a quarter or the year). When it does not
state one, the type decides: payroll and insurance belong to the month before
the payment, VAT to no guess at all.

Recognition runs when a statement line is created, whatever created it (a
bank file, a bank connection, a manual line), and on demand. Installing the
module classifies the lines already in the database; it books nothing.
When what the rules read arrives later (the payment symbols or the
counterparty account that a bank feed fills in on a line an earlier feed
imported without them), an unreconciled line is recognised again; a type set
by hand stays, and nothing is booked by that.

## Using it {#use}

**Accounting → Accounting → Transactions → Statutory payments** lists the
recognised lines, grouped by type, with the period and whether they are
booked. The filters *To book* and *Unmatched, no type* are the two lists
worth going through each month.

- **Recognise statutory payments** (action menu): runs the rules again on the
  selected lines. A type you chose by hand is never overwritten.
- **Book statutory payments** (action menu): moves each selected line from
  the suspense account to its type's account and writes the type and period
  on the journal item. A line the lock date protects, or whose type has no
  account, is skipped and reported; nothing is half-booked. Odoo's own
  *Undo reconciliation* takes it back.
- To change a line's type, edit it in the list. A period that was only the
  old type's guess is replaced by the new type's; a period read from the
  payment's symbols stays.

When the account is reconcilable and exactly one open item of the **same
partner** and the same amount waits on it (the payroll entry's liability to
that insurer, say), the booking reconciles them. An amount alone is never
treated as an identity.

## Coverage check {#coverage}

**Accounting → Reporting → Statutory payment coverage** answers whether the
ledger is complete enough to trust, for a company and a range of months
(this year up to the last full month by default):

- how many of the range's bank lines are matched, as a share and as counts:
  *Unmatched*, *Not booked* (recognised but still on the suspense account)
  and *Outgoing, no type* (where a missing payroll or tax payment would
  hide). Each count opens its lines;
- a table of the statutory payments by type and by the month they belong
  to (the October insurance paid on 8 November is October's), each cell
  showing the amount and whether it is booked.

Types marked *Expected every month* (net wages, social and health
insurance, wage-tax advances) are reported **missing** in a month without a
payment, from the first month the company paid one (looking back a year
before the range), once the month after it has ended. A company without
employees therefore sees no gaps, and the month just finished shows *not due
yet* rather than missing. VAT is not expected every month: it may be
quarterly, or a refund.

## Settings {#settings}

**Accounting → Settings → Bank & Cash → Book statutory payments on import**:
lines recognised by a rule marked *Book automatically* are booked as soon as
they are imported. Off by default. Rules that recognise a payment only by a
name or a generic word never book by themselves, whatever this setting says.

The types and rules are under **Accounting → Configuration → Statutory
payments**. The rules a country module ships are statutory data and an update
rewrites them: add your own rules rather than editing those.
