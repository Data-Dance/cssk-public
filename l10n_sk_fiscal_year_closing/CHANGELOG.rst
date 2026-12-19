=========
Changelog
=========

All notable changes to **l10n_sk_zavierka** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.3.0] — 2026-12-04
-------------------------

Fixed
~~~~~

- **The year-end closing journal has a Slovak name, *Ročná uzávierka*.** It
  was created with the English name only, so a Slovak user saw "Year-end
  closing". The chart template now carries the Slovak name, the journal
  made for a company that already had its chart gets it too, and the
  upgrade names the journal 19.0.1.2.0 created, unless someone renamed it.

[19.0.1.2.0] — 2026-12-03
-------------------------

Added
~~~~~

- **The closing gets a journal of its own, "Year-end closing" (UZAV).** The
  closing engine used to post into MISC, which also holds ordinary entries.
  The statutory statements leave the closing out by journal
  (*Year-end closing journals* in the CSSK settings), so a closing in MISC was
  counted in and emptied the year's own Súvaha. The journal is created with the
  chart, on install and on upgrade, and is added to the journals the statements
  leave out. A posted closing hands its journal over too, unless the journal
  also holds ordinary entries. The pre-close check warns when a closing is set
  to post into such a journal. A closing already posted into MISC is not moved.

Fixed
~~~~~

- **"Closing Type: None" no longer shows on invoices and bills.**
  ``account_fiscal_year_closing`` adds ``closing_type`` after the vendor bill
  reference, with no visibility rule of its own, so every customer invoice
  and vendor bill showed it. It is now shown on journal entries only, which
  is where closing moves live. The vendored OCA module stays unchanged.

Changed
~~~~~~~

- **Renamed from ``l10n_sk_zavierka``.** The technical name is now English,
  like most of the repository. No migration is shipped, because the module
  was not yet installed in production. A development database that had it
  installed keeps an orphaned ``l10n_sk_zavierka`` row. Install
  ``l10n_sk_fiscal_year_closing`` there.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **The closing_type visibility fix (2026-11-11), not yet on 18.0.** 18.0
  vendors the same OCA view, which adds ``closing_type`` after the first
  ``ref`` of the move form, and that is the vendor bill reference on 18.0 as
  well. Port ``views/account_move_views.xml`` (``invisible="move_type !=
  'entry'"``) and its manifest line.

- DISCHARGED 2026-09-30 by 6f9cc41 on branch 18.0-catch-up (reaches 18.0
  when that branch lands) — do not port this again.
  **The rename (2026-09-30), not yet on 18.0.** 18.0 still ships
  ``l10n_sk_zavierka``. Rename it together with the rest of the 2026-09-30
  batch (the fiscal-year closing, surcharges, annual tax settlement and
  inventory verification modules). Rename every reference too: dependent
  manifests, ``odoo.addons.*`` imports, the ``.pot`` file name and
  ``module_*`` settings toggles. The 19.0 commit is the checklist.

Carry-over to 20.0
~~~~~~~~~~~~~~~~~~

- DISCHARGED 2026-09-30 by 51a5085 on branch 20.0 — do not port this again.
  **The rename (2026-09-30), not yet on 20.0.** 20.0 still ships
  ``l10n_sk_zavierka``. Rename it together with the rest of the 2026-09-30
  batch (the fiscal-year closing, surcharges, annual tax settlement and
  inventory verification modules). Rename every reference too: dependent
  manifests, ``odoo.addons.*`` imports, the ``.pot`` file name and
  ``module_*`` settings toggles. The 19.0 commit is the checklist.

[19.0.1.1.0] — 2026-11-09
-------------------------

Added
~~~~~

- Advisory pre-close list on the closing form: draft entries, numbering gaps, balances on 431, 395 and 261, draft payslips, unposted depreciation, unfiled last VAT return.

[19.0.1.0.3] — 2026-11-05
-------------------------

Fixed
~~~~~

- Czech catalogue: translated the strings that were still English.

[19.0.1.0.2] — 2026-10-27
-------------------------

Fixed
~~~~~

- **The opening entry reopens the year's result on 431, not on 710.** The
  opening is built by reversing the closing entry, so the result the closing
  carried from 710 to 702 came back on 710 in the new year. It is now booked
  on 431000 *Výsledok hospodárenia v schvaľovaní*, as § 7 ods. 3 of opatrenie
  MF SR č. 23054/2002-92 requires (profit: 701 debit / 431 credit; loss:
  431 debit / 701 credit), and 710 no longer appears in the opening entry.
  An opening entry posted with an earlier version still has the result on
  710; move it to 431 with an entry on that opening date.

[19.0.1.0.1] — 2026-09-13
-------------------------

Fixed
~~~~~

- Slovak catalogue completed. Terms already stated in Slovak in the source are
  deliberately left untranslated — the source IS the translation, per the
  hybrid convention for these modules — so an empty ``msgstr`` there is correct
  rather than missing.

[19.0.1.0.0] — 2026-08-05
-------------------------

Added
~~~~~

- Slovak year-end closing template on the OCA ``account_fiscal_year_closing``
  engine: trieda 5/6 → **710**, triedy 0–4 and 710 → **702**, reopened via **701**.
- Retyping of 701/702/710 from ``off_balance`` to ``equity`` — Odoo refuses to mix
  off-balance accounts with ordinary ones, so the závierka could not be posted at
  all otherwise. Chart template for new companies, post-init hook for existing.
- ``_mapping_move_lines_get`` override mirroring every closed account onto 702
  instead of posting only the net, which on a balanced sheet is zero and would
  leave 702 out of the entry entirely.
- ``inverse_move_prepare`` override rerouting the opening counterpart from 702 to
  701; the engine's plain reversal would otherwise use 702 on both sides.
- 6 tests covering all three.

Gotcha worth carrying
~~~~~~~~~~~~~~~~~~~~~

Passing ``amount_currency=0`` on a move line that has no foreign currency makes
Odoo derive the balance *from* it and zero the line — silently unbalancing the
entry. Only set ``amount_currency`` when the source line actually has one.
