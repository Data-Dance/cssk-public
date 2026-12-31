"""Peppol BIS 3.0 document family on ``edi.message`` — provider neutral.

Peppol invoices/credit notes carry a plain UBL 2.1 payload with no biztalk
envelope; routing lives inside the UBL itself (``cbc:EndpointID`` on the
supplier and customer party blocks). The raw BIS3 XML is what we send and
receive, over *whatever* transport provider is installed (Editel eXite, GRiT
Orion, …) — this module is transport-agnostic.

It registers the ``peppol`` document family and teaches ``edi.message`` to:
  * classify an inbound payload as UBL vs biztalk (by root element);
  * parse routing/identity fields out of the UBL for display + dedup;
  * turn an inbound UBL Invoice/CreditNote into a draft vendor bill using
    Odoo's own (proxy-independent) UBL decoder;
  * record an inbound ApplicationResponse (MLR) against the sent document.

Outbound generation + the send action live in ``account_move.py``; the actual
transport dispatch is delegated to a provider hook there.
"""

import datetime
import logging
from xml.etree import ElementTree

from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import html2plaintext

_logger = logging.getLogger(__name__)

# UBL 2.1 namespaces (BIS3 Invoice + CreditNote + Peppol MLR).
UBL_INVOICE_NS = "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
UBL_CREDITNOTE_NS = "urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2"
UBL_APPRESPONSE_NS = (
    "urn:oasis:names:specification:ubl:schema:xsd:ApplicationResponse-2"
)
CBC_NS = "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
CAC_NS = "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"

# A UBL ApplicationResponse is one of two Peppol business responses, told
# apart by CustomizationID:
#   * MLR (Message Level Response, T71) — technical: received/rejected;
#   * Invoice Response (T111) — business: accept/reject/dispute in the
#     buyer's approval-and-payment process.
CUSTOMIZATION_MLR = "urn:fdc:peppol.eu:poacc:trns:mlr:3"
CUSTOMIZATION_INVOICE_RESPONSE = "urn:fdc:peppol.eu:poacc:trns:invoice_response:3"

# Root local name → our coarse UBL kind, used only for UBL detection / dedup.
# The finer message_type ("MLR" / "InvoiceResponse") is resolved from the
# CustomizationID in ``_peppol_parse_envelope``.
_UBL_ROOTS = {
    f"{{{UBL_INVOICE_NS}}}Invoice": "Invoice",
    f"{{{UBL_CREDITNOTE_NS}}}CreditNote": "CreditNote",
    f"{{{UBL_APPRESPONSE_NS}}}ApplicationResponse": "ApplicationResponse",
}


# An inbound document still "received" this long after it was last touched was
# not processed to the end. Longer than any worker may run on one import, so a
# document being imported right now is not taken for an interrupted one.
INBOUND_INTERRUPTED_AFTER = datetime.timedelta(minutes=30)
# How often an interrupted import is picked up again before it is reported: a
# document that kills its worker every time must not stop the mailbox.
INBOUND_MAX_RETRIES = 3
INBOUND_RETRY_BATCH = 20


