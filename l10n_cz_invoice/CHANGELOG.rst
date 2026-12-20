=========
Changelog
=========

All notable changes to **l10n_cz_invoice** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[18.0.1.1.0] — 2026-11-26
-------------------------

Added
~~~~~

- **Cash payment limit** (zákon č. 254/2004 Sb., § 4). A cash payment, the
  payment wizard and a cash statement line warn when the cash paid between
  the company and one partner on one calendar day, in one direction, exceeds
  270 000 Kč. The sum runs over the day, not over the document (§ 4
  odst. 4), with foreign currency at the rate of the day (odst. 3). It warns
  and does not block, since § 3 odst. 2 exempts payments the system cannot
  recognise.

[18.0.1.0.2] — 2026-11-02
-------------------------

Fixed
~~~~~

- Printing an invoice failed: the customer DIČ block read ``l10n_cssk_dic``,
  a field 18.0 no longer has. The block is gone rather than renamed - in Czech
  usage DIČ *is* the VAT number, which core already prints under the "DIČ"
  label - so the number is printed once, as on 19.0.

[18.0.1.0.1] — 2026-09-17
-------------------------

Fixed
~~~~~

- **``l10n_cssk_payment_symbols`` is now a declared dependency.** The module
  reads and writes the VS/KS/SS fields (``l10n_cssk_variable_symbol`` and
  siblings) but only received them transitively, through
  ``l10n_cssk_core``, which depended on the symbols module solely because
  the fields used to live there. Declaring it directly lets that legacy
  dependency be dropped from core without breaking this module.

[19.0.1.0.0] — 2026-07-04
-------------------------

Added
~~~~~

- Czech statutory invoice content on top of core + ``l10n_cz``: customer DIČ (from
  ``l10n_cssk_core``), payment symbols (variabilní / konstantní / specifický symbol).
- Auto-detected statutory phrases: domestic reverse charge (§92a), intra-Community supply (§64),
  export (§66), plus a free-text manual note.
- cs_CZ jsonb translations (i18n sweep, 2026-06-30).
