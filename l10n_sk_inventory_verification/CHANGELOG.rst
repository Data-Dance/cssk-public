=========
Changelog
=========

All notable changes to **l10n_sk_inventarizacia** are documented here.
Versioning follows the Odoo manifest (``18.0.x.y.z``); format follows Keep a
Changelog. The ``19.0.x.y.z`` sections below are the 19.0 series' history,
kept verbatim: this branch reached 1.2.0 by one port rather than by those
releases, and the entries are what the port brought over.

[Unreleased]
------------

[18.0.1.2.0] — 2026-11-26
-------------------------

From 18.0.1.0.0 to the state of 19.0.1.2.0 in one step; the sections
19.0.1.0.1 to 19.0.1.2.0 below say what came with it. In short:

Added
~~~~~

- **Inventarizačné rozdiely are booked** (19.0.1.2.0), on the new
  dependency ``l10n_cssk_inventory_verification_base``, which an upgrade
  installs.
- The súpis opens in a form, with print and refresh buttons, the seat on
  both printouts and the § 30 ods. 3 písm. d) label (19.0.1.1.0).
- Record rules per company (``security/inventory_rules.xml``).

Fixed
~~~~~

- The three súpis amounts are computed by three methods, so a typed účtovný
  stav saved with the items no longer leaves the skutočný stav at 0
  (19.0.1.1.2).

Upgrade
~~~~~~~

- The tables and columns of 18.0.1.0.0 keep their names, so nothing is
  moved. A post-migration recomputes the skutočný stav and the rozdiel of
  the existing súpisy: a fyzická inventúra saved under 18.0.1.0.0 with a
  typed účtovný stav had both empty (the defect 19.0.1.1.2 fixed), and an
  upgrade does not recompute a stored value by itself. 19.0 has no such
  migration. Checked on a database installed at 18.0.1.0.0 with an
  inventarizácia, two súpisy and their lines, then upgraded.

Differences from 19.0
~~~~~~~~~~~~~~~~~~~~~

- **Reopening reverses a posted entry by swapping the sides**, not by
  storno: see ``l10n_cssk_inventory_verification_base``.

[19.0.1.2.0] — 2026-11-24
-------------------------

Added
~~~~~

- **Inventarizačné rozdiely are booked.** A new tab settles the difference of
  each súpis — manko or schodok, úbytok do normy, prebytok, and the náhrada
  claimed from the liable person — and creates a draft journal entry dated the
  deň, ku ktorému bola inventúra vykonaná (§ 30 ods. 7). Accounts are proposed
  from the postupy účtovania: a cash schodok as a receivable 335 / 211
  (§ 11 ods. 1 písm. b)), stock 549 / 501 / 504 / 648, own production through
  61x, a newly found depreciated asset against 384. Both accounts stay
  editable.
- A súpis whose difference is settled elsewhere is marked as not booked here,
  with a reason; the entry is refused until every difference is either
  explained in full or so marked.
- Reopening the inventarizácia, or *Zrušiť zaúčtovanie rozdielov*, deletes a
  draft entry and reverses a posted one on the same day.
- The zápis prints the settlement: kind, debit and credit account, amount and
  the journal entry.
- *Účet* can be filled on a fyzická inventúra too; the proposal starts from
  it.

Changed
~~~~~~~

- Depends on the new ``l10n_cssk_inventory_verification_base``, which holds
  the booking logic shared with the Czech module.
- **Multi-company record rules.** An inventory verification, its count
  sheets and its differences are visible only in the companies the user is
  working in; until now they had no rule and showed across companies.
- **A locked period refuses the booking.** Odoo moves an entry dated in a
  locked period to the first open day when it is posted; for an inventory
  difference that is another accounting period. Creating, posting and
  reversing these entries stop with a message instead.

[19.0.1.1.2] — 2026-11-15
-------------------------

Fixed
~~~~~

- **A typed účtovný stav no longer zeroes the skutočný stav.** On a fyzická
  inventúra, an účtovný stav entered and saved together with the items left
  the skutočný stav and the rozdiel of the súpis at 0, on screen and on the
  printout. Súpisy saved that way show the right amounts once an item or the
  účtovný stav is saved again.

[19.0.1.1.1] — 2026-11-05
-------------------------

Fixed
~~~~~

- Czech catalogue: translated the strings that were still English.

[19.0.1.1.0] — 2026-10-27
-------------------------

Fixed
~~~~~

- **The items of a súpis could not be entered.** The súpisy were an
  inline-editable list, so the súpis form holding its položky never opened.
  Adding or clicking a súpis now opens it in its own window.
- **The inventúrny súpis could not be printed.** *Tlačiť inventúrne súpisy*
  at the top of the inventarizácia prints them.
- **The seat was missing on both printouts.** The súpis and the zápis now
  print the company's address next to its name (§ 30 ods. 2 písm. a) and
  ods. 3 písm. a) zákona 431/2002).
- The person on the zápis is *Zodpovedný za vykonanie inventarizácie*, as
  § 30 ods. 3 písm. d) words it (was *Zápis vyhotovil*).

Added
~~~~~

- **Načítať zostatok účtu** (in a súpis) and **Načítať účtovné stavy** (on the
  inventarizácia) re-read the ledger for a dokladová inventúra, picking up
  entries posted after the súpis was made. A fyzická inventúra's typed
  účtovný stav is left alone.

[19.0.1.0.2] — 2026-10-27
-------------------------

Fixed
~~~~~

- **Field help cited the wrong letters of § 30 ods. 2.** Miesto uloženia
  majetku is písm. d) (was f)), hmotne zodpovedná osoba písm. e) (was g)).
  The day of the inventory is § 29 ods. 2 (was ods. 1) and the physical /
  documentary inventory § 30 ods. 1 (was § 29 ods. 2).

[19.0.1.0.1] — 2026-09-13
-------------------------

Fixed
~~~~~

- Slovak catalogue completed. Terms already stated in Slovak in the source are
  deliberately left untranslated — the source IS the translation, per the
  hybrid convention for these modules — so an empty ``msgstr`` there is correct
  rather than missing.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.1.0.0] — 2026-08-05
-------------------------

Added
~~~~~

- ``l10n.sk.inventarizacia`` with the three § 30 ods. 2 dates, the § 30 ods. 3
  zápis fields (porovnanie, posúdenie reálnosti ocenenia, signature) and totals.
- ``l10n.sk.inventurny.supis`` — fyzická or dokladová, with miesto uloženia,
  hmotne zodpovedná osoba and the person who established the actual state.
- ``l10n.sk.inventurny.supis.line`` carrying množstvo, jednotka and cena
  separately, per § 30 ods. 2 písm. e).
- Dokladová inventúra reads the account's ledger balance as at the deň ku
  ktorému (posted entries only), so the comparison is computed.
- Closing is refused without a súpis, and without the § 30 ods. 2 písm. i)
  signature on each súpis.
- QWeb reports for both the inventúrny súpis and the inventarizačný zápis.
- 8 tests.
