=========
Changelog
=========

All notable changes to **hr_expense_original_receipts** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.1.0] — 2026-12-20
-------------------------

Added
~~~~~

- *Print → Receipt List (XLSX)*: the selected expenses as a sheet, in the order
  of the PDF, with the vendor, the amount on the receipt, the exchange rate, the
  amounts in the company currency, VAT and the number of files.

[19.0.1.0.0] — 2026-12-20
-------------------------

Added
~~~~~

- *Print → Original Receipts* on expenses: every attachment of the selected
  expenses in one PDF, by expense date, each page headed with its expense. What
  cannot be printed, and every expense without a file, is listed on the first page.
