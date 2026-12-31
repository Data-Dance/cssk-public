=========
Changelog
=========

All notable changes to **edi_base_peppol** are documented here.
Versioning follows the Odoo manifest (``17.0.x.y.z``); format follows Keep a Changelog.

[17.0.1.0.1] — 2026-12-17
-------------------------

Fixed
~~~~~

- The module failed to import on a current 17.0 (``cannot import name
  'SUPPORTED_FILE_TYPES'``): core moved the constant from
  ``account_edi_ubl_cii`` to ``account`` during 2026. It is taken from either.

[17.0.1.0.0] — 2026-12-09
-------------------------

Port to 17.0 (from 19.0.1.10.0)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- **Send & Print**: 17.0's wizard has checkboxes, not sending methods, so the
  e-invoice is a "Send as e-invoice (Peppol)" checkbox, ticked when an
  invoice routes to Peppol. It replaces the email for those invoices unless
  the user ticks the email as well where every selected invoice is an
  e-invoice; an invoice already queued or sent is not sent again.
- ``invoice_sending_method`` is declared in full with 18.0's definition
  (company-dependent ``manual``/``email``) plus ``edi_peppol``, since 17.0
  core has no such field. ``peppol_eas`` gains ``0245``, which 17.0 core
  lacks.
- Format and builder from 17.0's ``ubl_cii_format`` and argument-less
  ``_get_edi_builder()`` (``res.partner._peppol_edi_format`` and friends) in
  place of 18.0's ``invoice_edi_format`` / ``_get_ubl_cii_formats_info``.
- The Slovak-mandate exemption test reads the tax category from
  ``_get_tax_unece_codes``, which is what the 17.0 export writes. Note that
  17.0 calls every domestic 0 % tax ``E``; a reverse-charge tax is recognised
  by its flag first.
- Attachments are embedded with plain lxml (no ``dict_to_xml``); access
  checks are ``check_access_rights`` + ``check_access_rule``; inbound import
  passes the attachment recordset to ``_extend_with_attachments``. The
  ``_inbound_dispatch_may_commit`` override is absent, as on 18.0: 17.0's
  importer does not commit mid-decode.
- Not ported: ``edi_base_peppol_account_peppol``.

[Unreleased]
------------

Added (19.0.1.10.0)
~~~~~~~~~~~~~~~~~~~

- **A received bill announces that it came through Peppol.** The intake
  creates the bill under the context key ``incoming_check_channel``, which
  ``account_invoice_incoming_check`` reads to mark the bill *To Check*. Not a
  dependency: without that module the key is ignored.

Fixed (19.0.1.9.0)
~~~~~~~~~~~~~~~~~~

- **An invoice reset to draft or cancelled while its e-invoice was queued was
  still sent.** The send queue took the file generated at posting, so the
  customer received an invoice the books no longer had; edited and posted
  again, the version from before the edit, because posting again found the
  old message in flight and left it alone. Reset to Draft and Cancel (and
  deleting a posted invoice) now withdraw an e-invoice that has not left —
  the message becomes *Cancelled*, the invoice says so — and posting again
  generates and sends a fresh one.
- **An invoice whose e-invoice the access point had taken could be reset or
  cancelled in Odoo alone.** Peppol has no recall; with the message *Sent* or
  *Done* in production the invoice now stays posted and the user is pointed
  to a credit note. A failed transmission (*Error*) and a sandbox one hold
  nothing back.
- The sender checks once more, with the row locked, that the invoice is still
  posted, and cancels the e-invoice instead of sending it if not (edi_base
  ``_edi_send_blocked_reason``).

Added
~~~~~

- **Attachments travel in the e-invoice** (19.0.1.8.0). Files added in Send &
  Print, and whatever a module adds to every sent invoice through
  ``account.move.send._get_invoice_extra_attachments``, are embedded in the
  Peppol UBL as ``cac:AdditionalDocumentReference`` (BG-24), on every path:
  Send & Print, the *Send via Peppol* button and sending on posting. Until
  now the UBL carried none, and files added in the wizard were dropped
  without a word. Only the types Peppol BIS 3 allows are embedded (PDF, PNG,
  JPEG, CSV, XLSX, ODS); the rest are named in the chatter line. The
  invoice's own PDF is deliberately not embedded: the UBL is the invoice. A
  document over the transport's size limit is refused with a clear message
  before it reaches the access point (10 MB unless the provider module
  states its own).

Changed
~~~~~~~

