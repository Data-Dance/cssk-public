=========
Changelog
=========

All notable changes to **account_bill_factoring** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[19.0.1.0.0] — 2026-12-22
-------------------------

Added
~~~~~

- **A vendor bill can be marked as factored** to a factoring company. Its
  recipient account is then chosen from the factoring company's accounts,
  while the supplier stays the bill's partner for the VAT and the payable.
- **A supplier can be factored by default** from a given date. New bills
  start from that default; each bill can be switched on or off, and changing
  the default never touches existing bills.
- **A factored bill cannot be confirmed** without a factoring company or with
  an account that is not the factoring company's, and its factoring is fixed
  until it is reset to draft. A bill paid to an account
  of somebody other than the supplier shows a warning.
- **Register Payment pays the factoring company** on a factored bill, and an
  outgoing payment may use a factoring company's account.
- Factored filter, group-by on the factoring company, and an optional column
  on the bill list.
- Slovak and Czech catalogues and user guide.
