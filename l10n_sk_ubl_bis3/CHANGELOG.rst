=========
Changelog
=========

All notable changes to **l10n_sk_ubl_bis3** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.3.9.2] — 2026-12-29
-------------------------

Fixed
~~~~~

- **The install could not run on a database with a malformed IČ DPH.**
  ``l10n_sk_peppol``'s install hook derives a DIČ from whatever the IČ DPH
  holds, so ``SK2020000026,`` became ``2020000026,``; moving that partner
  onto ``0245`` wrote it as the endpoint, core refused it ("The Peppol
  endpoint … is not valid"), and the error rolled the whole install back.
  Found on a copy of a customer database, where 45 contacts end up with such a
  DIČ. Moving a partner onto ``0245`` now requires a DIČ of exactly ten
  digits; any other is left where it was and logged, like a hand-set
  endpoint. That also stops a nine- or eleven-digit DIČ, which core's check
  lets through, from being published as a wrong participant. The export
  already refuses such a DIČ, so the invoice says what to correct.
- **Partners left on 0245 + IČO by Odoo 18.0 are moved onto their DIČ.**
  Core mapped ``0245`` to ``company_registry`` until odoo/odoo#275798, so a
  partner on 0245 then got its IČO as endpoint, which is nobody's participant
  identifier. The install hook, the migration and the *adopt* action took it
  for a hand-set endpoint and left it. An endpoint equal to the partner's IČO
  on 0245 is now treated like ``9950`` + IČ DPH: core's derivation, replaced
  by the DIČ. On the same customer copy, 22 partners sat like that.
- **Other endpoints core filled in are no longer taken for typed ones.**
  The comparison now ignores spaces and also accepts an endpoint with no
  letter or digit (``/``, derived from a VAT number of ``/``), the DIČ
  itself sitting under ``9950``, and ``SK`` + DIČ left behind when the VAT
  number was removed (a former VAT payer). A write that records the first
  DIČ together with a typed endpoint or scheme keeps what was typed; the move
  used to overwrite it. On the customer copy that was most of the 70
  partners the install had left alone as "hand-set".

[19.0.3.9.1] — 2026-12-28
-------------------------

Fixed
~~~~~

- **The contact form's "Peppol Address" row was empty.** The two moves that
  were to put the scheme and the endpoint into it sat inside the new row, and
  Odoo carries out a ``position="move"`` only as a direct child of the xpath
  that places it; the moves stayed in the view as inert nodes and the fields
  were left unlabelled below. The row is now filled by a second xpath.

[19.0.3.9.0] — 2026-12-08
-------------------------

Changed
~~~~~~~

- **Core identifies Slovak parties by 0245 + DIČ itself now.** odoo/odoo
  #275798 maps ``EAS_MAPPING['SK']`` to ``{'0245': 'l10n_sk_dic', '9950':
  'vat'}``, so the overrides of ``_compute_peppol_eas``,
  ``_get_peppol_endpoint_value`` and ``_peppol_eas_endpoint_depends`` that
  did the same here are removed. The module depends on Odoo's
  ``l10n_sk_peppol`` (the DIČ field) instead of ``l10n_sk_base``.
- Still ours: moving a partner already stored on ``9950`` onto ``0245`` once
  its DIČ is known (the action, and on the first DIČ written), which core
  leaves alone because ``9950`` is a valid Slovak code; and putting a company
  created with its DIČ onto ``0245``.

Added
~~~~~

- **The upgrade moves partners whose DIČ Odoo just filled in.**
  ``l10n_sk_peppol``'s install hook fills every empty Slovak DIČ from the IČ
  DPH in SQL, past the write that would move the partner, so a migration runs
  the adoption action for Slovak partners on ``9950`` that now hold a DIČ.
  Without it they stayed published as ``9950:<IČ DPH>``.
- **Installing the module does the same.** It auto-installs with
  ``account_peppol``, which now auto-installs for Slovak companies, so a
  database can gain it with its partners already there; its install hook runs
  the same action, so the migration is not the only way in.
