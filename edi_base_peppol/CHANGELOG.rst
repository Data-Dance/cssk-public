=========
Changelog
=========

All notable changes to **edi_base_peppol** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Fixed (19.0.1.17.1)
~~~~~~~~~~~~~~~~~~~

- **An invoice number issued again by its sender is no longer lost.** A
  supplier that deleted an invoice and issued its number again on a different
  one had the new document skipped as a duplicate and acknowledged, so it was
  stored nowhere and the provider never offered it again. A stored message
  with the same number, kind and parties now counts as a duplicate only when
  the provider offers the same document again (same provider document id) or
  the payload is the same in canonical XML (C14N), whatever its layout.
  Anything else is stored as a new message and imported. Odoo's own
  duplicate-bill warning then points at the earlier bill.

Added (19.0.1.17.0)
~~~~~~~~~~~~~~~~~~~

- **A received e-invoice completes the supplier's contact.** Odoo's import
  recognises an existing supplier (by VAT number, bank account, e-mail or
  name) and copies next to nothing onto it: the VAT number when missing, and
  the Peppol address only from the sender envelope that Odoo's own Peppol
  service supplies and no other transport does. A supplier entered by hand
  before its first e-invoice therefore kept an empty address, no IČO and no
  Peppol address although the document stated them, and one the import
  created got no IČO or Peppol address either. The empty fields are now
  filled in from the document: the address (only when the contact has none),
  country, IČO (``PartyLegalEntity/CompanyID``), Peppol address
  (``EndpointID``, unless another contact holds it), e-mail, phone and
  *Company*. Nothing filled in is changed, a note on the contact lists what
  was added, and a Peppol address the contact refuses is left out without
  costing the rest.

Added (19.0.1.16.0)
~~~~~~~~~~~~~~~~~~~

- **The contact's Invoice Exchange decides the route.** ``edi_base``'s new
  field is asked before the company's scope and the contact's invoice
  sending. *Invoiced by the customer (self-billing)*: nothing is sent, the
  invoice shows the new route **Not sent** with the reason, also where the
  customer is in the Slovak mandate (§ 72 ods. 6 of the VAT Act: the
  customer makes the invoice out, a document from us would be a second one).
  *EDI message only*: never an e-invoice; a Slovak business set so gets a
  warning on the contact, since an EDI message alone does not meet the
  mandate. *E-invoice (Peppol) only* and *EDI message and e-invoice*: on
  Peppol whatever the scope, and blocked, not quietly a PDF, without an
  address.
- **Send on an EDI order's invoice sends the e-invoice too.** There *Send*
  opens the EDI dialog, which emitted the EDI message alone, so a customer
  taking both got the e-invoice only where the company sends on posting. The
  dialog now calls ``_edi_send_companions`` and the e-invoice goes with it,
  unless one is already on its way or delivered.

Changed (19.0.1.15.0)
~~~~~~~~~~~~~~~~~~~~~

- **How an e-invoice ended is said on the invoice.** The outcome reached the
  EDI message only: with a delivery that failed, the message read *Error*
  while the invoice kept Odoo's *Sent* (set once the PDF is attached, as with
  Odoo's own Peppol) and its last chatter line still said "queued". When the
  outbound message becomes *Done* or *Error* the invoice's chatter now says
  so once — delivered to the customer's access point, or not delivered, with
  the provider's reason — and the **Peppol Status** badge is red for *Error*,
  green for *Done* and blue while the e-invoice is on its way. *Sent* keeps
  Odoo's meaning. The colour comes from the new untranslated
  ``peppol_status_state``, since the badge's text is the label in the user's
  language.

Changed (19.0.1.14.0)
~~~~~~~~~~~~~~~~~~~~~

- **The "Send via Peppol" button is gone; Send does it all.** It repeated what
  Odoo's *Send* dialog offers, without a way to add files. Posting with
  auto-send on works as before, and ``action_peppol_send`` stays for server
  actions and custom code.
- **The Send dialog no longer offers an e-invoice that has gone.** It kept the
  method ticked and skipped it without a word while the e-invoice was queued
  or sent. The method is now greyed out and gives the status; it comes back
  after an error, a withdrawal or a delivery in a test environment. A batch
  or scheduled send still skips such a document and does not e-mail it
  instead, and no longer reports an error for one already delivered.
