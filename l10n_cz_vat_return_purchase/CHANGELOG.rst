=========
Changelog
=========

All notable changes to **l10n_cz_vat_return_purchase** are documented here.
Versioning follows the Odoo manifest (``18.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[18.0.1.0.0] — 2026-12-10
-------------------------

Added
~~~~~

- A purchase order line from a VAT-registered business in another member state
  is self-assessed as a received service (``21% EU S`` / ``12% EU S``, ř. 5/6)
  for a service and as an acquisition of goods (``21% EU G`` / ``12% EU G``, ř.
  3/4) for goods, by the product's type. Lines created by a procurement
  (reordering rules, make to order, dropship) too.