- **Peppol transport is shown only when there is a choice** (19.0.1.7.2). With
  a single Peppol transport installed the setting changes nothing — its own
  help said so — yet it sat among the company's Peppol settings as if it had
  to be decided.

Fixed
~~~~~

- **The Peppol status badge and the "sent via Peppol" chatter line were
  English on a Slovak or Czech invoice.** The badge read the raw selection
  list of the EDI message state, which holds the source labels, instead of
  the translated ones. The chatter line put an untranslated ``Invoice`` /
  ``CreditNote`` into a translated sentence; it is now one sentence per
  document kind, since the Slovak and Czech participle agrees with the noun
  (faktúra odoslaná, dobropis odoslaný).

- The Peppol *purchase journal* picker in Settings listed every journal of
  every company: Odoo drops a string domain when it copies a field into a
  related one.

- **The 19.0.1.4.0 upgrade could not run on a Method A database.** Its
  post-migrate set the new company settings through ``company.write()``, and
  core's ``res.company.write()`` calls ``_set_category_defaults()``, which
  ``stock_account`` overrides to write an ``ir.default`` for
  ``product.category.property_valuation``. An upgrade builds the registry one
  module at a time, and this one loads after ``stock_account`` but before
  ``stock_account_method_a`` — the module that adds ``perpetual`` to that
  selection — so the write raised *Invalid value for
  product.category.property_valuation: perpetual* and rolled the whole upgrade
  back. Retrying re-ran the same migration and failed the same way, so no
  module on such a database could be upgraded at all. The three company
  columns are now set in SQL, which never reaches that hook. Found on a
  customer database, and verified both ways on a scratch 19.0 database with
  Method A installed and a ``perpetual`` company: the ORM version reproduces
  the failure, this version upgrades cleanly and writes the same values.
  There is no automated test — an Odoo migration runs outside the test
  framework, and the failure needs a real partial registry.
- A ``peppol.purchase_journal_id`` parameter holding a non-ASCII digit passed
  ``str.isdigit()`` and then raised in ``int()``, aborting the upgrade.

- **An inbound document was dropped when another supplier had used the same
  number** (cssk-public#8). The duplicate check keyed on the UBL ``cbc:ID``
  alone, which is the sender's invoice number: a second supplier's invoice
  2026001 was taken for the first one's, skipped, and still acknowledged, so
  it was gone from the mailbox with no copy kept. The key is now the number
  together with the document kind, the sender's endpoint and the receiver's
  endpoint, so a re-delivery of the same document is still recognised and
  acknowledged once.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **The Peppol badge and chatter translation fix (2026-11-11), not yet on
  18.0.** 18.0's ``_compute_peppol_status`` still reads the raw ``selection``
  list, and ``_peppol_emit`` still passes an English ``doc_kind`` into
  ``"%(kind)s sent via Peppol"``. Port both, together with the two new
  catalogue entries per language.

[19.0.1.7.1] — 2026-10-27
-------------------------

Fixed
~~~~~

- Slovak translation: *company* is *spoločnosť* throughout, as in Odoo's own
  Slovak; half the strings said *firma*, so the Settings block "Peppol BIS3
  (táto firma)" sat next to fields about *spoločnosť*. The Slovak user guide
  follows.

[19.0.1.7.0] — 2026-10-27
-------------------------

Changed
~~~~~~~

- **Exempt supplies are left out of the Slovak mandate.** § 85o ods. 2
  requires no e-invoice for a supply exempt under § 28 to 43 and 47. Under the
  *Slovak mandate* scope, an invoice whose every line's taxes are exempt (UBL
  category E) or outside VAT (O) now goes as a PDF; it used to go to Peppol.
  One taxable line, or a line with no tax, keeps the invoice in. A domestic reverse
  charge (§ 69 ods. 12) is taxable and stays in, though it is 0 % too. A
  contact's own *Invoice sending* still wins.

[19.0.1.6.0] — 2026-10-27
-------------------------

Changed
~~~~~~~

- **Peppol Transport moved here** from ``edi_epostak_peppol`` (*Settings →
  EDI*, Peppol block), so it exists whichever transports are installed.
  With several installed it must be set: none chosen routes every invoice to
  **blocked** with the reason, instead of letting module load order decide.
  An upgrade pins the transport of the last Peppol document sent, so a
  database that was sending keeps sending.

Fixed
~~~~~