- **A write of only the VAT number moves a partner on its first DIČ** too:
  Odoo derives the DIČ from the VAT inside that write.
- **The export refuses a Slovak DIČ that is not ten digits.** Odoo derives an
  empty DIČ from whatever the VAT number holds, so a malformed IČ DPH kept from
  an import (``SK123``) would otherwise go out as the participant ``0245:123``.
  This can stop an invoice that exported before, for a contact whose DIČ is
  wrong; correct the DIČ on the contact.

[19.0.3.8.0] — 2026-11-21
-------------------------

Added
~~~~~

- **A warning on a customer invoice with no bank account** (BT-84) and **on
  a credit note that names no original invoice** (BT-25). Banners on the
  invoice form, never a refusal: a cash invoice looks the same as one whose
  account was forgotten, and a rebate credit note has no single original.
- **Original invoice number(s)** on a credit note entered by hand; the
  numbers go into ``cac:BillingReference``, with the issue date where the
  number is one of the company's invoices to that customer.
- **The reason of a credit or debit note in the invoice note** (BT-22),
  taken from the reference the wizard writes, in the customer's language.
- **Contacts filter "E-invoice would be refused"**: the Slovak companies
  with no DIČ, an incomplete address or a Company ID that is not an IČO,
  so they can be corrected before an invoice is stopped.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- All of the above.

[19.0.3.7.0] — 2026-11-21
-------------------------

Read against Finančná správa's *Transpozície štandardu Peppol BIS v
podmienkach Slovenskej legislatívy* v1.13 (29. 10. 2026); the version is
pinned in ``data/TRANSPOSITION_VERSION`` and the guide lists, term by term,
what the document asks for and what the module does.

Added
~~~~~

- **The seller's legal form and register entry (BT-33,
  ``cbc:CompanyLegalForm``)**, taken from ``l10n_sk_trade_registry`` when
  that module is installed (§ 3a Obchodného zákonníka). Left out otherwise.

Changed
~~~~~~~

- **The date of supply (BT-7) is written only when it differs from the
  invoice date**, as § 74 ods. 1 písm. d) and the transposition say. It used
  to go out on every invoice, because the field defaults to the invoice
  date.

Not covered
~~~~~~~~~~~

- No check that the invoice has a bank account (BT-84), that an exempt tax
  carries its reason text (BT-120), or that a statutory wording is in the
  note (BT-22). Postcodes are not normalised and prices not limited to four
  decimals.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- Not ported.

[19.0.3.6.0] — 2026-11-20
-------------------------

Added
~~~~~

- **The export refuses a Slovak party with an incomplete address.** Street,
  city and postcode of a Slovak supplier and customer are required before
  the file is created (§ 74 ods. 1 písm. a) and b) of the VAT Act). EN 16931
  asks only for the country, so such a document used to go out.
- **A Company ID that is not an IČO is reported.** A Slovak contact whose
  *Company ID* is not up to 8 digits stops the export with a message, where
  it would otherwise be left out of the file silently.

Fixed
~~~~~

- **The IČO was not in the file at all; the IČ DPH stood in its place.**
  ``cac:PartyLegalEntity/cbc:CompanyID`` (BT-30 seller, BT-47 buyer) carried
  the VAT number of a Slovak party, which is already in ``cac:PartyTaxScheme``.
  It now carries the IČO from *Company ID* with ``schemeID="0158"``. A Slovak
  party with no IČO on record gets no legal-entity identifier, not its
  IČ DPH. Parties of other countries are unchanged.
- **A credit note did not name the invoice it corrects, and a debit note
  never could.** ``cac:BillingReference`` (BT-25) is now written from the
  link the credit-note and debit-note wizards record, with the original's
  issue date (BT-26). § 71 ods. 2 of the VAT Act requires the original's
  number on a correcting document.
