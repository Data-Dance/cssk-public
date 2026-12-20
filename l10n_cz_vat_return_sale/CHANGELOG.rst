=========
Changelog
=========

All notable changes to **l10n_cz_vat_return_sale** are documented here.
Versioning follows the Odoo manifest (``18.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[18.0.1.0.0] — 2026-12-10
-------------------------

Added
~~~~~

- A sales order line to a VAT-registered business in another member state takes
  ``0% EU S`` (ř. 21, souhrnné hlášení code 3) for a service and ``0% EU G``
  (ř. 20, code 0) for goods, by the product's type. The invoice made from the
  order keeps them. The same applies to a cost re-invoiced to the customer from
  a vendor bill or an expense.