- **Reset to Draft is hidden** where it would be refused, that is once the
  production network has the e-invoice.

Fixed (19.0.1.14.0)
~~~~~~~~~~~~~~~~~~~

- **An invoice sent to a test environment, reset and posted again could not be
  sent** until the test environment reported the first copy delivered. The
  reset now marks that copy *Cancelled*.

Fixed (19.0.1.13.0)
~~~~~~~~~~~~~~~~~~~

- **A received document could stay in** *Received* **with no bill and no
  explanation.** Two ways led there. A payload that is not a Peppol document,
  from a provider that carries nothing else, was stored and never processed;
  it now moves to *Error* and says what it is. An import interrupted by the
  end of its worker was never taken up again, because the next poll took the
  provider's copy for a duplicate; a poll at least 30 minutes later now
  resumes it, three times at most, then reports it. **After the upgrade the
  next poll does this for messages already stuck**: check the draft bills it
  creates against those entered by hand in the meantime.
- **A failed import was reported as** *Done*, with an empty draft bill. The
  message now moves to *Error* with Odoo's reason, and *Reprocess* fills in
  the same bill instead of creating another. A bill that has lines by then is
  left as it is.
- **The message had no partner although its bill had a supplier**, unless the
  contact carried exactly the sender's Peppol address. It now follows the
  bill's supplier, also when that is changed later. The upgrade fills it in on
  messages already received.

Added (19.0.1.13.0)
~~~~~~~~~~~~~~~~~~~

- **A bill created without a supplier is flagged**: a warning on the message
  that names the supplier as the document states it, and a to-do on the bill.
  Choosing the supplier clears the warning.

Added (19.0.1.12.0)
~~~~~~~~~~~~~~~~~~~

- The Peppol document types (invoice, credit note, invoice response, MLR)
  for the choice of documents to receive, see ``edi_base`` 19.0.1.12.0.

Changed (19.0.1.11.1)
~~~~~~~~~~~~~~~~~~~~~

- **Clearer labels for two settings.** *Peppol scope* read like a rule over
  every contact, while it only decides for contacts whose *Invoice sending*
  is empty (the contact's own choice always came first). It is now *Peppol
  for contacts with no invoice sending*, its options *Only domestic
  businesses and public bodies (Slovak mandate from 2027)* and *Anyone with
  a Peppol address*, and its help says that the contact comes first. *Peppol
  Purchase Journal* is now *Journal for received Peppol invoices*, and its
  help says the bills arrive there as drafts. Labels only: no behaviour
  changes. Slovak and Czech catalogues, user pages and the two Peppol task
  guides follow.

Changed (19.0.1.11.0)
~~~~~~~~~~~~~~~~~~~~~

- **The e-invoice carries the invoice's own PDF, first**, as Odoo's own
  Peppol export embeds it. It used to be left out on purpose (19.0.1.8.0),
  while the *Send* dialog still listed it, so the dialog promised a file that
  never travelled and the chatter said nothing of it. The linked PDF is
  used; on Send & Print the one just rendered; on the *Send via Peppol*
  button and on sending at posting, where none exists yet, one is printed
  with the report Send & Print would use and linked to the invoice once the
  e-invoice is stored (a send that fails leaves none behind). A copy of the
  PDF among the attachments is still embedded only once, and the chatter's
  *Attached:* line now names the PDF.

Fixed (19.0.1.11.0)
~~~~~~~~~~~~~~~~~~~

- **A contact with no e-invoice format lost the files added in Send &
  Print.** With nothing set on the contact, Send & Print resolved no format
  for the *e-invoice* method, showed no attachment list and passed none on.
  It now defaults to the Peppol format, as Odoo's ``account_peppol`` does
  for its own method.
- **A file removed in Send & Print still went into the e-invoice.** A
  document added to every sent invoice (a CMR, say) or a mail template's
  file, once taken out of the dialog, was left out of the e-mail but
  embedded all the same. It now stays out of the e-invoice too, matched by
  id or by name as core matches it for the e-mail. The button and sending
  on posting have no dialog and keep every document.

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
