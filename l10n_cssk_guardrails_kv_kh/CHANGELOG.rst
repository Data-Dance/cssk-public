=========
Changelog
=========

All notable changes to **l10n_cssk_guardrails_kv_kh** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.0.1] — 2026-12-01
-------------------------

Changed
~~~~~~~

- Documentation: the control statement's panel now also lists two new rules of
  ``l10n_cssk_guardrails`` 19.0.1.4.0, an invoice line without a tax and a
  tax that differs from the one Odoo proposes (no code change: the panel
  reads the rules' ``filing_keys``).

[19.0.1.0.0] — 2026-12-01
-------------------------

Added
~~~~~

- Initial release. The control statement (KV DPH / KH)'s readiness panel lists, one advisory line per
  rule, the statutory checks' live results for its company and period, with
  the count of records and a link to them or to the period's findings.
  Dismissed findings and rules switched off for the company are left out;
  nothing shows on a submitted filing; the export refuses nothing new.
  Installs itself with ``l10n_cssk_guardrails`` and the filing's base.
