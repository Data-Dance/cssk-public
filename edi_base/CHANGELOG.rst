=========
Changelog
=========

All notable changes to **edi_base** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Fixed (19.0.1.13.1)
~~~~~~~~~~~~~~~~~~~

- **A document that only shares a duplicate's key is no longer acknowledged
  unstored.** The poll took any stored message matching the duplicate domain
  as the same document, skipped the new one and acknowledged it, so the
  provider never offered it again. A new seam, ``_inbound_is_same_document``,
  now decides. It returns True by default (a biztalk ``message_id`` names one
  interchange); a family whose key is only a document number overrides it.
  When it says no, the package is stored as a new message and acknowledged
  afterwards, like any other.

Added (19.0.1.13.0)
~~~~~~~~~~~~~~~~~~~

- **A customer's invoice exchange is chosen on the contact.** The new
  *Invoice Exchange* field (Accounting tab, on the company) says how that
  customer's invoices and credit notes travel: *EDI message only*,
  *E-invoice (Peppol) only*, *EDI message and e-invoice* for a customer who
  takes both during a transition, or *Invoiced by the customer
  (self-billing)*, where nothing is sent at all and Send & Print proposes
  the download only. Empty keeps what was: the order decides the EDI
  message and the company's Peppol settings the e-invoice. The field is read
  by ``edi_base_peppol`` (the route) and ``edi_base_sale`` (the EDI invoice
  message); on its own it changes only the self-billing default.
- ``account.move._edi_send_companions``, a hook the EDI send dialog calls
  once the EDI invoice message is emitted, for what goes out beside it.

Changed (19.0.1.12.1)
~~~~~~~~~~~~~~~~~~~~~

- The part of the poll that processes a message whose importer commits midway
  is a method of its own, ``_inbound_dispatch_committing``, so that a document
  family can process a stored message again the same way. No change in
  behaviour.

Added (19.0.1.12.0)
~~~~~~~~~~~~~~~~~~~

- **A provider mailbox can be shared with another system.** A provider
  module can let a company choose the document types to take
  (``edi.inbound.type``, hook ``edi.message._inbound_accepted_types``). A
  document of any other type, or of none we recognise, is not stored, not
  processed and not acknowledged, and is listed under *EDI → Left at
  Provider* (``edi.inbound.left``) while it waits in the mailbox. The type is
  looked at before the duplicate check, which acknowledges. With nothing
  chosen everything is taken, as before. ``edi_grit_base`` offers the choice;
  Editel eXite cannot, since fetching a document removes it there.

Changed (19.0.1.11.0)
~~~~~~~~~~~~~~~~~~~~~

- **The GLN moved to** ``edi_base_gs1``, which already held the rest of the
  EDIFACT party layer. ``edi_base`` no longer depends on ``account_add_gln``,
  no longer shows the GLN on every contact or searches contacts by it, and
  no longer reads the envelope's sender/receiver as a GLN: the envelope
  compute asks ``edi.message._edi_partner_from_envelope_id(identifier)``,
  which finds nobody here and the GLN contact in ``edi_base_gs1``. Peppol
  never read the GLN, so a Peppol-only database now shows the GLN where
  Odoo does, on delivery addresses only. ``account_add_gln`` itself stays
  installed everywhere: Odoo installs it with Accounting. Every EDIFACT
  provider already depends on ``edi_base_gs1``, so nothing changes there.
- *Override EDI auto-send* is placed at the end of the contact's *Misc*
  group instead of after the GLN, which ``edi_base`` no longer has.

Fixed (19.0.1.10.0)
~~~~~~~~~~~~~~~~~~~

- **The send cron could transmit a message cancelled after it was read.** It
  searched the queued messages and sent them without locking the rows, so a
  cancel in between still went out. Each message is now claimed first
  (``_edi_claim_for_send``): row locked, state read again, and the document
  it carries asked whether it may still go (``_edi_send_blocked_reason``, a
  hook for document families). A row someone else holds, or changed since
  the run read it, is skipped and looked at again on the next run.

Fixed
~~~~~