- **Slovak mandate: a sole trader is a business.** § 85o ods. 3 covers every
  taxable person established in Slovakia, VAT-registered or not; a contact
  that is not a company and has no VAT number but has an IČO or DIČ was
  treated as a consumer and got the PDF. A company without a VAT number is
  not a VAT payer, so the mandate does not route its invoices.
- **A delivered invoice is not sent again.** Once its Peppol message is
  *Done* in production, sending again is refused (a correction is a credit
  note). A document sent again goes through the transport and in the mode
  (test or production) in force now; the message kept those of its first
  attempt, so a document once tried in a sandbox could never reach
  production.
- **A failed automatic send is reported on the invoice**: a chatter line with
  the errors and a *Peppol e-invoice not sent* activity. It was only in the
  server log.
- The Invoice Response lacked the mandatory
  ``cac:PartyLegalEntity/cbc:RegistrationName`` of the sender and the
  receiver (Peppol BIS Invoice Response 3, tir111-007/-009).

Added
~~~~~

- Czech translation of the user interface (``i18n/cs.po``); the Slovak one is complete again.

[19.0.1.5.2] — 2026-10-27
-------------------------

Fixed
~~~~~

- **An accountant without EDI Manager rights could not post an invoice routed
  to Peppol while *Auto-send* was on**: posting stopped with an access error
  on the EDI message. The *Send via Peppol* button and the *Peppol Response…*
  wizard failed the same way for an *EDI User*. The EDI message is now recorded
  on the user's behalf, after checking that the user may edit the invoice
  itself (an EDI Manager: read it); nothing else about the invoice is done
  with raised rights.

[19.0.1.5.1] — 2026-10-01
-------------------------

Added
~~~~~

- **Slovak translation, 101/101 terms** (``i18n/sk.po`` + ``.pot``, the module's
  first catalogue). Verified by loading it into a database and reading the
  strings back in ``sk_SK`` — field labels, help, both selection sets and the
  view text — not only by the exporter's own count, which was green while three
  groups were still English.

Changed
~~~~~~~

- **Renamed the company switch to "Allow e-invoicing via Peppol"** and said in
  the form what it means. "Send e-invoices via Peppol" read like the routing
  decision, which it is not, and competed for meaning with the per-contact
  ``Invoice sending`` field that actually makes that decision — it was taken for
  a duplicate of it. The field now states that it is a permission: on, the
  company MAY e-invoice; which documents do is per contact, and for contacts
  with no preference by ``Peppol scope``. Off, nothing of this company's goes
  out through Peppol whatever a contact says, and each invoice shows why on its
  Peppol badge. Also spelled out that **receiving vendor bills is unaffected** —
  the switch is outbound only, which was not obvious from either the label or
  the help.

[19.0.1.5.0] — 2026-10-01
-------------------------

Added
~~~~~

- **The e-invoice is a delivery channel on the contact.** Odoo's *Invoice
  sending* (``invoice_sending_method``, Accounting tab, now visible outside debug
  mode) gains *by e-invoice (Peppol)*, keyed ``edi_peppol`` so it is never
  confused with Odoo's own ``account_peppol``. An explicit choice on the contact
  wins: e-invoice routes to Peppol even outside the company's scope, any other
  method gives the PDF. With nothing chosen, the company's scope decides. A
  Slovak business inside the mandate that is set to another method shows a
  warning on the contact.
- **Send & Print** offers the e-invoice, checked by default instead of email
  when the invoice routes to Peppol, and sends through the installed EDI
  provider. If ``account_peppol`` is installed too, its method is dropped from
  the defaults: one invoice, one access point.

[19.0.1.4.0] — 2026-09-29
-------------------------

Changed
~~~~~~~

- **Peppol is per company.** Sending is enabled per company, and so are
  auto-send and the purchase journal for inbound bills (they were
  database-wide parameters). One database can hold a company that must send
  e-invoices and one that must not.
- **Every customer document says how it goes out:** Peppol e-invoice, PDF, or
  "Peppol, but blocked", with the reason, on the invoice. Under the company
  scope *Slovak mandate* only a domestic document to a business or public body
  (a company, or a partner with a VAT number) is an e-invoice; consumers, Czech
  and other foreign customers get the PDF, and a Slovak business without a
  Peppol address is *blocked* and noted in the chatter when auto-send is on.
  The scope *any customer with a Peppol address* is the former behaviour.

Upgrade note
~~~~~~~~~~~~