class EdiMessage(models.Model):
    _inherit = "edi.message"

    # A single generic link to the account.move this message carries — the
    # outbound customer invoice/refund we sent, or the inbound vendor bill we
    # created. Kept separate from the edi_base_sale/purchase link fields so
    # this module stays independent of the EDIFACT sale/purchase stack.
    peppol_move_id = fields.Many2one(
        "account.move",
        string="Peppol Document",
        copy=False,
        index=True,
        help="The customer invoice/refund this Peppol message was generated "
        "from (outbound), or the vendor bill created from it (inbound).",
    )

    peppol_retry_count = fields.Integer(
        copy=False,
        readonly=True,
        help="How many times an interrupted import of this received document "
        "was started again.",
    )

    # ------------------------------------------------------------------
    # Document-family registration
    # ------------------------------------------------------------------

    @api.model
    def _selection_doc_family(self):
        return super()._selection_doc_family() + [("peppol", "Peppol BIS3")]

    # ------------------------------------------------------------------
    # Withdrawal: the invoice behind an outbound document
    # ------------------------------------------------------------------

    def _peppol_customer_move(self):
        """The customer invoice / credit note this outbound message carries,
        or an empty recordset (an inbound document, or an invoice response
        about a vendor bill)."""
        self.ensure_one()
        move = self.sudo().peppol_move_id
        if (self.direction == "out" and move
                and move.move_type in ("out_invoice", "out_refund")):
            return move
        return self.env["account.move"]

    def write(self, vals):
        """Say on the invoice how its e-invoice ended: delivered, or not.

        The outcome reaches the EDI message only (the status poll writes
        ``done`` or ``error`` there), while the invoice keeps the *Sent* that
        Odoo sets once the document is issued, and its last chatter line still
        says "queued". So a change INTO either state is told on the invoice
        once, with the reason of a failure; writing the same state again is
        not a new outcome. Odoo's own Peppol module notes a failure the same
        way."""
        new_state = vals.get("state")
        changing = self.browse()
        if new_state in ("done", "error"):
            changing = self.filtered(lambda m: m.state != new_state)
        res = super().write(vals)
        for rec in changing:
            rec._peppol_note_outcome_on_move()
        return res

    def _peppol_note_outcome_on_move(self):
        self.ensure_one()
        move = self._peppol_customer_move()
        if not move:
            return
        link = Markup(
            '<a href="#" data-oe-model="edi.message" data-oe-id="%d">%s</a>'
        ) % (self.id, escape(self.name or str(self.id)))
        if self.state == "done":
            body = Markup(_(
                "The Peppol e-invoice %(link)s was delivered to the "
                "customer's access point."
            )) % {"link": link}
        else:
            body = Markup(_(
                "The Peppol e-invoice %(link)s was not delivered. %(reason)s"
            )) % {"link": link, "reason": self.error_message or ""}
        move.sudo().message_post(body=body)

    def _edi_send_blocked_reason(self):
        """An e-invoice goes out only while its invoice is posted. One reset to
        draft or cancelled after it was queued is the document the customer
        must no longer receive; the reset withdraws it already
        (``account.move._peppol_withdraw_unsent``), this catches any way
        round that."""
        reason = super()._edi_send_blocked_reason()
        if reason:
            return reason
        move = self._peppol_customer_move()
        if move and move.state != "posted":
            return _(
                "%(name)s is no longer posted, the e-invoice is not sent.",
                name=move.display_name,
            )
        return False

    def _edi_cancel(self, reason=None):
        """Say it on the invoice as well: ``edi_base`` posts only on the
        documents of ``_edi_related_documents``, where the invoice is not, as
        it would also collect a second "queued" line on every send."""
        res = super()._edi_cancel(reason=reason)
        for rec in self:
            move = rec._peppol_customer_move()
            if not move:
                continue
            link = Markup(
                '<a href="#" data-oe-model="edi.message" data-oe-id="%d">%s</a>'
            ) % (rec.id, escape(rec.name or str(rec.id)))
            move.message_post(body=Markup(_(
                "The Peppol e-invoice %(link)s was withdrawn and will not be "
                "sent. %(reason)s"
            )) % {"link": link, "reason": reason or ""})
        return res

    # ------------------------------------------------------------------
    # UBL payload detection helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _peppol_fromstring(xml_content):
        """Safely parse an (untrusted) inbound payload into an ElementTree
        root, or return None.

        BIS3 UBL never carries a DTD, so we refuse any payload with a
        DOCTYPE/ENTITY declaration in its prolog — this defuses the
        entity-expansion ("billion laughs") DoS class that stdlib
        ElementTree/expat is otherwise vulnerable to on hostile inbound XML.
        A DTD must precede the root element, so scanning the head suffices.
        """
        if not xml_content:
            return None
        raw = (
            xml_content.encode("utf-8")
            if isinstance(xml_content, str)
            else xml_content
        )
        head = raw[:8192].lower()
        if b"<!doctype" in head or b"<!entity" in head:
            _logger.warning(
                "Refusing UBL payload containing a DTD/entity declaration"
            )
            return None
        try:
            return ElementTree.fromstring(raw)
        except ElementTree.ParseError:
            return None

    @classmethod
    def _peppol_root_localname(cls, xml_content):
        """Return 'Invoice'/'CreditNote'/'ApplicationResponse' if the payload
        is a UBL BIS3 document, else None."""
        root = cls._peppol_fromstring(xml_content)
        return _UBL_ROOTS.get(root.tag) if root is not None else None

    def _is_peppol(self):
        """True if this message belongs to the Peppol family. Prefers the
        stored ``doc_family`` and falls back to sniffing the payload (covers
        records whose family wasn't stamped, e.g. legacy rows)."""
        self.ensure_one()
        if self.doc_family == "peppol":
            return True
        if self.doc_family and self.doc_family != "peppol":
            return False
        return self._peppol_root_localname(self._get_xml_content()) is not None

    def _peppol_parse_envelope(self, xml_content):
        """Extract identity/routing fields from a UBL BIS3 payload.

        Returns a dict with: doc_kind ('Invoice'/'CreditNote'/
        'ApplicationResponse'), message_id (cbc:ID), issue_date
        (cbc:IssueDate str), supplier_endpoint (document "from"),
        customer_endpoint (document "to"). For an ApplicationResponse (MLR)
        the dict also carries response_code, response_desc and referenced_id
        (the cbc:ID of the document being acknowledged). Missing pieces come
        back as ''."""
        root = self._peppol_fromstring(xml_content)
        if root is None:
            return {}
        doc_kind = _UBL_ROOTS.get(root.tag)
        if not doc_kind:
            return {}

        def _text(el):
            return (el.text or "").strip() if el is not None else ""

        cbc_id = root.find(f"{{{CBC_NS}}}ID")
        issue_date = root.find(f"{{{CBC_NS}}}IssueDate")

        if doc_kind == "ApplicationResponse":
            # Both MLR and Invoice Response share this shape: parties are
            # cac:SenderParty / cac:ReceiverParty, and the body is
            # cac:DocumentResponse (response code + referenced doc). Resolve
            # the finer kind from the CustomizationID.
            cust = _text(root.find(f"{{{CBC_NS}}}CustomizationID"))
            if CUSTOMIZATION_INVOICE_RESPONSE in cust:
                doc_kind = "InvoiceResponse"
            else:
                doc_kind = "MLR"
            supplier_ep = root.find(
                f"{{{CAC_NS}}}SenderParty/{{{CBC_NS}}}EndpointID"
            )
            customer_ep = root.find(
                f"{{{CAC_NS}}}ReceiverParty/{{{CBC_NS}}}EndpointID"
            )
            response = (
                f"{{{CAC_NS}}}DocumentResponse/{{{CAC_NS}}}Response/"
            )
            resp_code = root.find(f"{response}{{{CBC_NS}}}ResponseCode")
            resp_desc = root.find(f"{response}{{{CBC_NS}}}Description")
            status_reason_code = root.find(
                f"{response}{{{CAC_NS}}}Status/{{{CBC_NS}}}StatusReasonCode"
            )
            status_reason = root.find(
                f"{response}{{{CAC_NS}}}Status/{{{CBC_NS}}}StatusReason"
            )
            ref_id = root.find(
                f"{{{CAC_NS}}}DocumentResponse/{{{CAC_NS}}}DocumentReference/"
                f"{{{CBC_NS}}}ID"
            )
            return {
                "doc_kind": doc_kind,
                "customization": cust,
                "message_id": _text(cbc_id),
                "issue_date": _text(issue_date),
                "supplier_endpoint": _text(supplier_ep),
                "customer_endpoint": _text(customer_ep),
                "response_code": _text(resp_code),
                "response_desc": _text(resp_desc),
                "status_reason_code": _text(status_reason_code),
                "status_reason": _text(status_reason),
                "referenced_id": _text(ref_id),
            }

        supplier_ep = root.find(
            f"{{{CAC_NS}}}AccountingSupplierParty/{{{CAC_NS}}}Party/"
            f"{{{CBC_NS}}}EndpointID"
        )
        customer_ep = root.find(
            f"{{{CAC_NS}}}AccountingCustomerParty/{{{CAC_NS}}}Party/"
            f"{{{CBC_NS}}}EndpointID"
        )
        return {
            "doc_kind": doc_kind,
            "message_id": _text(cbc_id),
            "issue_date": _text(issue_date),
            "supplier_endpoint": _text(supplier_ep),
            "customer_endpoint": _text(customer_ep),
        }

    # ------------------------------------------------------------------
    # Envelope field computation (UBL variant)
    # ------------------------------------------------------------------

    def _compute_envelope_fields(self):
        # Split the recordset: biztalk records go through the base parser,
        # Peppol/UBL records are populated from the UBL structure instead
        # (the biztalk parser would return garbage on UBL).
        peppol = self.filtered(lambda r: r._is_peppol())
        super(EdiMessage, self - peppol)._compute_envelope_fields()
        for rec in peppol:
            parsed = rec._peppol_parse_envelope(rec._get_xml_content())
            if not parsed:
                rec.message_type = False
                rec.message_id = False
                rec.message_date = False
                rec.doc_type_code = False
                rec.sender_gln = False
                rec.receiver_gln = False
                continue
            rec.message_type = parsed["doc_kind"]
            rec.message_id = parsed["message_id"] or False
            # Keep doc_type_code empty for Peppol so _get_effective_type does
            # not resolve to an EDIFACT type (e.g. 380=INVOIC) and misroute
            # the message into the biztalk dispatchers.
            rec.doc_type_code = False
            # Supplier = document "from", customer = document "to".
            rec.sender_gln = parsed["supplier_endpoint"] or False
            rec.receiver_gln = parsed["customer_endpoint"] or False
            rec.message_date = self._peppol_issue_datetime(parsed["issue_date"])
            # Link the counterparty by Peppol endpoint: inbound → supplier
            # (the vendor), outbound → customer.
            endpoint = (
                parsed["supplier_endpoint"]
                if rec.direction == "in"
                else parsed["customer_endpoint"]
            )
            rec.partner_id = rec._peppol_find_partner(endpoint).id or False

    @staticmethod
    def _peppol_issue_datetime(issue_date):
        """Convert a UBL cbc:IssueDate (YYYY-MM-DD) into a Datetime at
        midnight, or False."""
        if not issue_date:
            return False
        try:
            d = datetime.date.fromisoformat(issue_date[:10])
            return datetime.datetime.combine(d, datetime.time())
        except ValueError:
            return False

    def _peppol_find_partner(self, endpoint):
        """Resolve a res.partner from a Peppol EndpointID value. Matches on
        the stored ``peppol_endpoint`` (schemeID-agnostic). Returns an empty
        recordset when unresolved."""
        Partner = self.env["res.partner"]
        if not endpoint:
            return Partner
        return Partner.search(
            [("peppol_endpoint", "=", endpoint)], limit=1
        )

    # ------------------------------------------------------------------
    # Inbound polling seams (overrides of edi_base defaults)
    # ------------------------------------------------------------------

    def _dedup_key_for_inbound(self, connector, xml_content):
        # UBL payloads have no biztalk envelope; dedup on the UBL cbc:ID.
        if self._peppol_root_localname(xml_content) is not None:
            parsed = self._peppol_parse_envelope(xml_content)
            return parsed.get("message_id", "")
        return super()._dedup_key_for_inbound(connector, xml_content)

    def _inbound_duplicate_domain(self, provider, connector, xml_content):
        # A cbc:ID is the sender's invoice number, unique per sender only: two
        # suppliers' invoice 2026001 are two documents, and keyed on the
        # number alone the second was skipped and acknowledged, i.e. deleted
        # from the mailbox. The kind (an invoice and a credit note may share a
        # number), the sender and the receiver (one mailbox, several of our
        # companies) complete the key. The same values _compute_envelope_fields
        # stores, so the domain compares like with like.
        #
        # When the sender cannot be read the document is stored, not deduped:
        # a duplicate kept is a nuisance, a document acknowledged unstored is
        # gone.
        domain = super()._inbound_duplicate_domain(provider, connector, xml_content)
        if domain and self._peppol_root_localname(xml_content) is not None:
            try:
                parsed = self._peppol_parse_envelope(xml_content)
            except Exception:
                return []
            if not parsed.get("supplier_endpoint"):
                return []
            domain = domain + [
                ("message_type", "=", parsed.get("doc_kind") or False),
                ("sender_gln", "=", parsed.get("supplier_endpoint") or False),
                ("receiver_gln", "=", parsed.get("customer_endpoint") or False),
            ]
        return domain

    def _inbound_is_same_document(self, existing, pkg, xml_content):
        # The number, the kind and the parties are not enough: a sender can
        # delete an invoice and issue its number again on another one, and
        # that one was skipped and acknowledged, i.e. stored nowhere. It is the
        # same document only when the provider offers the same document again,
        # or the payload is the same, byte for byte once stored.
        if self._peppol_root_localname(xml_content) is None:
            return super()._inbound_is_same_document(existing, pkg, xml_content)
        raw_id = pkg.get("raw_id")
        if raw_id and raw_id in existing.mapped("provider_interchange_id"):
            return True
        incoming = self._peppol_canonical(xml_content)
        if incoming is None:
            return False
        return any(
            self._peppol_canonical(rec._get_xml_content()) == incoming
            for rec in existing
        )

    @staticmethod
    def _peppol_canonical(xml_content):
        """The payload in canonical form (C14N, blank text dropped), so that
        storage's pretty-printing, an XML declaration or another namespace
        prefix layout does not make one document look like two. ``None`` when
        it cannot be parsed: then nothing is the same as it."""
        if not xml_content:
            return None
        try:
            from lxml import etree
            data = (xml_content.encode("utf-8")
                    if isinstance(xml_content, str) else xml_content)
            parser = etree.XMLParser(remove_blank_text=True, resolve_entities=False,
                                     no_network=True)
            return etree.tostring(etree.fromstring(data, parser), method="c14n")
        except Exception:  # noqa: BLE001 - unparseable is simply not the same
            return None

    def _inbound_describe(self, provider, connector, xml_content):
        if self._peppol_root_localname(xml_content) is None:
            return super()._inbound_describe(provider, connector, xml_content)
        try:
            parsed = self._peppol_parse_envelope(xml_content)
        except Exception:
            parsed = {}
        return {
            "doc_family": "peppol",
            "message_type": parsed.get("doc_kind") or "",
            "sender": parsed.get("supplier_endpoint") or "",
            "receiver": parsed.get("customer_endpoint") or "",
        }

    def _inbound_stub_vals(self, provider, xml_content, pkg):
        vals = super()._inbound_stub_vals(provider, xml_content, pkg)
        if self._peppol_root_localname(xml_content) is not None:
            vals["doc_family"] = "peppol"
        return vals

    def _inbound_dispatch_may_commit(self):
        # Peppol inbound builds a vendor bill through Odoo's core UBL importer,
        # which commits the cursor mid-decode
        # (account_document_import_mixin.rollbackable_transaction). The poll
        # must therefore not wrap our dispatch in a savepoint.
        self.ensure_one()
        if self.doc_family == "peppol":
            return True
        return super()._inbound_dispatch_may_commit()

    # ------------------------------------------------------------------
    # Imports that were interrupted
    # ------------------------------------------------------------------

    @api.model
    def _peppol_only_providers(self):
        """Providers whose mailbox carries nothing but Peppol documents.

        A payload from one of them that is not recognised as Peppol is an
        error to report. From any other provider it may be an EDIFACT message
        that no installed module handles, which is none of our business."""
        return []

    def _poll_provider(self, provider):
        self._peppol_resume_interrupted(provider)
        return super()._poll_provider(provider)

    @api.model
    def _peppol_resume_interrupted(self, provider):
        """Process again the documents whose import never finished.

        The poll stores and commits a document before importing it. When the
        worker dies in between (time or memory limit, a restart), the message
        stays *Received*; the provider's copy is then taken for a duplicate
        and acknowledged, so nothing else would ever pick it up.
        """
        domain = [
            ("provider", "=", provider),
            ("direction", "=", "in"),
            ("state", "=", "received"),
            ("write_date", "<", fields.Datetime.now() - INBOUND_INTERRUPTED_AFTER),
        ]
        if provider not in self._peppol_only_providers():
            domain.append(("doc_family", "=", "peppol"))
        for msg in self.search(domain, order="id", limit=INBOUND_RETRY_BATCH):
            # "Poll inbound now" may run beside the cron. A new transaction
            # sees what the other one has taken since the search: the count
            # below renews write_date, and is committed under the lock.
            self.env.cr.commit()
            msg.invalidate_recordset()
            if not msg.try_lock_for_update() or not msg.filtered_domain(domain):
                continue
            if msg.company_id:
                msg = msg.with_company(msg.company_id)
            if msg.peppol_retry_count >= INBOUND_MAX_RETRIES:
                msg.write({
                    "state": "error",
                    "blocking_level": "error",
                    "error_message": _(
                        "The import of this document was interrupted "
                        "%(count)s times without finishing, most likely "
                        "because it ran into the server's time or memory "
                        "limit. It is not tried again automatically; press "
                        "Reprocess to try once more.",
                        count=msg.peppol_retry_count + 1,
                    ),
                })
                self.env.cr.commit()
                continue
            # Committed first: the count must survive another interruption.
            msg.peppol_retry_count += 1
            self.env.cr.commit()
            msg._inbound_dispatch_committing()

    def action_reprocess(self):
        self.filtered("peppol_retry_count").write({"peppol_retry_count": 0})
        return super().action_reprocess()

    # ------------------------------------------------------------------
    # Inbound dispatch — provider-agnostic, keyed on doc_family='peppol':
    #   UBL Invoice/CreditNote  → draft vendor bill
    #   ApplicationResponse     → business response on the sent document
    # ------------------------------------------------------------------

    def _lookup_related_records(self):
        super()._lookup_related_records()
        for rec in self:
            if rec.direction != "in" or rec.state == "done":
                continue
            if rec.doc_family != "peppol" and not rec._peppol_adopt_payload():
                continue
            try:
                if rec.message_type in ("MLR", "InvoiceResponse", "ApplicationResponse"):
                    rec._peppol_process_application_response()
                else:
                    rec._peppol_follow_bill(rec._peppol_create_vendor_bill())
                rec.state = "done"
            except Exception as exc:  # noqa: BLE001 - surface on the message
                _logger.exception(
                    "Error processing inbound Peppol edi.message id=%s",
                    rec.id,
                )
                rec.state = "error"
                rec.error_message = str(exc)

    def _peppol_adopt_payload(self):
        """Whether this message, not marked as Peppol, is to be processed as
        Peppol after all. One from a Peppol-only provider that cannot be read
        as a Peppol document is put in error: it used to stay *Received* for
        good, without a word."""
        self.ensure_one()
        if self.provider not in self._peppol_only_providers():
            return False
        xml_content = self._get_xml_content()
        if not xml_content:
            return False
        if self._peppol_root_localname(xml_content) is not None:
            self.doc_family = "peppol"
            self._compute_envelope_fields()
            return True
        root = self._peppol_fromstring(xml_content)
        if root is None:
            found = _("The content is not readable XML.")
        else:
            found = _(
                "The XML is a \"%(root)s\" document.",
                root=root.tag.rsplit("}", 1)[-1],
            )
        self.write({
            "state": "error",
            "blocking_level": "error",
            "error_message": _(
                "The received document is not a Peppol invoice, credit note "
                "or response, so nothing was created from it. %(found)s",
                found=found,
            ),
        })
        return False

    def _peppol_follow_bill(self, bill):
        """Take the counterparty from the vendor bill created from this
        document, and say so when the bill has none.

        Odoo's import recognises a supplier by the VAT number, bank account,
        e-mail or name as well, and creates a missing one, so the bill knows
        what the Peppol endpoint alone did not tell."""
        self.ensure_one()
        if bill.partner_id:
            self.write({
                "partner_id": bill.partner_id.id,
                "blocking_level": False,
                "error_message": False,
            })
            # Completing the contact is a courtesy: whatever goes wrong there
            # must not undo a bill that was imported.
            try:
                with self.env.cr.savepoint():
                    self._peppol_complete_supplier(bill.partner_id)
            except Exception:  # noqa: BLE001
                _logger.exception(
                    "Supplier of edi.message %s not completed", self.id)
            return
        note = _(
            "The supplier was not recognised: %(name)s, Peppol address "
            "%(endpoint)s. The draft bill was created without one; choose the "
            "supplier on the bill.",
            name=self._peppol_supplier_name() or _("no name stated"),
            endpoint=self.sender_gln or _("not stated"),
        )
        self.write({"blocking_level": "warning", "error_message": note})
        bill.activity_schedule(
            "mail.mail_activity_data_todo",
            summary=_("Choose the supplier"),
            # The name is the sender's text, and an activity's note is HTML.
            note=Markup("<p>%s</p>") % note,
            user_id=self._edi_unresolved_activity_user_id(),
        )

    # ------------------------------------------------------------------
    # The supplier's contact, completed from what the document states
    # ------------------------------------------------------------------

    def _peppol_complete_supplier(self, partner):
        """Fill in what the supplier's contact lacks from the received UBL.

        Odoo's import recognises an existing supplier by its VAT number, bank
        account, e-mail or name and then copies next to nothing onto it: the
        VAT number when missing, and the Peppol address only from a sender
        envelope that Odoo's own Peppol service supplies and no other
        transport does. A supplier entered by hand before its first
        e-invoice kept an empty address, no IČO and no Peppol address,
        although the document states all three; one the import creates gets
        no IČO or Peppol address either.

        Only empty fields are filled, and the address only when the contact
        has none at all, so nothing a user entered is replaced. A Peppol
        address the contact's checks refuse is left out and the rest is
        filled in; the bill is not affected either way.
        """
        self.ensure_one()
        partner = partner.commercial_partner_id.sudo()
        # One of our own companies as the supplier (a gateway's echo of what
        # we sent) is not a supplier record to complete.
        companies = self.env["res.company"].sudo().with_context(
            active_test=False).search([])
        if partner in companies.partner_id:
            return
        root = self._peppol_fromstring(self._get_xml_content())
        if root is None:
            return
        party = root.find(
            f"{{{CAC_NS}}}AccountingSupplierParty/{{{CAC_NS}}}Party")
        if party is None:
            return
        vals = self._peppol_supplier_completion_vals(party, partner)
        if not vals:
            return
        # A Peppol address the contact's checks refuse costs only itself.
        attempts = [vals]
        if "peppol_endpoint" in vals:
            attempts.append({k: v for k, v in vals.items()
                             if k not in ("peppol_eas", "peppol_endpoint")})
        for attempt in attempts:
            if not attempt:
                return
            try:
                with self.env.cr.savepoint():
                    partner.write(attempt)
            except (UserError, ValidationError) as exc:
                _logger.info(
                    "Supplier %s of edi.message %s not completed: %s",
                    partner.id, self.id, exc)
                continue
            vals = attempt
            break
        else:
            return
        labels = ", ".join(
            partner._fields[name].get_description(self.env)["string"]
            for name in vals
        )
        partner.message_post(
            body=_(
                "Filled in from the received e-invoice %(message)s: %(fields)s.",
                message=self.display_name,
                fields=labels,
            ),
            subtype_xmlid="mail.mt_note",
        )

    def _peppol_supplier_completion_vals(self, party, partner):
        """The values ``party`` (a UBL ``cac:Party``) gives for the empty
        fields of ``partner``."""
        def text(*path):
            node = party.find("/".join(path))
            return (node.text or "").strip() if node is not None else ""

        cac = f"{{{CAC_NS}}}"
        cbc = f"{{{CBC_NS}}}"
        vals = {}
        if not (partner.street or partner.street2 or partner.city
                or partner.zip or partner.state_id or partner.country_id):
            address = cac + "PostalAddress"
            for field, element in (
                ("street", "StreetName"),
                ("street2", "AdditionalStreetName"),
                ("city", "CityName"),
                ("zip", "PostalZone"),
            ):
                if value := text(address, cbc + element):
                    vals[field] = value
            code = text(address, cac + "Country", cbc + "IdentificationCode")
            country = self.env["res.country"].search(
                [("code", "=", code.upper())], limit=1) if code else None
            if country:
                vals["country_id"] = country.id
        # BT-30: the legal registration identifier, which is what Odoo's own
        # export writes from company_registry (the IČO for SK and CZ).
        # Some senders put the VAT number there; that is not an IČO.
        legal_id = text(cac + "PartyLegalEntity", cbc + "CompanyID")
        tax_id = text(cac + "PartyTaxScheme", cbc + "CompanyID")
        if (legal_id and not partner.company_registry and legal_id != tax_id
                and not legal_id[:2].isalpha()):
            vals["company_registry"] = legal_id
        endpoint = party.find(cbc + "EndpointID")
        eas = endpoint.get("schemeID") if endpoint is not None else None
        address_id = (endpoint.text or "").strip() if endpoint is not None else ""
        if (eas and address_id and not partner.peppol_eas
                and not partner.peppol_endpoint
                and not self.env["res.partner"].sudo().search_count([
                    ("peppol_eas", "=", eas),
                    ("peppol_endpoint", "=", address_id),
                    ("commercial_partner_id", "!=", partner.id),
                ], limit=1)):
            vals["peppol_eas"] = eas
            vals["peppol_endpoint"] = address_id
        if not partner.email and (value := text(cac + "Contact", cbc + "ElectronicMail")):
            vals["email"] = value
        if not partner.phone and (value := text(cac + "Contact", cbc + "Telephone")):
            vals["phone"] = value
        if not partner.is_company and not partner.parent_id:
            vals["is_company"] = True
        return vals

    def _peppol_supplier_name(self):
        """The supplier's name as the received UBL states it, or ''."""
        self.ensure_one()
        root = self._peppol_fromstring(self._get_xml_content())
        if root is None:
            return ""
        party = f"{{{CAC_NS}}}AccountingSupplierParty/{{{CAC_NS}}}Party/"
        for path in (
            f"{party}{{{CAC_NS}}}PartyLegalEntity/{{{CBC_NS}}}RegistrationName",
            f"{party}{{{CAC_NS}}}PartyName/{{{CBC_NS}}}Name",
        ):
            name = (root.findtext(path) or "").strip()
            if name:
                return name
        return ""

    # ------------------------------------------------------------------
    # Inbound ApplicationResponse (MLR today; Invoice Response later)
    # ------------------------------------------------------------------

    def _peppol_process_application_response(self):
        """Route an inbound UBL ApplicationResponse to the MLR (technical
        delivery) or Invoice Response (business accept/reject/dispute) handler,
        by its resolved ``message_type``."""
        self.ensure_one()
        if self.message_type == "InvoiceResponse":
            self._peppol_process_invoice_response()
        else:
            self._peppol_process_mlr()

    def _peppol_referenced_out_move(self, parsed):
        """Resolve the outbound customer invoice/refund an ApplicationResponse
        refers to, by ``DocumentReference/ID`` == move name."""
        self.ensure_one()
        ref = parsed.get("referenced_id")
        Move = self.env["account.move"]
        if not ref:
            return Move
        return Move.search(
            [
                ("name", "=", ref),
                ("move_type", "in", ("out_invoice", "out_refund")),
                *Move._check_company_domain(self.company_id or self.env.company),
            ],
            limit=1,
        )

    def _peppol_process_invoice_response(self):
        """Handle an inbound Peppol **Invoice Response** (business-level
        accept/reject/dispute): match it to the outbound invoice it responds
        to, record the status + reason on that move (``peppol_ir_status`` /
        ``peppol_ir_reason`` + chatter) and link this message to it."""
        self.ensure_one()
        parsed = self._peppol_parse_envelope(self._get_xml_content())
        code = parsed.get("response_code") or ""
        reason = parsed.get("status_reason") or parsed.get("response_desc") or ""
        reason_code = parsed.get("status_reason_code") or ""
        sender = parsed.get("supplier_endpoint") or ""

        move = self._peppol_referenced_out_move(parsed)
        if not move:
            _logger.info(
                "Peppol Invoice Response id=%s references unknown document %r "
                "(code=%s)",
                self.id,
                parsed.get("referenced_id"),
                code,
            )
            return

        self.peppol_move_id = move.id
        move.peppol_ir_status = code or False
        reason_txt = (
            "%s — %s" % (reason_code, reason)
            if reason_code and reason
            else (reason or reason_code)
        )
        move.peppol_ir_reason = reason_txt or False
        label = dict(
            move._fields["peppol_ir_status"].selection
        ).get(code, code)
        move.message_post(
            body=Markup(
                _(
                    "Peppol Invoice Response received: "
                    "<strong>%(label)s</strong> (%(code)s) %(reason)s "
                    "— from %(sender)s."
                )
            )
            % {
                "label": label or "",
                "code": code,
                "reason": reason_txt or "",
                "sender": sender,
            },
        )

    def _peppol_process_mlr(self):
        """Handle an inbound Peppol MLR (ApplicationResponse): match it to the
        outbound document it acknowledges (by ``DocumentReference/ID`` = the
        move name), record the response code/description on that move (chatter
        + ``peppol_response``) and link this message to it.

        A response for a document we don't know (e.g. sent from another system)
        is not an error — we log it and leave the message linked to nothing.
        """
        self.ensure_one()
        parsed = self._peppol_parse_envelope(self._get_xml_content())
        ref = parsed.get("referenced_id")
        code = parsed.get("response_code") or ""
        desc = parsed.get("response_desc") or ""
        sender = parsed.get("supplier_endpoint") or ""

        move = self.env["account.move"]
        if ref:
            move = move.search(
                [
                    ("name", "=", ref),
                    ("move_type", "in", ("out_invoice", "out_refund")),
                    *move._check_company_domain(self.company_id or self.env.company),
                ],
                limit=1,
            )
        if not move:
            _logger.info(
                "Peppol MLR edi.message id=%s references unknown document %r "
                "(code=%s)",
                self.id,
                ref,
                code,
            )
            return

        self.peppol_move_id = move.id
        move.peppol_response = (
            "%s — %s" % (code, desc) if desc else code
        ) or False
        move.message_post(
            body=Markup(
                _(
                    "Peppol delivery response received: "
                    "<strong>%(code)s</strong> %(desc)s (from %(sender)s)."
                )
            )
            % {"code": code, "desc": desc, "sender": sender},
        )

    def _peppol_purchase_journal(self, company):
        """Return the purchase journal to book inbound Peppol bills into.

        Prefers the company's configured Peppol purchase journal, else the
        company's first purchase journal."""
        Journal = self.env["account.journal"]
        journal = company.sudo().peppol_purchase_journal_id
        if journal and journal.company_id == company:
            return journal
        return Journal.search(
            [
                *Journal._check_company_domain(company),
                ("type", "=", "purchase"),
            ],
            limit=1,
        )

    def _peppol_create_vendor_bill(self):
        """Create a *draft* vendor bill from this inbound UBL payload using
        Odoo's core UBL decoder. Credit notes become ``in_refund``
        automatically (the decoder derives the sign and, given a purchase
        journal, the in_ prefix). Left in draft for AP review — no autopost.
        """
        self.ensure_one()
        company = self.company_id or self.env.company
        journal = self._peppol_purchase_journal(company)
        if not journal:
            raise UserError(
                _(
                    "No purchase journal found for company %s to book the "
                    "inbound Peppol document.",
                    company.display_name,
                )
            )
        if not self.attachment_id:
            raise UserError(_("Inbound Peppol message has no XML attachment."))

        # A bill from an earlier attempt: the importer commits midway, so an
        # interrupted or failed import leaves an empty one behind. It is
        # filled now rather than joined by a second; one that has its lines,
        # imported or entered by hand, is taken as it is.
        move = self.peppol_move_id
        if move.state == "cancel":
            move = move.browse()
        if move and (move.state != "draft" or move.invoice_line_ids):
            return self._peppol_attach_payload(move)

        # ``incoming_check_channel`` flags the bill as to-check where
        # account_invoice_incoming_check is installed; ignored otherwise.
        Move = (
            self.env["account.move"]
            .with_company(company)
            .with_context(incoming_check_channel="peppol")
        )
        if move:
            move = Move.browse(move.id)
        else:
            move = Move.create(
                {
                    "move_type": "in_invoice",
                    "journal_id": journal.id,
                    "company_id": company.id,
                }
            )
            # Linked before the import, whose commit makes both durable.
            self.peppol_move_id = move.id
        # extract_state / is_in_extractable_state are EE-only (OCR); guard.
        if "is_in_extractable_state" in move._fields:
            move.is_in_extractable_state = False

        known_messages = move.message_ids
        file_data = Move._to_files_data(self.attachment_id)[0]
        if not move._extend_with_attachments([file_data], new=True):
            # Odoo catches what went wrong and writes it on the bill only.
            # The payload stays with the message: deleting the empty bill
            # must not take it along.
            note = self.env.ref("mail.mt_note")
            said = (move.message_ids - known_messages).filtered(
                lambda m: m.subtype_id == note and m.body)
            reason = html2plaintext(said.sorted("id")[-1:].body or "").strip()
            raise UserError(
                _(
                    "Odoo could not import the document, the draft bill is "
                    "empty. Fix the cause and press Reprocess: the same bill "
                    "is filled in. %(reason)s",
                    reason=reason,
                )
            )
        return self._peppol_attach_payload(move)

    def _peppol_attach_payload(self, move):
        """Move the payload onto the bill, so it shows among the bill's
        attachments, mirroring account_peppol."""
        self.attachment_id.write(
            {"res_model": "account.move", "res_id": move.id}
        )
        return move
