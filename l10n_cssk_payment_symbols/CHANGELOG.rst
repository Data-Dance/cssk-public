=========
Changelog
=========

All notable changes to **l10n_cssk_payment_symbols** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[19.0.1.6.2] — 2026-12-29
-------------------------

Fixed
~~~~~

- **With OCA ``account_payment_order`` installed, a vendor bill showed the
  variable symbol unlabelled, beside the payment reference, and no constant
  or specific symbol at all.** That module moves the bill's payment reference
  into a row of its own beside the reference type, and the symbols were
  placed right after the field, so inside that row, where a field gets no
  label. They are now placed after the row that holds the payment reference,
  whatever wraps it, and show as labelled rows of their own.

[19.0.1.6.1] — 2026-12-04
-------------------------

Fixed
~~~~~

- **The 19.0.1.6.0 upgrade no longer rewrites the symbol of a payment in an
  OCA payment order whose file has gone to the bank.** Only Enterprise batch
  payments were recognised as sent: a payment of an ``account_payment_order``
  order in *File Generated* or *File Uploaded* is still in process, so the
  upgrade could give it the new symbol after the bank had received the old
  one. Such payments are now left alone, as the entry below promised. A
  database already upgraded to 19.0.1.6.0 is not touched again.

[19.0.1.6.0] — 2026-12-03
-------------------------

Fixed
~~~~~

- **A vendor bill's variable symbol is now the one the supplier asked for.**
  It used to be the digits of ``ref``, the supplier's document number. On a
  client database that was almost never the symbol: ``ref`` held an order or
  document number (``ODV262652``, ``4700001579_NAK1064``), while the
  accountants typed the supplier's VS into ``payment_reference`` — the field
  core ``cs_CZ`` labels "Variabilní symbol". Every open bill disagreed, e.g.
  ``ODV262652`` → ``262652`` against a real ``2026118139``, and
  ``4700001579_NAK1064`` → ``0015791064``, two numbers glued together. The
  payment register copies the bill's symbol onto the payment and the
  bank-file builders prefer it over the memo, so a batch built with them
  would have carried the wrong VS on most supplier payments.

  The rule is now: ``payment_reference`` when it is a symbol (digits, at most
  ten, spaces tolerated); if it holds anything else — ``NEPLATIT …``, an RF
  reference, a 12-digit number — the bill has no VS; only when it is empty
  does ``ref`` count, and then again only if it is itself a symbol. Nothing
  is mined for digits any more: a blank symbol leaves the payment to its
  memo, a mined one sends a number nobody will match. The bill's own number
  in ``payment_reference`` counts as empty — automations that fill a blank
  ``payment_reference`` with the move's name are common, and our sequence
  is never the supplier's symbol.

  Customer documents are unchanged.

Migration
~~~~~~~~~

- ``post-migrate`` rewrites the stored symbol on vendor documents, and on
  outgoing payments that are still ``draft`` / ``in_process`` and not in a
  sent batch — in both cases only where the stored value is still exactly
  what the old rule produced, so a hand-typed symbol survives. Sent and paid
  payments keep what they were submitted with. Rehearsed on 18.0 against a
  copy of a client database: 1 431 of 1 453 vendor documents changed, with
  planted controls confirming that a manual bill symbol, a manual payment
  symbol and a payment in a sent batch are left alone. The old rule stored
  ``''`` rather than NULL for a ``ref`` without digits; the update treats the
  two alike, which a first version of the guard did not, and silently
  skipped exactly those bills.

[19.0.1.4.1] — 2026-10-27
-------------------------

Added
~~~~~

- Czech and Slovak catalogues, ported from 18.0, including the Czech relabel of
  core's Payment Reference.

[19.0.1.2.0] — 2026-09-02
-------------------------

Fixed
~~~~~

- **Core's ``payment_reference`` is relabelled, and the symbols now appear on
  customer invoices too.** Odoo's own cs_CZ catalogue renders
  ``payment_reference`` as "Variabilní symbol", so a Czech user saw a free-text
  field labelled as the variable symbol while the real one — digits-only and
  length-checked — sat beside it. Typing the VS into the wrong box produces a
  payment the recipient cannot match, and nothing warned.

  ``payment_reference`` appears twice in ``account.view_move_form`` and the
  module's unqualified spec silently took the first, so the symbols were placed
  only beside the vendor-bill copy and customer invoices — where a Czech VS
  matters most, being what the customer is asked to quote — had none. Both
  occurrences are now pinned by their ``@invisible`` condition, which is not a
  translated attribute and so is valid as a selector, and which fails loudly if
  core reorders them.

  Carried over from 18.0, where the work was done, with 19.0's own conditions:
  core dropped ``out_receipt`` from the vendor-bill branch between the versions,
  so 18.0's selectors would have matched nothing here.

