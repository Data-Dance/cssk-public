=========
Changelog
=========

All notable changes to **l10n_cz_fiscal_year_closing** are documented here.
Versioning follows the Odoo manifest (``18.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Changed
~~~~~~~

- **Renamed from ``l10n_cz_zavierka``**, as on 19.0 (2026-09-30). *Závierka*
  is Slovak (the Czech word is *závěrka*), and the technical name is now
  English like most of the repository. No migration is shipped, because the
  module was not yet installed in production. A development database that
  had it installed keeps an orphaned ``l10n_cz_zavierka`` row. Install
  ``l10n_cz_fiscal_year_closing`` there.

[18.0.2.0.0] — 2026-11-26
-------------------------

From 19.0.2.0.0. Nothing differs from 19.0: the vendored OCA engine
(``account_fiscal_year_closing`` 18.0.1.0.0) has the same hooks and view
ids, and the Slovak twin already uses it on this series.

Added
~~~~~

- **A closing template for the Czech chart** on the OCA
  ``account_fiscal_year_closing`` engine: class 5 and 6 to 710, classes 0–4
  and 710 to 702, and the opening through 701 (ČÚS 002 body 2.2.2, 2.2.3
  and 2.1.2). Receivables and payables are carried per partner.
- **The result is opened on 431**, against 701: ČÚS 002 bod 2.1.3 puts the
  profit or loss on an account of group 43 when the books are opened. A
  plain reversal of the closing would reopen it on 710.
- **702 carries a counter-entry for every closed account**, where the engine
  would post one netted line (zero on a complete balance sheet).
- **Before closing the year**: the closing form lists draft entries,
  numbering gaps, balances on 431, 395 and 261, draft payslips, unposted
  depreciation and an unfiled VAT return for the last period, for companies
  whose fiscal country is the Czech Republic.
- *Closing Type* on the journal entry form is shown on journal entries only;
  the engine showed it on every invoice and bill.

Changed
~~~~~~~

- **The module now depends on ``account_fiscal_year_closing``** and installs
  itself when that module and ``l10n_cz`` are both installed. Upgrading an
  installation that had only the retyped accounts installs the engine.

[18.0.1.0.0]
------------

Added
~~~~~

- Baseline: Make the Czech year-end closing postable: retype 701/702/710
  from off_balance, which Odoo refuses to mix with any other account in one
  entry.
