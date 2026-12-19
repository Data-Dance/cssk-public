=========
Changelog
=========

All notable changes to **l10n_cssk_statutory_payment** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[19.0.1.0.0] — 2026-12-05
-------------------------

Added
~~~~~

- First release. Statutory payment types (net wages, social and health
  insurance, wage-tax advances, withholding tax, VAT, income tax, road tax,
  other taxes, penalties, bank fees) with a default account by code prefix
  and a per-company account; recognition rules on the counterparty IBAN, the
  payment symbols, the label, a missing counterparty account and "the payee
  is an employee"; type, period and rule on every bank statement line, set
  on creation and on demand; booking from the suspense account to the type's
  account, automatic on import when the company allows it and the rule says
  so; a *Statutory payments* list under Accounting → Transactions.
- Coverage check under Accounting → Reporting: the share of a range's bank
  lines that are matched, the unmatched, not booked and untyped outgoing
  lines, and the statutory payments by type and month with the months
  missing for types expected every month (net wages, insurance, wage-tax
  advances).
- A line is recognised again when what the rules read is filled in later
  (symbols, counterparty account, payee), as a bank feed does for lines an
  earlier feed imported without them; unreconciled lines only, a type set by
  hand stays, and nothing is booked by it.
