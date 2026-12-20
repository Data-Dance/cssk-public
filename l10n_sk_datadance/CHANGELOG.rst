=========
Changelog
=========

All notable changes to **l10n_sk_datadance** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Changed
~~~~~~~

- **Two modules were renamed to English**, and the suite follows them:
  ``l10n_sk_zavierka`` is now ``l10n_sk_fiscal_year_closing`` (the settings
  toggle is now ``module_l10n_sk_fiscal_year_closing``), and
  ``l10n_sk_inventarizacia`` is now ``l10n_sk_inventory_verification``.

[18.0.1.1.2] — 2026-11-26
-------------------------

Fixed
~~~~~

- **A test failed wherever the Method A repository was not on the addons
  path.** A switch for a module of another repository may be absent; the
  allowance names such modules and is itself checked. Ported from 19.0.
- **Two tests still asserted a proprietary bundle.** The bundle is AGPL-3;
  the rule they stood for is restated as on 19.0: no hard dependency on a
  module that cannot be published.

[18.0.1.1.1] — 2026-11-26
-------------------------

Fixed
~~~~~

- **The cross-check buttons are shown on Slovak filings only**, and their
  actions refuse another country's filing. The three forms are shared with
  the Czech suite; in a database with a Slovak and a Czech company the
  buttons were on the Czech filings too and compared them with the Slovak
  row map.
- A test of the KV ↔ priznanie comparison read the statement types from the
  form version, where they no longer are, and could not run.

Changed
~~~~~~~

- **Two modules were renamed to English**, and the suite follows them:
  ``l10n_sk_zavierka`` is now ``l10n_sk_fiscal_year_closing`` (the settings
  toggle is now ``module_l10n_sk_fiscal_year_closing``), and
  ``l10n_sk_inventarizacia`` is now ``l10n_sk_inventory_verification``.

[19.0.1.0.0] — 2026-07-04
-------------------------

Added
~~~~~

- Baseline: one-click Slovak statutory localization meta-module. Installs the statutory core in one step — KV DPH, Súhrnný výkaz, DPH priznanie, Súvaha + VZS, DPPO, SK invoice, VIES, saldokonto + zápočet, and dohadné (accruals).
- Optional workflow pieces (FX sync, deferrals, guarantor-liability check, dual depreciation, Method A, advance invoices) selectable in Settings → Accounting → Slovak localization.