- **A debit note went out as type 380, an ordinary invoice.** It is now
  ``InvoiceTypeCode`` 383. Self-billed documents keep 389.
- **The wizard's "Storno: FAK/2026/00001, reason" text was sent as the
  buyer's order number.** ``cac:OrderReference/cbc:ID`` (BT-13) of a
  correcting document whose reference only quotes the original now carries
  the original's order reference, or the document number. A reference typed
  by hand is kept.
- **The "No DIČ is recorded for …" warning was English on a Slovak or Czech
  invoice.** It, and its ``nothing`` fallback, were missing from every
  catalogue including the ``.pot``. The Czech catalogue also had the
  server action, the EDI format model and ``ID`` untranslated.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **IČO in BT-30 / BT-47, BillingReference, type code 383 and the address
  and IČO checks (2026-11-20), not yet on 18.0.** 18.0's exporter has
  different hooks; the changes need porting there, with their tests.
- **The DIČ-warning catalogue entries (2026-11-11), not yet on 18.0.** 18.0
  raises the same "No DIČ is recorded for …" message, and its ``sk.po`` has
  no entry for it either. Port the entries for the message and ``nothing``.

[19.0.3.5.0] — 2026-11-10
-------------------------

Changed
~~~~~~~
- **The Peppol address has a label on the contact form, and a Slovak
  contact's endpoint on 0245 or 9950 is shown, not edited.** Odoo hides its own
  label for the scheme and endpoint pair. For 0245 the endpoint is the DIČ and
  for 9950 the IČ DPH already on the contact; typed a second time it could
  disagree with them. Other schemes stay editable.

[19.0.3.4.1] — 2026-11-05
-------------------------

Fixed
~~~~~

- Czech catalogue: translated the strings that were still English.

[19.0.3.4.0] — 2026-10-27
-------------------------

Changed
~~~~~~~

- **Recording a contact's first DIČ moves it from 9950 to 0245 + DIČ.** Without
  a DIČ, 0245 was impossible, so the 9950 was Odoo's fallback rather than a
  choice; it stayed after the DIČ was filled in until somebody ran *Peppol: use
  0245 + DIČ*. Saving the DIČ now applies the same move, with the same
  safeguard: a hand-typed endpoint is left alone. A contact put on 9950 while
  its DIČ was already recorded, or whose DIČ merely changes, keeps its scheme.

[19.0.3.3.1] — 2026-10-27
-------------------------

Fixed
~~~~~

- **A domestic reverse-charge sale is VAT category AE, not exempt.** The 0 %
  sale tax for a prenos daňovej povinnosti (§ 69 ods. 12, flagged *Reverse
  charge* by the control-statement modules) has no UBL category of its own, so
  Odoo wrote it as category E (exempt) on Peppol invoices. It is now AE with
  exemption reason VATEX-EU-AE and the text "Prenesenie daňovej povinnosti",
  as Peppol BIS 3 requires (BR-AE-10). A category set on the tax still wins.

[19.0.3.3.0] — 2026-10-27
-------------------------

Added
~~~~~

- ``taxable_supply_date`` is exported as ``cbc:TaxPointDate`` (BT-7) on
  invoices and credit notes, and an inbound ``TaxPointDate`` fills the field
  on the vendor bill. Core writes the element only from a Studio field
  (``x_studio_peppol_tax_point_date``), so the statutory *dátum dodania* was
  silently dropped on the way out. The import side sits on the generic
  ``account.edi.ubl`` pipeline (and on the legacy ``account.edi.xml.ubl_20``
  one for documents without a CustomizationID), because an inbound Peppol
  BIS 3 document is routed by its CustomizationID to the generic builder and
  never reaches the Slovak one. Reported by a community member on 2026-10-27.

[19.0.3.2.0] — 2026-10-23
-------------------------

Fixed
~~~~~

