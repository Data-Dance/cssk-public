=========
Changelog
=========

All notable changes to **l10n_cz_datadance** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[18.0.1.4.0] — 2026-11-26
-------------------------

Added
~~~~~

- **Inventarizace is part of the bundle**: ``l10n_cz_inventory_verification``
  is a dependency, as on 19.0, now that the module is on this series. An
  upgrade installs it.
- **A switch for the logbook and travel orders**, *Kniha jízd a cestovní
  příkazy* (``l10n_cz_vehicle_logbook``).

[18.0.1.3.0] — 2026-11-26
-------------------------

Added
~~~~~

- **A switch for the selected car**, *Vybraný osobní automobil*
  (``l10n_cz_vehicle_expense``), now that the module is on this series.

[18.0.1.2.0] — 2026-11-26
-------------------------

Added
~~~~~

- **Three more switches** in the settings, for Czech modules that could
  only be installed from the Apps list: *Účetní závěrka*
  (``l10n_cz_fiscal_year_closing``), *Vytěžování faktur (AI)*
  (``account_invoice_ai_extract``, delivered to subscribers) and *Daň
  vybíraná srážkou* (``l10n_cz_withholding``). 19.0 has five more, for
  modules that are not on this series. A test names the switches the
  bundle is expected to offer.

[18.0.1.1.0] — 2026-11-26
-------------------------

Added
~~~~~

- **Cross-checks before filing**, as the Slovak suite has them, with the
  Czech links taken from the forms themselves. *Porovnat s přiznáním* on a
  kontrolní hlášení compares its eight control rows (věta C) with ř. 1, 2,
  40, 41, 25, 10, 11 and 3 + 4 + 5 + 6 + 9 + 12 + 13 of the přiznání, within
  the 1 000 Kč the structure allows; on a souhrnné hlášení it compares codes
  0 + 1, 3 and 2 with ř. 20, 21 and 31. *Porovnat s účetnictvím* on a
  přiznání compares ř. 62 and ř. 46 with the tax lines booked on account 343
  and shows what moved on 343 with no tax behind it.
- For a quarterly přiznání the three monthly hlášení are added; if one is
  not computed the rows are informational, not differences.

- Ported from 19.0.1.3.0. This series' kontrolní hlášení rows have no
  third rate column, so the comparison sums the columns they have. And
  ``l10n_cz_ec_sales`` gives the EU sale taxes their kód plnění at its
  install only: in a company created later the souhrnné hlášení is empty
  until the taxes are given their code, and the SH comparison shows that.

[19.0.1.0.0] — 2026-07-04
-------------------------

Added
~~~~~

- One-click Czech statutory localization meta-installer: pulls in the statutory core in a single
  step — Kontrolní hlášení (DPHKH1), souhrnné hlášení (DPHSHV), přiznání k DPH (DPHDP3),
  Rozvaha + Výsledovka, DPPDP9, CZ invoice, VIES, saldokonto/zápočet (partner balances) and
  dohadné (accruals).
- Optional workflow pieces (dual depreciation, Method A, advance invoices) selectable in
  Settings → Accounting → Czech localization.
