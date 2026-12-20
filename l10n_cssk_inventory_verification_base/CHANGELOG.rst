=========
Changelog
=========

All notable changes to **l10n_cssk_inventory_verification_base** are documented here.
Versioning follows the Odoo manifest (``18.0.x.y.z``); format follows Keep a
Changelog. The ``19.0.x.y.z`` sections below are the 19.0 series' history,
kept verbatim: this branch reached 1.0.0 by one port rather than by those
releases, and the entries are what the port brought over.

[Unreleased]
------------

[18.0.1.0.0] — 2026-11-26
-------------------------

Added
~~~~~

- **The module on 18.0**, from 19.0.1.0.0, unchanged: the settlement lines
  of an inventory difference, the check that they explain the whole
  difference of a count sheet, the draft journal entry dated in the period
  verified, its deletion or reversal when the record is reopened, and the
  refusal to post such an entry into a locked period. The lock-date helpers
  it calls (``_get_violated_lock_dates``, ``_format_lock_dates``) and
  ``reversal_move_ids`` are the same on 18.0.

Differences from 19.0
~~~~~~~~~~~~~~~~~~~~~

- **A reversal swaps the sides.** 19.0 core keeps storno accounting for a
  Slovak company, so the reversal of a posted difference there has the
  same sides with negative amounts; 18.0 core reverses a journal entry by
  swapping debit and credit. The module calls core's reversal on both.

[19.0.1.0.0] — 2026-11-24
-------------------------

Added
~~~~~

- Initial release: the settlement lines of an inventory difference, the check
  that they explain the whole difference of a count sheet, the draft journal
  entry dated in the period verified, and its deletion or reversal when the
  record is reopened. Shared by ``l10n_sk_inventory_verification`` and
  ``l10n_cz_inventory_verification``.
- Journal entries of inventory differences refuse to be posted into a locked
  period instead of being moved past the lock date.
