=========
Changelog
=========

All notable changes to **sale_order_advance_invoice_payment_match** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.2.0] — 2026-11-28
-------------------------

Added
~~~~~

- Quotation-number tier: a transaction that quotes the quotation an advance
  was issued from ("per offer S00203") matches that advance. Several open
  advances of one quotation are narrowed to the one whose unpaid amount
  equals the transaction. Applied automatically only on an exact amount.
- Customer-and-amount tier, last: when the transaction already knows the
  customer and exactly one of their open advances has exactly this unpaid
  amount, it matches, unless the customer has any open invoice or other
  receivable (the advance clearing account aside). Applied automatically
  only on an exact amount.

Changed
~~~~~~~

- A document token now needs only one letter before its digits, so Odoo's
  own ``S00203`` quotation numbers are recognised.
- A transaction with no number in its text at all is no longer dismissed
  before the customer-and-amount tier has looked at it.

[19.0.1.1.0] — 2026-10-27
-------------------------

Added
~~~~~

- Slovak and Czech translations (the module had no catalogues).

[19.0.1.0.2] — 2026-10-27
-------------------------

Fixed
~~~~~

- **The scheduled matching reaches every open transaction.** It took the 200
  newest unreconciled transactions on every run, so once 200 of them could
  not be matched, nothing older was ever tried again. It now takes the
  transactions it has not seen yet first and walks the older ones in turn.

[19.0.1.0.1] — 2026-09-29
-------------------------

Fixed
~~~~~

- **A bank line without a partner never paid an advance.** Its partner was
  set after the suspense leg had been rewritten to the payment's account,
  and the resulting resync rebuilt the entry and tried to delete a posted
  line ("You can't delete a posted journal item"). The error was caught and
  only logged, so automatic and wizard matches silently did nothing - in
  exactly the usual case for a match by variable symbol. The partner is now
  set first.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.1.0.0] — 2026-07-14
-------------------------

Added
~~~~~

- Initial release. Matches incoming bank statement lines to open advance
  invoices by advance number, structured variable symbol (duck-typed
  ``variable_symbol`` field — ``l10n_cssk_payment_symbols`` or upstream
  odoo/odoo#275611) or loose digit runs (auto-applied only on an exact
  amount); ambiguity bails out. Applying registers a real payment to the
  advance clearing account, reconciles its outstanding leg with the
  statement suspense leg and links the offline transaction driving the
  advance statuses. Company settings: opt-in cron auto-matching and the
  tax-document mode on matched payments (manual / draft / create-and-post).
  Manual "Match Advance Invoice" wizard on bank statement lines.