- The migration enables sending for every company whose partner has a Peppol
  address, keeps the former scope, copies the auto-send flag to every company
  and gives the configured purchase journal to its company: nothing changes
  until a company is switched to the Slovak mandate.

[19.0.1.3.0] — 2026-08-22
-------------------------

- **Fix: export through the partner's Peppol builder, not always the generic
  one.** ``_peppol_generate_ubl`` hard-coded ``account.edi.xml.ubl_bis3``, so a
  national BIS3 subclass registered by an l10n module never ran on the Peppol
  send path. For Slovakia that silently dropped ``l10n_sk_ubl_bis3``'s
  *variabilný symbol* → ``cbc:PaymentID`` (BT-83) mapping — the field the
  receiving bank reconciles on — from every invoice put on the network. The new
  ``account.move._peppol_builder`` resolves the builder from the customer's
  ``invoice_edi_format``, constrained to formats core marks ``on_peppol`` so a
  partner set to a non-Peppol format (Factur-X, …) cannot have that document
  handed to a Peppol transport, and falls back to ``ubl_bis3``.

  The fallback tests ``builder is None``, **not** truthiness: a builder is an
  ``AbstractModel`` whose recordset is empty and therefore falsy, so the
  natural-looking ``_get_edi_builder(fmt) or ubl_bis3`` silently discards every
  national builder. The first cut of this fix had exactly that bug and only a
  live send exposed it — ``cbc:PaymentID`` carried the raw invoice number
  instead of the VS. Regression-covered in ``tests/test_peppol_builder.py``.

  *Live-validated* 2026-08-22 against the ePošťák sandbox: the SK builder is
  selected and BT-83 carries ``202600002`` for invoice ``INV/2026/00002``.

[19.0.1.2.0] — 2026-08-03
-------------------------

- **Add: outbound Peppol Invoice Response** (buyer rejects/disputes a received
  vendor bill). A "Peppol Response…" button on Peppol-received vendor bills
  opens a wizard (response code ``RE``/``UQ``/``CA``/``AP``/… + coded reasons +
  free-text note); ``account.move._peppol_build_invoice_response`` renders the
  UBL ``ApplicationResponse`` (``invoice_response:3``) — sender = us (buyer),
  receiver = supplier, ``DocumentReference/ID`` = the supplier's invoice id —
  and ``_peppol_emit_invoice_response`` dispatches it via the provider hook and
  records ``account.move.peppol_ir_sent_status``. New ``edi.peppol.clarification``
  code list (``OPStatusReason`` / ``OPStatusAction``) mirrors Odoo core for
  interop. *Live-validated*: eXite accepted the built response.

[19.0.1.1.0] — 2026-08-03
-------------------------

- **Add: inbound Peppol Invoice Response.** An ``ApplicationResponse`` is now
  sub-classified by CustomizationID into ``MLR`` vs ``InvoiceResponse``; a
  received Invoice Response is matched to the sent customer invoice and its
  business decision recorded on ``account.move.peppol_ir_status`` /
  ``peppol_ir_reason`` (+ chatter + badge). Status-reason parsing added.

[19.0.1.0.0] — 2026-08-03
-------------------------

- Initial extraction of the **provider-neutral** Peppol BIS Billing 3.0 stack
  out of ``edi_editel_peppol`` so any transport provider (Editel eXite, GRiT
  Orion, …) can reuse it. Carries:

  - ``doc_family='peppol'`` registration; UBL classification (Invoice /
    CreditNote / ApplicationResponse) and envelope parsing on ``edi.message``;
    the inbound seams (dedup on ``cbc:ID``, ``doc_family`` stamping,
    commit-tolerant dispatch).
  - Outbound BIS3 invoice generation (``account.edi.xml.ubl_bis3``) with two
    transport hooks a provider implements — ``account.move._peppol_provider``
    (provider key) and ``_peppol_send`` (enqueue via the provider connector) —
    plus the "Send via Peppol" button, opt-in auto-send, and the derived
    ``peppol_status`` badge (read via ``sudo`` so viewing an invoice needs no
    EDI rights).
  - Inbound: UBL Invoice/CreditNote → **draft vendor bill** (core UBL decoder),
    and **MLR** (ApplicationResponse) → ``peppol_response`` on the sent
    document + chatter.
  - Provider-agnostic inbound dispatch keyed on ``doc_family='peppol'``.
  - The **Peppol Messages** tab (EDI-user gated) and a neutral Settings block.

  Config parameters are ``peppol.auto_send`` / ``peppol.purchase_journal_id``.