- ``_inbound_duplicate_domain``: the duplicate check on inbound packages is
  now a seam returning a domain, so a document family whose identifier is
  unique only per sender can widen it (cssk-public#8). The default is
  unchanged: provider, biztalk ``message_id`` and direction.

- **The send cron no longer lets a connector roll its run back** (cssk-
  public#6). ``_cron_send_queued`` passes ``edi_cron_send`` in the
  connector's context, so a connector that writes failures outside a job's
  transaction knows not to here, and in a real cron run it commits each
  message's outcome before the next send (``ir.cron._commit_progress``), so
  a run that dies late keeps what the provider already accepted.

[19.0.1.9.5] — 2026-11-27
-------------------------

Fixed
~~~~~

- **A credit note no longer names the customer's bank account as the
  supplier's.** ``account.move._edi_payment_bank`` took the document's own
  bank account first, and on a credit note that is the customer's account,
  the one a refund goes to; the provider INVOIC then carried the customer's
  IBAN and SWIFT in the supplier block. The document's own account is used
  only when it is an account of the company; otherwise the company's.

[19.0.1.9.4] — 2026-11-20
-------------------------

Added
~~~~~

- **A generated message that must not go out can be cancelled.** *Cancel* on
  an outbound message, and *Cancel (will not be sent)* in the list's Actions
  menu, move a message that was never transmitted to the new state
  *Cancelled*. Neither *Send* nor a bulk send picks it up afterwards. The
  reason is noted on the message and on the document it was generated for.
  A message the provider already took cannot be cancelled.
- Filters *Waiting to Send* (outbound, not yet sent) and *Cancelled* in the
  message list.
- ``_edi_supersede_unsent``: a provider module that generates a document
  again cancels the predecessors nobody sent (``draft`` / ``ready``).

[19.0.1.9.3] — 2026-11-09
-------------------------

Fixed
~~~~~

- a company record rule on EDI messages.

[19.0.1.9.2] — 2026-11-09
-------------------------

Security
~~~~~~~~

- The XML prettifier no longer resolves entities.

[19.0.1.9.1] — 2026-10-27
--------------------------

Added
~~~~~

- ``account.move._edi_payment_bank`` / ``_edi_iban``: the bank account an EDI
  invoice names (the invoice's own, else the company's first IBAN account) and
  its number as an IBAN — upper case, no spaces — or nothing when it is not one.
  Checked by the number itself, not by ``acc_type``, which says ``iban`` only
  when ``base_iban`` is installed.

[19.0.1.9.0] — 2026-10-27
-------------------------

Added
~~~~~

- ``account.move._edi_variable_symbol()``: the variable symbol an EDI
  message carries for an invoice — the ``l10n_cssk_payment_symbols`` symbol
  when installed, otherwise the digits of the payment reference, else of the
  number (the supplier's on a vendor bill), the last ten. Used by the
  provider INVOIC and REMADV templates.
- ``edi.message._edi_default_provider_mode(provider)``: the test/production
  mode a new message of a provider is stamped with, for a document generated
  again onto an existing message.
- Slovak and Czech translations of the user interface (``i18n/sk.po``, ``i18n/cs.po``).

Fixed
~~~~~

- **The send cron no longer retries a temporary failure every two minutes
  for ever.** It waits the provider's Retry-After, else a growing pause (2,
  4, 8 … minutes, at most an hour), and after five attempts puts the message
  in *Error* with the last reason; a rate limit (backpressure) does not
  count as an attempt. *Send Attempts* and *Retry Not Before* show on the
  message; queuing it again starts afresh.
- A permanent send failure in the cron left *Blocking Level* empty, so the
  list showed the error like a warning; it is now *Error*.
- On a database without ``queue_job`` a connector raising a retryable error
  with a Retry-After (ePošťák on HTTP 429) raised ``TypeError`` instead: the
  stand-in ``RetryableJobError`` took no ``seconds`` / ``ignore_retry``.
- Removed the ``(message_id, direction)`` entry in ``_sql_constraints``,
  which 19.0 never created and which would be wrong (a Peppol message_id is
  the sender's invoice number). No behaviour changes.

[19.0.1.8.0] — 2026-09-29
-------------------------

Changed
~~~~~~~

- **A message belongs to its company, and is sent and processed as it.** A new
  message without a company takes the company of the document it links to (not
  the user's current company). Outbound sends run with the connector in the
  message's company, and inbound processing and reprocessing run in the
  message's company, which a provider may have routed away from the polling
  company. So a connector can take credentials and the sender's identity from
  ``env.company`` in a database with several companies.
- An inbound stub a provider parks (state ``error`` at creation, e.g. a
  receiver it cannot route) is stored and acknowledged but not processed.

[19.0.1.7.1] — 2026-09-28
-------------------------

Fixed
~~~~~

- **EDI orders failed with** ``'res.partner' object has no attribute
  'product_edi_code_priority'``. 1.7.0 removed the field on the premise that
  nothing read it; ``_resolve_product`` did, on every inbound line. The
  lookup order is now fixed at the one every partner carried — the field's
  default, ``barcode__supplier_code__default_code``: barcode, then the
  sender's ``product.supplierinfo`` code, then ``default_code``. The 1.7.0
  note below that "no module in the family ever read it" was wrong; the
  column is gone either way, so there is nothing to migrate.

[19.0.1.7.0] — 2026-09-24
-------------------------

Changed
~~~~~~~

- **The inbound document creators left this module.**
  ``_create_vendor_bill_from_parsed``, ``_update_po_lines_from_parsed``,
  ``_create_standalone_picking`` and ``_update_picking_from_parsed`` — with
  the no-op hooks ``_hook_post_create_vendor_bill``,
  ``_hook_post_update_po_lines`` and ``_hook_post_update_picking`` — are now
  in ``edi_base_purchase``, where their only callers already were. The block
  was already referencing ``edi_base_purchase.activity_desadv_unmatched``,
  so it had assumed that layering for some time.
  ``_hook_post_create_sale_order`` moved to ``edi_base_sale``. Product
  resolution stays here: the purchase-side creators call it as well, and
  ``product`` arrives with ``account``.
- **The GS1 party layer left this module** for the new ``edi_base_gs1``:
  ``res.partner.edi_communication_partner_id``,
  ``res.partner.edi_desadv_sscc_mode``, ``stock.warehouse.edi_gln``,
  ``_edi_envelope_partner()`` and ``_edi_use_sscc_desadv()``.
- **Dropped the ``stock`` and ``uom_unece`` dependencies.** Both were used
  only by what moved. A Peppol-only install no longer pulls in the Inventory
  app, and the ePošťák chain now depends on nothing outside Odoo core.

Removed
~~~~~~~

- ``res.partner.product_edi_code_priority``. No module in the family ever
  read it. Odoo removes the ``ir.model.fields`` row and **drops the column**
  — verified on a test upgrade, where an earlier note here claiming the
  column survives turned out to be wrong. Nothing read the values, so
  nothing is lost, but this is what proves the hand-over below is not
  ceremonial: the same cleanup would have taken the three moved columns.

Migration
~~~~~~~~~

- ``migrations/19.0.1.7.0/pre-migrate.py`` hands the three moved field
  definitions to ``edi_base_gs1`` and schedules that module for install
  where ``edi_editel_base``, ``edi_grit_base`` or ``edi_base_purchase`` is
  present. **Upgrade with ``-u edi_base`` (or ``-u all``).**
- Tested on a database mirroring a customer's installed set (one partner
  with a communication endpoint, four with SSCC mode, one warehouse GLN):
  the migration reassigns the three definitions, ``edi_base_gs1`` installs
  in the same run, and all three values survive.
- **Upgrading only a provider module fails loudly, and that is fine.**
  ``-u edi_editel_base`` alone leaves this module's view in the database
  still referencing ``product_edi_code_priority``, which the new code no
  longer defines, so view validation raises and the whole registry load is
  rolled back. Nothing is written and no data is touched — the database is
  exactly as it was, and the fix is to run the upgrade properly.

[19.0.1.6.0] — 2026-08-28
-------------------------

- **Add ``edi.message._post_dispatch_trace()``**, called from ``_enqueue_send``
  — the single funnel every outbound dispatch goes through — so the business
  document gets a chatter line when the message is actually handed to the
  queue. Until now the only chatter came from the provider's
  ``_*_emit_invoic`` at *generation* time, so a document generated with
  auto-send off and dispatched later from the EDI message form left no trace
  on the invoice at all: the send was visible only on ``edi.message`` and
  ``queue.job``. ORDRSP and DESADV emit paths posted nothing whatsoever.

  *Found in production*: after regenerating an INVOIC, an invoice carried two
  "INVOIC sent via Editel EDI" chatter lines 90 seconds apart, for a document
  that had gone out exactly once. Reading the chatter, it was indistinguishable
  from a double send; only ``queue.job`` showed the truth.

- **Add ``edi.message._edi_related_documents()``** — the hook
  ``_post_dispatch_trace`` resolves its targets through. ``edi_base`` owns no
  document links (they live in ``edi_base_sale`` / ``edi_base_purchase``), so
  the default returns an empty list and each satellite appends its own anchor.

  Nothing in ``_post_dispatch_trace`` may raise: ``with_delay()`` has already
  created the ``queue.job`` row in the same transaction, so an escaping
  exception rolls the dispatch back and the document is silently never sent.
  The ``_edi_related_documents()`` call is therefore *inside* the guard, not
  outside it, and posts are deduplicated by ``(model, id)``.

[19.0.1.5.0] — 2026-08-22
-------------------------

- **Add ``edi.message._write_outside_job(vals)``** — persist a record write on
  a fresh cursor so it survives what queue_job does on a job failure. The
  obvious "record the outcome, then raise" pattern loses the write entirely:
  ``_runjob`` calls ``env.cr.rollback()`` on the RetryableJobError branch and
  re-raises to the http layer (which rolls back too) on FailedJobError, while
  ``_try_perform_job`` wraps ``perform()`` in ``_prevent_commit`` so the job
  cursor cannot be committed instead. The helper rolls back first — releasing
  the row locks a second cursor would otherwise deadlock against — then writes
  and commits separately, and never raises, since it is bookkeeping for a
  failure that is already propagating.

  *Verified against a real database in a non-test process*: the value written
  through the helper survived a subsequent ``cr.rollback()`` and was visible to
  a separate process, while an inline ``write()`` on the same record did not.
  Odoo forbids commit/rollback of a cursor taken inside a test, so the durable
  path cannot be covered by a ``TransactionCase`` — only the guard logic is.

[19.0.1.4.1] — 2026-08-06
-------------------------

- **Fix**: ``_get_effective_type`` returned the wrong dispatch type
  for COMDIS (and would do the same for APERAK) because it mapped
  ``doc_type_code`` through ``DOC_TYPE_MAP`` first — but the
  ``<document_type>`` in a COMDIS body refers to the *disputed*
  document (e.g. 380 = the invoice being disputed), not to what
  this message is. So every inbound COMDIS resolved to ``INVOIC``
  and the sale-side dispatcher skipped it (guard: ``etype not in
  ("ORDERS", "RECADV", "COMDIS")``). ``_process_comdis`` never
  ran, and ``edi_dispute_state`` on invoices was never set.
  Add ``META_MESSAGE_TYPES = {"COMDIS", "APERAK"}`` — for these,
  trust ``message_type`` verbatim and skip the DOC_TYPE_MAP
  override.

[19.0.1.4.0] — 2026-07-15
-------------------------

- **Add**: ``edi.message._inbound_dispatch_may_commit()`` hook (default
  ``False``) and a commit-tolerant branch in ``_poll_provider`` phase 2.
  Some document-family importers COMMIT the cursor mid-dispatch — notably
  Peppol UBL, where Odoo core ``account_document_import_mixin`` wraps the
  decode in ``rollbackable_transaction``, which commits. That released the
  wrapping ``cr.savepoint()`` and raised ``InvalidSavepointSpecification`` on
  RELEASE, poisoning the whole inbound-poll batch. Families that return
  ``True`` from the hook now persist the stub first, dispatch **without** a
  savepoint, and commit per message; a failure rolls back and marks the
  already-persisted stub ``error``. If the stub commit itself fails the
  interchange is left unacknowledged (re-fetched next poll) — no
  ack-without-persist data loss. **EDIFACT is unchanged** (hook stays
  ``False`` → original savepoint path). *Live-validated* against Editel eXite;
  code-reviewed.

[19.0.1.3.0] — 2026-07-08
-------------------------

- **Add**: ``edi.message.doc_family`` Selection (``_selection_doc_family``,
  default ``edifact``) — the *document standard* of a message, orthogonal to
  ``provider`` (= transport). Lets one provider mailbox carry several
  standards (e.g. Editel eXite carrying both EDIFACT and Peppol BIS3).
- **Add**: two overridable inbound-polling seams on ``edi.message`` so
  non-EDIFACT families can plug in without forking ``_poll_provider``:
  ``_dedup_key_for_inbound(connector, xml_content)`` (default = biztalk
  ``message_id``) and ``_inbound_stub_vals(provider, xml_content, pkg)``
  (default = the historical stub dict). Both defaults preserve existing
  Editel/GRiT behaviour exactly.

[19.0.1.2.1] — 2026-06-18
-------------------------

- **Change**: drop the dedicated *EDI auto-send overrides* notebook page.
  Provider modules now inject their Selection fields directly into the
  partner form's *misc* group right below the ``edi_auto_send_override``
  Boolean, gated by the same ``invisible="not edi_auto_send_override"``
  attribute. UI-only change — resolver logic, field names, and stored
  values are unchanged.

[19.0.1.2.0] — 2026-06-15
-------------------------

- **Add**: ``edi.message.customer_ref`` indexed Char — buyer's reference
  (sale-side) / vendor's reference (purchase-side). Lets a whole
  document conversation (ORDERS → ORDRSP → DESADV → INVOIC) be searched
  by the same counterparty reference. Shown in list view (optional),
  form view's *Provider correlation* group, and search view.
- **Add**: ``res.partner.edi_auto_send_override`` Boolean — when on,
  per-provider Selection fields (added by ``edi_editel_*``, ``edi_grit_*``)
  take precedence over the global ``ir.config_parameter`` auto-send flags
  for that commercial partner. New *EDI auto-send overrides* notebook
  page on the partner form, conditional on the Boolean.
- **Add**: ``res.partner._edi_resolve_auto_send(override_field_name, config_param)`` generic resolver. Reads the per-partner Selection
  override (``always`` / ``never`` / ``default``) and falls back to the
  global config parameter when off / ``default``.

[19.0.1.1.0] — 2026-06-05
-------------------------

- **Add**: ``res.partner.edi_communication_partner_id`` Many2one + cascading
  ``_edi_envelope_partner()`` helper. Lets multi-GLN customers (a wholesale chain, say)
  model a separate eXite mailbox-owning partner; outbound BizTalk
  envelope ``<to>/<from>`` resolves through it while body party blocks use
  the role-specific partner's own GLN. Cascade is driven by
  ``commercial_partner_id`` so the field need only be set on the legal entity.
- **Add**: ``res.partner.edi_desadv_sscc_mode`` Boolean flag, cascading.
  Opt-in per customer (or per commercial root) for SSCC-mode DESADV
  emission. The retail chains that require it consume this from the
  picking's emit helper.
- **Add**: edi.message bulk-send action (``Send (queue dispatch)`` on the
  list view) plus ``edi.message.send.wizard`` for the per-record /
  multi-record confirm dialog. Always-open wizard variant (no quick-queue
  fallback).
- **Add**: ``_backfill_partner_id_from_links()`` helper — resolves
  ``partner_id``, ``sale_order_id``, ``purchase_order_id`` from any linked
  business record (picking, invoice, payment) when they weren't set at
  parse/emit time.
- **Add**: Local-TZ helpers ``_edi_tz()``, ``_edi_combine_local_to_utc()``,
  ``_edi_now_local_split()``, ``_edi_dt_to_local_split()`` — used by all
  outbound emit helpers and the inbound ORDERS parser to stop UTC-
  mangling Slovak local times.
- **Add**: ``SENDABLE_STATES`` tuple + ``action_queue_send_selected()`` for
  the bulk-send wizard.
- **Fix**: ``_get_xml_content()`` falls back to cp1250 when strict UTF-8
  decode fails (some senders mis-declare cp1250 bytes as UTF-8).
- **Add**: ``UserError`` import (used by the bulk-send method).

[19.0.1.0.1] — 2026-06-05
-------------------------

- Manifest version bump (achulii) to force upgrade-time data reload.

[19.0.1.0.0] — initial
----------------------

- Initial EDI Base module: ``edi.message`` model, ``edi.connector.mixin``,
  provider-Selection field, partner GLN integration, security groups,
  views, and the abstract dispatch contract that all provider
  connectors implement.