- A company created with its DIČ in one save (the company form) now lands on
  ``0245`` + DIČ, as a contact with the same values always did
  (cssk-public#5). Core creates the company's partner without the DIČ and
  computes the scheme before the related field writes it through, which left a
  VAT payer on ``9950:<IČ DPH>`` and a non-payer on ``9950`` with **no endpoint
  at all** — an invoice the export constraint let through (a DIČ *is* recorded)
  and that Peppol rejects (R020, BR-06, BR-CO-26). Only a partner core creates
  for the company is moved; a ``partner_id`` passed in keeps its scheme.

Added
~~~~~

- *Peppol: use 0245 + DIČ* in the contacts' Action menu (Accounting
  administrators): ``action_l10n_sk_adopt_dic_participant`` was re-runnable but
  reachable only from code. Companies already created on ``9950`` are fixed by
  running it on their contacts.

[19.0.1.1.1] — 2026-09-13
-------------------------

Fixed
~~~~~

- Slovak catalogue completed. Terms already stated in Slovak in the
  source are deliberately left untranslated — the source IS the
  translation, per the hybrid convention for these modules.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.1.1.0] — 2026-07-14
-------------------------

Changed
~~~~~~~

- ``cbc:PaymentID`` (BT-83) now prefers the canonical
  ``l10n_cssk_variable_symbol`` when ``l10n_cssk_payment_symbols`` is
  installed, falling back to the previous payment_reference/name digits.

[19.0.1.0.0] - 2026-06-16
-------------------------

Added
~~~~~

- Initial release. Registers the Peppol BIS Billing 3.0 format for Slovakia
  (``ubl_bis3_sk``), since ``SK`` is absent from Odoo core's
  ``PEPPOL_DEFAULT_COUNTRIES`` and is therefore not auto-suggested otherwise.
- ``account.edi.xml.ubl_sk`` builder (thin subclass of ``account.edi.xml.ubl_bis3``)
  as a stable extension point. No CustomizationID deviation — Slovakia has no
  national billing CIUS.
- Slovak *variabilný symbol* (VS) mapped onto ``cac:PaymentMeans/cbc:PaymentID``
  (BT-83).
- Auto-default of ``invoice_edi_format`` for Slovak partners.
- Tests covering format registration, builder mapping, auto-suggestion, and
  export content (CustomizationID, IČ DPH, IBAN, VS).

19.0.3.1.0 (2026-10-03)
=======================

* **The 9950 → 0245 move is now re-runnable**,
  ``res.partner.action_l10n_sk_adopt_dic_participant``, and the 19.0.2.0.0
  migration calls it instead of carrying its own copy.

  It had to be. The migration fires at upgrade, which is *before* anyone has
  recorded the DIČs it requires, so it legitimately skips almost everything.
  The DIČs are then recorded — ``partner_autocomplete_orsf_sk`` has
  ``action_orsf_fill_missing_dic`` — and nothing re-runs the move, because
  ``_compute_peppol_eas`` will not promote a partner off ``9950``: that is a
  valid Slovak code, so core's rule treats it as a scheme somebody chose, and
  this module preserves that.

  The behaviour is reproducible on a clean database: create a Slovak partner
  with a VAT number and no DIČ (it computes to ``9950``), record the DIČ
  afterwards, and it stays on ``9950`` through ``flush_all`` and
  ``invalidate_all``. The export constraint cannot catch that, because the DIČ
  is present — so it is a wrong identifier, silently, by a different route than
  the one 3653b4a7 closed.

  Honesty about the scale: a run on a copy of ``19CE-I6-CLEAN`` appeared to
  leave 1003 partners in that state, and an earlier draft of this entry said so.
  Re-reading the same database afterwards showed them on ``0245``, with no
  migration and no adoption call in any log, and the transition could not be
  reproduced on a clean database. The original state has since been
  overwritten, so the mechanism is unexplained and that figure is **not**
  evidence of anything. What justifies this action is the reproducible
  single-record behaviour above, plus the ordering: the migration fires at
  upgrade, before the DIČs it needs exist.

  Conservative about overwriting: a partner is moved only if its endpoint is
  empty or is exactly what core derived from the VAT number. A hand-typed
  endpoint is somebody's deliberate registration, and is left alone and logged.