[Unreleased]
------------

Added
~~~~~

- User guide in ``static/description/`` (English, Slovak and Czech; it
  documents the whole family, add-ons included), generated by
  ``tools/gen_module_docs.py`` from ``doc/<lang>.md``. The English page is
  also what the Apps screen shows for the module.

Fixed
~~~~~

- **Two open documents with one variable symbol and one amount: the first was
  taken** (cssk-public#7). Two sale journals can both issue a ``…00001``;
  when a bank line with that VS and no identified payer matched both, the
  matcher reconciled the lower id, though its own rule is to accept a single
  document only. Both now fit, so neither is chosen and the line waits for a
  person. A known payer, or an amount only one of them has, still decides
  it.

[19.0.1.5.1] — 2026-11-05
-------------------------

Fixed
~~~~~

- The Czech relabel of core's *Payment Reference* never loaded: Odoo merges a
  catalogue with the module's own template first, which dropped the entry's
  references to ``account``'s fields. It now lives in
  ``l10n_cssk_translation_override`` (*Reference platby*).
- Catalogues: the inherited model names and *Display Name* / *ID* were empty.

[19.0.1.5.0] — 2026-11-04
-------------------------

Added
~~~~~

- ``tools.end_to_end_id`` and ``tools.remittance_suffix``: the symbols as an
  outgoing payment carries them (``/VS…/SS…/KS…`` in the end-to-end
  identifier, ``/VS/…/KS/…/SS/…`` in the remittance information), shared by
  the Enterprise ISO 20022 bridge and the new OCA SEPA bridge so the two
  cannot drift apart.
- The SEPA section of the guide covers both bridges and describes the
  options as they are (it still described an EndToEndId holding the bare
  variable symbol).

[19.0.1.4.0] — 2026-10-08
-------------------------

Changed
~~~~~~~

- The exact variable-symbol lookup for bank statement lines
  (``_l10n_cssk_find_vs_counterpart_amls``) moved here from
  ``l10n_cssk_payment_symbols_ee``, so the Enterprise bridge and the new OCA
  bridge ``l10n_cssk_payment_symbols_oca`` share one comparison.

Fixed
~~~~~

- **The symbol lookup no longer takes another partner's document.** A variable
  symbol is unique per issuer only — two vendors can number their bills alike —
  yet a single open document with the symbol was matched whoever had paid.
  When the statement line already knows the payer (from the account number),
  a document of a different commercial partner is now skipped. Lines without a
  partner match as before.

[19.0.1.3.0] — 2026-09-29
-------------------------

Fixed
~~~~~

- **Symbols carried only in the CAMT reference were missed.** OCA's CAMT
  import puts ``Ustrd`` in the label and ``EndToEndId`` (or the structured
  reference) in ``ref``, and a SEPA payment from a Czech or Slovak bank often
  carries its symbols only there (``/VS53101/SS/KS``, Fio ``?/VS53155/SS/KS``)
  while the label is free text. The reference and the note are now read after
  the label. An all-zero symbol (``SS0``) counts as none.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.1.1.0] — 2026-07-18
-------------------------

Added
~~~~~

- VS/KS/SS fields on ``account.payment`` (``l10n_cssk_*``, editable,
  digits-validated) — prefilled by the Register Payment wizard from the paid
  document(s) when every covered document agrees on the symbol, left empty
  otherwise. Shown on the payment form.

[19.0.1.0.0] — 2026-07-14
-------------------------

Added
~~~~~

- Initial release. Canonical VS/KS/SS fields on ``account.move`` (moved here
  from ``l10n_cssk_core``) with digits-only validation (10/4/10), variable
  symbol capped at the last 10 digits, company policy for credit-note VS
  (own number — default — or the reversed invoice's symbol), company default
  constant symbol on customer documents.
- Optional company toggle **Payment Reference = Variable Symbol** — customer
  documents then carry the VS in ``payment_reference`` on posting.
- ``variable_symbol`` / ``constant_symbol`` / ``specific_symbol`` on bank
  statement lines, populated on create from explicit values, connector
  ``transaction_details`` (incl. the ``variable_code`` key of upstream
  odoo/odoo#275611) or ``VS:``-style label tokens; the VS is prefixed into
  ``payment_ref`` (never twice) so stock matching heuristics see it.
- Invoice symbols travel to the QR generation stack via the
  ``cssk_payment_symbols`` context key.
