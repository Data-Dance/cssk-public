=========
Changelog
=========

All notable changes to **l10n_cz_vat_return_sale_purchase** are documented here.
Versioning follows the Odoo manifest (``18.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[18.0.1.0.0] — 2026-12-10
-------------------------

Added
~~~~~

- A purchase order that a sold service raises with its subcontractor
  (``sale_purchase``) is self-assessed as a received service when the
  subcontractor is a VAT-registered business in another member state.