19.0.3.0.1 (2026-10-03)
=======================

* **The export constraint was gated on the wrong thing and caught about a tenth
  of what it should.** 19.0.3.0.0 refused a Slovak party only when
  ``peppol_eas == '0245'`` and no DIČ was recorded. But with no DIČ recorded
  ``_compute_peppol_eas`` never promotes the partner to ``0245`` in the first
  place — it keeps core's ``9950`` default — so the common case walked straight
  past the check and exported under the IČ DPH: wrong, but well formed, so
  nothing complained anywhere.

  Measured on ``19CE-I6-CLEAN`` (RF Elements i6 rebuild, real partner data):
  of 1204 Slovak trading partners with no DIČ, **1076 sat on 9950 and 127 on
  0245**. The old gate saw the 127.

  Now gated on the missing DIČ alone. A partner deliberately published under
  another scheme still passes as long as its DIČ is on file — the constraint
  asks for the number, not for a particular scheme, so a live 9950 registration
  is not broken by it.

19.0.3.0.0 (2026-09-26)
=======================

* **The DIČ is no longer derived from the VAT number.** 19.0.2.0.0 filled the
  ``0245`` endpoint from ``vat`` minus its ``SK`` prefix when no DIČ was
  recorded, on the premise that an IČ DPH simply *is* ``SK`` + the DIČ, so no
  existing database would need data entered. Withdrawn: the cost of that
  premise being wrong is not a blank field but a participant identifier
  belonging to somebody else.

  It is already wrong in one place we can point at. The ePošťák sandbox firms
  carry a **synthetic** IČ DPH, because their real DIČ fails ``base_vat``'s SK
  checksum and the nearest valid number was substituted — so deriving gives
  ``4536197523`` where the participant is ``4536197514``, and on that database
  the derivation would have overwritten a hand-set, working identifier with a
  wrong one. Whether real subjects diverge as well — VAT groups under § 4b,
  § 5 non-resident registrations, legacy numbering — is **an open question and
  is now assumed possible** rather than assumed away.

  Consequences, all deliberate:

  - A partner with no recorded DIČ gets **no** ``0245`` endpoint, and keeps
    whatever scheme core computes. It is not given a fabricated one.
  - ``_l10n_sk_peppol_constraints`` refuses the export, naming the party, so the
    failure lands at export with something actionable rather than at the access
    point — where an unknown participant is reported as a *validation* error and
    reads as a malformed payload.
  - The 19.0.2.0.0 migration now skips any partner without a recorded DIČ, and
    logs each one. On most databases that log **is** the list of contacts whose
    DIČ has to be entered before they can be e-invoiced. Budget for that ahead
    of January 2027; it is data entry, not a code change.

* ``19.0.3.0.0``: removes a capability. Endpoints already stored are untouched,
  but partners that would previously have been given a derived one now need the
  DIČ recorded.

* Note for whoever audits this: ``account_invoice_ai_extract`` makes the same
  ``vat[2:]`` assumption at ``models/ai_extraction.py:216``, independently and
  predating this module. It is left alone — there the derived value is a
  best-effort hint for matching a supplier on an extracted invoice, not a
  statutory identifier published on a network — but if the § 4b answer ever
  comes back "they diverge", that site wants revisiting too.

19.0.2.0.0 (2026-09-16)
=======================

