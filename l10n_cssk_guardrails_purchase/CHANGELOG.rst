=========
Changelog
=========

All notable changes to **l10n_cssk_guardrails_purchase** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Changed
~~~~~~~

- Where Odoo Enterprise's 3-way match is installed, the two rules follow its
  verdict through the new ``l10n_cssk_guardrails_3way_match``, and this
  module's tests skip there.

[19.0.1.0.0] — 2026-12-01
-------------------------

Added
~~~~~

- Initial release, from the accountant's list of her most common errors.
  Two accounting rules for vendor bills created from a purchase order, on
  the bill's banner (once the company switches it on) and in the period
  sweep: ``BILL_QTY_NOT_RECEIVED`` (more billed than received on the order
  line, counted for the bill and the order line's earlier bills in the order
  line's unit, so the bill that goes over is reported) and
  ``BILL_PRICE_NOT_PO`` (net unit price differs from the order's beyond the
  currency's rounding, in the bill's unit; another currency is left alone).
  "What to check" steps in English, Slovak and Czech. No filing panel lists
  them. Installs itself with ``l10n_cssk_guardrails`` and ``purchase_stock``.