* **Slovak partners are now identified as ``0245:<DIČ>``.** Core 19.0 has
  ``'SK': {'9950': 'vat', '0245': 'company_registry'}``
  (``account_edi_ubl_cii/models/account_edi_common.py:100``), which is wrong
  twice. ``_compute_peppol_eas`` walks that mapping in dict order and takes the
  first field holding a value, so a VAT payer went out as
  ``9950:SK2020317068``; and the ``0245`` fallback was filled from
  ``company_registry`` — the eight-digit **IČO** — under a code whose own
  selection label reads "SK Tax identification number (DIČ)". The Slovak
  participant identifier is the ten-digit DIČ. An access point answers an
  unknown participant with a *validation* error rather than a "not found", so
  the wrong scheme reads as a malformed request and costs an hour before anyone
  suspects the identifier.

  Fixed by overriding ``_compute_peppol_eas`` and ``_get_peppol_endpoint_value``,
  **not** by re-ordering ``EAS_MAPPING['SK']``. That dict is a module-global and
  Python imports it once per *process*, so editing it would reach every database
  the worker serves — including ones where this module is not installed, whose
  registries carry none of these overrides. A localisation must not change how
  another database identifies its partners. The core mapping is left exactly as
  it is, which also keeps ``9950 -> vat`` intact for the **import** side, which
  scans it for the entry whose field is ``'vat'`` to recover a supplier's VAT
  from an inbound ``PartyIdentification`` (``account_edi_ubl.py:2679``,
  ``account_edi_xml_ubl_20.py:1119``).

  The override preserves core's own rule that a scheme somebody chose
  deliberately survives: core recomputes only when the stored value is not
  already valid for the country, and the set eligible to change is taken before
  ``super()`` using exactly that test. It moves defaults, never choices. It also
  refuses to flip the scheme when no DIČ is derivable, because
  ``_compute_peppol_endpoint`` keeps the previous endpoint when the new one is
  empty — which would leave an IČ DPH sitting there labelled as a DIČ.

  Where no DIČ is recorded the number is derived from the VAT number, since
  IČ DPH *is* ``SK`` + the DIČ — so an existing database needs nothing
  re-entered. A subject registered for income tax but not for VAT has no IČ DPH
  at all, and there the stored DIČ is the only source; that is the case the
  field exists for. New dependency on ``l10n_sk_base``, which owns it.

  Odoo agrees on the direction: `PR #275798
  <https://github.com/odoo/odoo/pull/275798>`_ reorders the same mapping to put
  ``0245`` first, with a ``TODO`` to point it at the DIČ once `PR #280178
  <https://github.com/odoo/odoo/pull/280178>`_ lands. Both are still open —
  neither has moved since August — and the mandate is January 2027.

* **``sequence`` lowered from 200 to 150.** Today ``SK`` is absent from
  ``PEPPOL_DEFAULT_COUNTRIES``, so ``ubl_bis3_sk`` is the only format offered
  for Slovakia and wins by being alone. PR #275798 adds ``SK`` to that list, at
  which point ``_get_suggested_ubl_cii_edi_format`` picks ``min()`` by sequence
  over ``['ubl_bis3', 'ubl_bis3_sk']`` — and at equal sequences the tie breaks
  on dict order, handing Slovak invoices to the generic builder and silently
  dropping the *variabilný symbol* → ``cbc:PaymentID`` (BT-83) mapping on the
  ``_get_suggested_peppol_edi_format`` path that ``edi_base_peppol`` uses. The
  existing ``_get_suggested_invoice_edi_format`` override is not on that path.

* **A migration moves existing partners.** Because the compute leaves a valid
  stored EAS alone, every Slovak partner already carrying ``9950`` would have
  kept it — and almost all of them carry it because core *defaulted* them there,
  not because anyone chose it. ``migrations/19.0.2.0.0/post-migrate.py`` moves
  them once, and only where it is safe: Slovak, currently ``9950``, a DIČ
  derivable, and an endpoint that still matches what core derived from the VAT
  number. A partner whose endpoint was typed by hand is left alone — that is a
  deliberate registration and a migration has no business overruling it. Every
  skip is logged with its id and the reason, so the set needing a human is a
  grep rather than a guess.

* ``19.0.2.0.0``: the participant identifier published for Slovak partners
  changes. Anything deliberately registered under another scheme, or carrying a
  hand-set endpoint, is left where it is.

