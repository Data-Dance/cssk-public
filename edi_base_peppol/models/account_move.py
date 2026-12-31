"""Outbound Peppol BIS 3.0 generation + send action on account.move — provider
neutral.

A posted customer invoice/refund for a Peppol-enabled customer is exported to
BIS3 UBL by Odoo's own ``account.edi.xml.ubl_bis3`` builder, wrapped in an
``edi.message`` (``doc_family='peppol'``) and dispatched through whichever
transport provider is installed. The transport is delegated to two hooks a
provider module implements: ``_peppol_provider`` (the provider key stamped on
the message) and ``_peppol_send`` (enqueue via that provider's connector).
"""

import base64
import logging
import uuid
from xml.sax.saxutils import escape as xml_escape

from lxml import etree
from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import LockError, UserError
from odoo.tools import cleanup_xml_node

from odoo.addons.account.tools import dict_to_xml
from odoo.addons.account_edi_ubl_cii.models.account_edi_common import (
    SUPPORTED_FILE_TYPES,
)

from .edi_message import (
    CAC_NS,
    CBC_NS,
    CUSTOMIZATION_INVOICE_RESPONSE,
    UBL_APPRESPONSE_NS,
)

_logger = logging.getLogger(__name__)

PROFILE_INVOICE_RESPONSE = "urn:fdc:peppol.eu:poacc:bis:invoice_response:3"

# Largest UBL document (attachments included, base64-encoded) a transport is
# trusted with when it states nothing tighter. Peppol BIS 3 itself sets no
# limit; SAPI-SK 1.0, the Slovak access-point API standard, states 10 MB, so
# that is the floor an access point is expected to accept. A provider module
# raises it in ``_peppol_max_payload_size`` when its access point documents
# more.
PEPPOL_DEFAULT_MAX_PAYLOAD = 10 * 1000 * 1000

# Where cac:AdditionalDocumentReference goes: before the first of these
# siblings present, as the UBL 2.1 sequence orders them. The two document
# types differ: an Invoice has Statement- and OriginatorDocumentReference
# BEFORE AdditionalDocumentReference, a CreditNote AFTER it (UBL-Invoice-2.1
# and UBL-CreditNote-2.1 xsd). These are core's own anchors
# (account.move.send._postprocess_invoice_ubl_xml), matched here among the
# root's children only.
ATTACHMENT_ANCHORS = {
    "Invoice": ("ProjectReference", "Signature", "AccountingSupplierParty"),
    "CreditNote": ("StatementDocumentReference", "OriginatorDocumentReference",
                   "Signature", "AccountingSupplierParty"),
}

# Escape entities covering BOTH text and attribute contexts: xml.sax.saxutils
# escapes & < > but NOT quotes, so attribute values (schemeID / listID) also
# need the quote characters escaped.
_XML_ESCAPE_ENTITIES = {'"': "&quot;", "'": "&apos;"}


def _xe(value):
    """XML-escape a value for text OR attribute context (& < > and quotes).
    ``None`` becomes an empty string."""
    return xml_escape(value or "", _XML_ESCAPE_ENTITIES)

# Peppol Invoice Response status codes (UNCL4343 T111 subset), aligned with
# Odoo core's account.peppol.response for cross-implementation interop.
PEPPOL_RESPONSE_CODES = [
    ("AB", "Acknowledged"),
    ("IP", "In process"),
    ("UQ", "Under query"),
    ("CA", "Conditionally accepted"),
    ("AP", "Accepted"),
    ("RE", "Rejected"),
    ("PD", "Paid"),
]


class AccountMove(models.Model):
    _inherit = "account.move"

    peppol_message_ids = fields.One2many(
        "edi.message",
        "peppol_move_id",
        string="Peppol EDI Messages",
    )
    peppol_active = fields.Boolean(
        compute="_compute_peppol_active",
        help="True when this posted customer invoice/refund can be sent as a "
        "Peppol BIS3 document (a transport provider is installed and both "
        "parties have a Peppol address).",
    )
    peppol_route = fields.Selection(
        [("peppol", "Peppol e-invoice"), ("pdf", "PDF"),
         ("blocked", "Peppol, but blocked"), ("none", "Not sent")],
        string="Sent as", compute="_compute_peppol_active",
        help="How this customer document goes out, by the company's Peppol "
        "settings and the customer.")
    peppol_route_reason = fields.Char(
        string="Why", compute="_compute_peppol_active")
    peppol_status = fields.Char(
        compute="_compute_peppol_status",
        string="Peppol Status",
        help="State of the most recent outbound Peppol message for this "
        "document.",
    )
    # The same state untranslated, for the badge's colour: peppol_status is
    # the label in the user's language, which a view decoration cannot test.
    peppol_status_state = fields.Char(compute="_compute_peppol_status")
    peppol_response = fields.Char(
        string="Peppol Delivery Response",
        copy=False,
        readonly=True,
        help="Latest Peppol Message Level Response (MLR) received for this "
        "document — the delivery/acceptance code and description returned by "
        "the network (e.g. 'AB — Acknowledged').",
    )
    peppol_ir_status = fields.Selection(
        PEPPOL_RESPONSE_CODES,
        string="Peppol Invoice Response",
        copy=False,
        readonly=True,
        help="Latest business-level Peppol Invoice Response received from the "
        "buyer for a customer invoice we sent (accepted / rejected / under "
        "query / …).",
    )
    peppol_ir_reason = fields.Char(
        string="Peppol Response Reason",
        copy=False,
        readonly=True,
        help="Clarification the buyer gave with the Invoice Response — the "
        "reason for a rejection/query/conditional acceptance.",
    )
    peppol_ir_sent_status = fields.Selection(
        PEPPOL_RESPONSE_CODES,
        string="Peppol Response Sent",
        copy=False,
        readonly=True,
        help="The last business-level Peppol Invoice Response WE sent to the "
        "supplier for this received vendor bill (accepted / rejected / "
        "disputed).",
    )
    peppol_ir_can_respond = fields.Boolean(
        compute="_compute_peppol_ir_can_respond",
        help="True when this vendor bill arrived via Peppol and we can send a "
        "business Invoice Response (accept/reject/dispute) back to the "
        "supplier.",
    )

    @api.depends(
        "move_type",
        "peppol_message_ids.direction",
        "peppol_message_ids.message_type",
        "partner_id.commercial_partner_id.peppol_eas",
        "partner_id.commercial_partner_id.peppol_endpoint",
        "company_id.partner_id.peppol_eas",
        "company_id.partner_id.peppol_endpoint",
    )
    def _compute_peppol_ir_can_respond(self):
        for move in self:
            move.peppol_ir_can_respond = move._peppol_ir_can_respond()

    # ------------------------------------------------------------------
    # Transport provider hooks (implemented by the provider module)
    # ------------------------------------------------------------------

    def _peppol_transports(self):
        """Provider keys of the installed Peppol transports. Each transport
        module (``edi_editel_peppol``, ``edi_grit_peppol``,
        ``edi_epostak_peppol``) adds its own."""
        return []

    def _peppol_chosen_transport(self):
        """The transport that carries Peppol documents, or ``False``.

        The only one installed, or — with several — the one the
        ``peppol.transport`` setting names. Several and none named is
        ``False`` on purpose: which one wins must not depend on the order
        the modules happen to load in (see ``_peppol_route``).
        """
        transports = self._peppol_transports()
        chosen = (
            self.env["ir.config_parameter"].sudo().get_param("peppol.transport", "")
        )
        if chosen in transports:
            return chosen
        if len(transports) == 1:
            return transports[0]
        return False

    def _peppol_provider(self):
        """Return the transport provider key to stamp on outbound Peppol
        ``edi.message`` records. The neutral base returns ``False`` (no
        transport chosen); a provider module overrides to return its key when
        it is ``_peppol_chosen_transport()``."""
        return False

    def _peppol_send(self, msg):
        """Dispatch an outbound Peppol ``edi.message`` via the active
        provider's connector. The neutral base raises; a provider module
        overrides (e.g. ``msg._enqueue_send(self.env['editel.connector'])``)."""
        self.ensure_one()
        raise UserError(
            _(
                "No Peppol transport provider is installed to send %s. Install "
                "a provider module such as edi_editel_peppol.",
                self.display_name,
            )
        )

    # ------------------------------------------------------------------
    # Eligibility
    # ------------------------------------------------------------------

    @staticmethod
    def _peppol_partner_addressable(partner):
        p = partner.commercial_partner_id
        return bool(p.peppol_eas and p.peppol_endpoint)

    def _peppol_route(self):
        """``(route, reason)`` for a customer document: ``peppol`` (goes out
        through Peppol), ``pdf`` (is sent as a PDF, the way it always was), or
        ``blocked`` (belongs on Peppol but cannot go: a missing address), or
        ``none`` (nothing is sent: the customer issues the invoice itself).
        ``(False, "")`` for anything that is not a customer invoice or credit
        note.

        The contact's *Invoice Exchange* (``edi_invoice_channel``) is asked
        first: self-billing sends nothing, *EDI message only* keeps the
        document off Peppol, and either choice with the e-invoice in it puts
        the document on Peppol whatever the company's scope says.

        Under the Slovak mandate (company setting) only a domestic document
        to a business or public body is an e-invoice; a consumer, a Czech or
        any other foreign customer gets the PDF.
        """
        self.ensure_one()
        if self.move_type not in ("out_invoice", "out_refund"):
            return False, ""
        company = self.company_id.sudo()
        customer = self.partner_id.commercial_partner_id
        channel = self._edi_invoice_channel()
        if channel == "self_billed":
            # § 72 ods. 6 of the VAT Act: the customer makes the invoice out
            # in the supplier's name. A document from us would be a second
            # invoice for the one supply, on any channel.
            return "none", _(
                "%s issues the invoices itself (self-billing): nothing is "
                "sent.", customer.name)
        if not company.peppol_send_enabled:
            return "pdf", _("%s does not send e-invoices.", company.name)
        if channel == "edi":
            return "pdf", _(
                "%s receives invoices as EDI messages only (the contact's "
                "invoice exchange).", customer.name)
        # The contact's own choice of channel wins over the company's scope.
        method = customer.with_company(self.company_id).invoice_sending_method
        if channel in ("peppol", "both") or method == "edi_peppol":
            if not self._peppol_partner_addressable(self.company_id.partner_id):
                return "blocked", _("%s has no Peppol address.", company.name)
            if not self._peppol_partner_addressable(customer):
                return "blocked", _(
                    "%s is set to receive e-invoices but has no Peppol address.",
                    customer.name)
            return "peppol", ""
        if method == "peppol":
            # Odoo's own account_peppol sends it; ours must not as well.
            return "pdf", _("Sent by Odoo's own Peppol service (the contact's "
                            "invoice sending), not through the EDI provider.")
        if method:
            label = dict(customer._fields["invoice_sending_method"]._description_selection(
                self.env)).get(method, method)
            return "pdf", _("The contact's invoice sending is set to %s.", label)
        if company.peppol_scope == "sk_mandate":
            if company.account_fiscal_country_id.code != "SK":
                return "pdf", _("The Slovak mandate applies to a Slovak company.")
            if not company.vat:
                return "pdf", _(
                    "%s has no VAT number: the Slovak mandate binds a VAT "
                    "payer (§ 85o ods. 2 of the VAT Act).", company.name)
            if customer.country_id.code != "SK":
                return "pdf", _(
                    "Cross-border customer (%s): not in the Slovak mandate.",
                    customer.country_id.code or _("no country"))
            if not customer._peppol_is_sk_business():
                return "pdf", _("Consumer (B2C): not in the Slovak mandate.")
            if self._peppol_sk_is_exempt_supply():
                return "pdf", _(
                    "Exempt supply: not in the Slovak mandate (§ 85o ods. 2 of "
                    "the VAT Act excludes supplies exempt under § 28 to 43 "
                    "and 47).")
        if not self._peppol_partner_addressable(self.company_id.partner_id):
            return "blocked", _("%s has no Peppol address.", company.name)
        if not self._peppol_partner_addressable(customer):
            if company.peppol_scope == "sk_mandate":
                return "blocked", _(
                    "%s is a Slovak business in the mandate but has no Peppol "
                    "address.", customer.name)
            return "pdf", _("%s has no Peppol address.", customer.name)
        if not self._peppol_chosen_transport() and len(self._peppol_transports()) > 1:
            return "blocked", _(
                "Several Peppol transports are installed and none is chosen: "
                "set Peppol Transport in Settings > EDI.")
        return "peppol", ""

    def _peppol_sk_is_exempt_supply(self):
        """Whether every invoiced line is an exempt supply (or outside VAT).

        § 85o ods. 2 exempts from the mandate a supply exempt under § 28 to 43
        and 47. A line counts as exempt when each of its taxes falls in UBL
        category 'E' (exempt) or 'O' (outside the scope). A line with no tax
        at all is taken as taxable: a missing tax is more likely a gap in the
        setup than an exemption, and sending an e-invoice that was not
        required is lawful where withholding a required one is not.
        Domestic reverse charge (§ 69 ods. 12) is a taxable supply and stays
        in: it is 0 % too, so it is recognised by its own flag, not by rate.
        One taxable line keeps the whole invoice in the mandate.
        """
        self.ensure_one()
        lines = self.invoice_line_ids.filtered(lambda l: l.display_type == "product")
        if not lines:
            return False
        common = self.env["account.edi.common"]
        supplier = self.company_id.partner_id.commercial_partner_id
        customer = self.partner_id.commercial_partner_id
        for line in lines:
            taxes = line.tax_ids.flatten_taxes_hierarchy()
            if not taxes:
                return False
            for tax in taxes:
                if ("cssk_control_is_reverse_charge" in tax._fields
                        and tax.cssk_control_is_reverse_charge):
                    return False
                if common._get_tax_category_code(customer, supplier, tax) not in ("E", "O"):
                    return False
        return True

    def _peppol_is_eligible(self):
        """True if this posted customer document is routed to Peppol and a
        transport provider is installed."""
        self.ensure_one()
        if self.state != "posted" or not self._peppol_provider():
            return False
        return self._peppol_route()[0] == "peppol"

    @api.depends(
        "move_type",
        "state",
        "partner_id.commercial_partner_id.peppol_eas",
        "partner_id.commercial_partner_id.peppol_endpoint",
        "company_id.partner_id.peppol_eas",
        "company_id.partner_id.peppol_endpoint",
        "company_id.peppol_send_enabled",
        "company_id.peppol_scope",
        "partner_id.commercial_partner_id.country_id",
        "partner_id.commercial_partner_id.is_company",
        "partner_id.commercial_partner_id.vat",
        "partner_id.commercial_partner_id.invoice_sending_method",
        "partner_id.commercial_partner_id.edi_invoice_channel",
    )
    def _compute_peppol_active(self):
        for move in self:
            move.peppol_active = move._peppol_is_eligible()
            route, reason = move._peppol_route()
            move.peppol_route = route
            move.peppol_route_reason = reason

    @api.depends("peppol_message_ids.state", "peppol_message_ids.direction")
    def _compute_peppol_status(self):
        # Read the linked EDI messages as sudo: simply *viewing* a customer
        # invoice must not require edi.message access (EDI User/Manager). A
        # normal accounting user sees the derived Peppol status badge.
        for move in self:
            outbound = move.sudo().peppol_message_ids.filtered(
                lambda m: m.direction == "out"
            ).sorted("create_date")
            # _description_selection, not .selection: the raw list holds the
            # English source labels, so the badge read "Sent" in every
            # language.
            states = dict(
                self.env["edi.message"]._fields["state"]._description_selection(
                    self.env
                )
            )
            state = outbound[-1].state if outbound else False
            move.peppol_status = states.get(state) if state else False
            move.peppol_status_state = state

    # ------------------------------------------------------------------
    # UBL generation
    # ------------------------------------------------------------------

    def _peppol_edi_format(self):
        """The partner's e-invoice format, constrained to the ones core marks
        ``on_peppol`` (see ``_peppol_builder``)."""
        self.ensure_one()
        partner = self.partner_id.commercial_partner_id
        edi_format = partner._get_peppol_edi_format()
        if edi_format not in partner._get_peppol_formats():
            edi_format = partner._get_suggested_peppol_edi_format()
        return edi_format

    def _peppol_builder(self):
        """Return the UBL builder to export this move with.

        Not hard-wired to ``account.edi.xml.ubl_bis3``: several jurisdictions
        ship a BIS3 subclass that the plain builder would silently drop. The
        Slovak one (``account.edi.xml.ubl_sk`` from ``l10n_sk_ubl_bis3``) maps
        the *variabilný symbol* onto ``cbc:PaymentID`` (BT-83), which is what
        the receiving bank reconciles on — exporting via the generic builder
        would put the invoice on the network without it.

        Resolution goes through the partner's configured format, but is
        constrained to formats core marks ``on_peppol``: a partner set to e.g.
        Factur-X must not have that document handed to a Peppol transport.
        """
        self.ensure_one()
        partner = self.partner_id.commercial_partner_id
        builder = partner._get_edi_builder(self._peppol_edi_format())
        # Test for None, NOT truthiness: a builder is an AbstractModel, whose
        # recordset is empty and therefore FALSY. An `or` fallback here looks
        # right and silently discards every national builder — which is
        # exactly how the Slovak BT-83 mapping went missing in the first
        # place. Core returns None (not an empty recordset) for a format it
        # does not know, so None is the real "no builder" signal.
        if builder is None:
            builder = self.env["account.edi.xml.ubl_bis3"]
        return builder

    def _peppol_generate_ubl(self):
        """Return (xml_bytes, filename) for this move's BIS3 UBL. Raises
        UserError with the collected EN16931/Peppol constraint messages when
        the builder reports any."""
        self.ensure_one()
        builder = self._peppol_builder()
        xml_bytes, errors = builder._export_invoice(self)
        if errors:
            raise UserError(
                _(
                    "Cannot generate the Peppol BIS3 document for %(name)s:\n"
                    "%(errors)s",
                    name=self.name,
                    errors="\n".join("- %s" % e for e in errors),
                )
            )
        filename = builder._export_invoice_filename(self)
        return xml_bytes, filename

    # ------------------------------------------------------------------
    # Attachments (BG-24, cac:AdditionalDocumentReference)
    # ------------------------------------------------------------------

    def _peppol_invoice_pdf(self, pdf_values=None):
        """The invoice's own PDF, to travel first in the e-invoice, as core's
        UBL export embeds it: ``(values, to_link)`` with ``values`` a dict of
        ``name``, ``raw`` and ``mimetype``.

        The linked PDF if there is one; else ``pdf_values``, the PDF Send &
        Print has just rendered and links itself afterwards; else one
        rendered here with the report Send & Print would use, through core's
        own ``_prepare_invoice_pdf_report``. That happens on the "Send via
        Peppol" button and on posting with auto-send, where no PDF need exist
        yet; ``to_link`` then holds the data for ``_peppol_link_invoice_pdf``,
        called once the message exists, so that a send that fails leaves no
        PDF behind and does not mark the invoice sent.
        """
        self.ensure_one()
        pdf = self.invoice_pdf_report_id
        if pdf:
            return {"name": pdf.name, "raw": pdf.raw,
                    "mimetype": pdf.mimetype or "application/pdf"}, None
        if pdf_values and pdf_values.get("raw"):
            return {"name": pdf_values["name"], "raw": pdf_values["raw"],
                    "mimetype": pdf_values.get("mimetype")
                    or "application/pdf"}, None
        Send = self.env["account.move.send"]
        data = {self: {"pdf_report": Send._get_default_pdf_report_id(self)}}
        Send._prepare_invoice_pdf_report(data)
        values = data[self]["pdf_attachment_values"]
        return {"name": values["name"], "raw": values["raw"],
                "mimetype": values["mimetype"]}, data

    def _peppol_link_invoice_pdf(self, to_link):
        """Link a PDF ``_peppol_invoice_pdf`` rendered, as Send & Print links
        its own: the invoice keeps the very PDF its e-invoice carries, and a
        later send embeds that one rather than a new rendering.

        As superuser, like the message itself: the sender has passed
        ``_peppol_check_send_access``, and an EDI Manager may send an invoice
        they cannot write. A failure here is logged, never raised: the
        e-invoice is already on its way, and posting with auto-send must not
        stop over the copy kept on the invoice."""
        self.ensure_one()
        if not to_link or self.invoice_pdf_report_id:
            return
        try:
            with self.env.cr.savepoint():
                self.env["account.move.send"].sudo()._link_invoice_documents(
                    {self.sudo(): to_link[self]})
        except Exception:  # noqa: BLE001 - see the docstring
            _logger.exception(
                "Could not keep the Peppol invoice PDF on %s", self.name)

    def _peppol_attachments_to_embed(self, attachments=None, pdf_raw=None,
                                     removed=None):
        """Split the files offered for embedding, besides the invoice PDF,
        into (accepted, skipped).

        Offered are the invoice's extra attachments
        (``account.move.send._get_invoice_extra_attachments``: a module that
        adds a document to every sent invoice, a CMR say, overrides it, so the
        document reaches the e-invoice whether it is sent from Send & Print,
        the button or on posting) plus ``attachments``, the files the user
        added in Send & Print.

        The invoice's own PDF is not among them, though core lists it among
        the extras: ``_peppol_invoice_pdf`` supplies it and ``_peppol_emit``
        puts it first. A copy of it (``pdf_raw`` is the one about to be
        embedded when it is not linked) is recognised by content and left
        out, as is any second copy of one file.

        ``removed`` is ``(ids, names)`` of the extras the user took out in
        Send & Print (rows core keeps with ``skip``); they stay out, matched
        by id or by name as core's ``_get_mail_params`` leaves them out of
        the e-mail. The button and posting have no dialog and pass none.

        Only non-empty files of the MIME types Peppol BIS 3 allows in
        ``mimeCode`` are accepted (core's ``SUPPORTED_FILE_TYPES``), and none
        when the partner's format does not embed attachments.
        """
        self.ensure_one()
        Attachment = self.env["ir.attachment"]
        if attachments:
            # Send & Print runs on the move in sudo, and a union takes the
            # environment of its first operand: without this, any attachment
            # id put in the wizard's list would be read and sent as superuser.
            attachments.with_env(self.env(su=False)).check_access("read")
        extras = self.env["account.move.send"]._get_invoice_extra_attachments(
            self)
        if removed:
            removed_ids, removed_names = removed
            extras = extras.filtered(
                lambda a: a.id not in removed_ids
                and a.name not in removed_names)
        offered = (
            extras | (attachments or Attachment)
        ) - self.invoice_pdf_report_id - self.ubl_cii_xml_id
        seen = {self.invoice_pdf_report_id.checksum} - {False}
        if pdf_raw:
            seen.add(Attachment._compute_checksum(pdf_raw))
        unique = Attachment
        for attachment in offered:
            if attachment.checksum and attachment.checksum in seen:
                continue
            seen.add(attachment.checksum)
            unique |= attachment
        formats = self.env["res.partner"]._get_ubl_cii_formats_info()
        if not formats.get(self._peppol_edi_format(), {}).get("embed_attachments"):
            return Attachment, unique
        # An empty file would leave an empty EmbeddedDocumentBinaryObject,
        # which PEPPOL-EN16931-R008 (no empty elements) rejects.
        accepted = unique.filtered(
            lambda a: a.mimetype in SUPPORTED_FILE_TYPES and a.file_size)
        return accepted, unique - accepted

    def _peppol_embed_attachments(self, xml_bytes, attachments, invoice_pdf=None):
        """Return the UBL with each attachment inserted as a
        ``cac:AdditionalDocumentReference`` (BG-24), in the given order, the
        invoice PDF (``invoice_pdf``, a dict from ``_peppol_invoice_pdf``)
        first.

        The node is the one core builds in ``account.move.send.
        _postprocess_invoice_ubl_xml``, ``cbc:DocumentTypeCode`` on the PDF
        included where the builder gives one; that method cannot be called
        as is, because it reads the wizard's data and filters the extras by
        its own rules. The ``cbc:ID`` (BT-122) is the file name, made unique
        when two files share one.
        """
        self.ensure_one()
        documents = [
            {"name": a.name, "raw": a.raw, "mimetype": a.mimetype}
            for a in attachments
        ]
        if invoice_pdf:
            documents.insert(0, dict(invoice_pdf, invoice_pdf=True))
        if not documents:
            return xml_bytes
        tree = etree.fromstring(xml_bytes)
        anchors = ATTACHMENT_ANCHORS.get(etree.QName(tree).localname, ())
        anchor = next((child for child in tree
                       if etree.QName(child).localname in anchors), None)
        if anchor is None:
            raise UserError(_(
                "The attachments could not be added to the Peppol document "
                "of %s: it has no AccountingSupplierParty.", self.name))
        index = tree.index(anchor)
        builder = self._peppol_builder()
        vals = {"invoice": self}
        builder._add_invoice_config_vals(vals)
        nsmap = builder._get_document_nsmap(vals)
        used = {
            (node.findtext("{*}ID") or "").strip()
            for node in tree.findall("{*}AdditionalDocumentReference")
        }
        type_code = builder._get_document_type_code_node(self, vals)
        for document in documents:
            doc_id, n = document["name"], 1
            while doc_id in used:
                n += 1
                doc_id = f"{document['name']} ({n})"
            used.add(doc_id)
            node = dict_to_xml({
                "_tag": "cac:AdditionalDocumentReference",
                "cbc:ID": {"_text": doc_id},
                "cbc:DocumentTypeCode": (
                    type_code if document.get("invoice_pdf") else None),
                "cac:Attachment": {
                    "cbc:EmbeddedDocumentBinaryObject": {
                        "_text": base64.b64encode(document["raw"]).decode(),
                        "mimeCode": document["mimetype"],
                        "filename": document["name"],
                    },
                },
            }, nsmap=nsmap)
            tree.insert(index, node)
            index += 1
        return etree.tostring(
            cleanup_xml_node(tree), xml_declaration=True, encoding="UTF-8")

    def _peppol_max_payload_size(self, provider):
        """Largest UBL, in bytes, the given transport accepts. Overridden by
        provider modules whose access point documents its limit."""
        return PEPPOL_DEFAULT_MAX_PAYLOAD

    def _peppol_check_payload_size(self, xml_bytes, provider):
        limit = self._peppol_max_payload_size(provider)
        if limit and len(xml_bytes) > limit:
            raise UserError(_(
                "The Peppol document of %(name)s is %(size).1f MB with its "
                "attachments, over the %(limit).1f MB the access point "
                "accepts. Remove or shrink attachments and send it again.",
                name=self.name,
                size=len(xml_bytes) / 1e6,
                limit=limit / 1e6,
            ))

    # ------------------------------------------------------------------
    # Emit
    # ------------------------------------------------------------------

    def _peppol_check_send_access(self):
        """Who may have a Peppol message recorded for this move: anyone who
        may edit it, and an EDI Manager — who could create the message
        anyway — on any move they may read. Both checks include the move's
        company record rules."""
        if self.env.user.has_group("edi_base.group_edi_manager"):
            self.check_access("read")
        else:
            self.check_access("write")

    def _peppol_emit(self, queue_send=True, raise_on_error=True,
                     attachments=None, pdf_values=None, removed=None):
        """Generate the BIS3 UBL and create the outbound edi.message in
        state='ready'. When ``queue_send``, also dispatch it via the provider
        transport hook; otherwise leave it for manual send.

        The invoice's PDF is embedded first, then its extra attachments;
        ``attachments`` adds the files chosen in Send & Print, and
        ``pdf_values`` is the PDF Send & Print has just rendered and not yet
        linked (see ``_peppol_invoice_pdf``), and ``removed`` the extras the
        user took out there (see ``_peppol_attachments_to_embed``). The
        message keeps the very document that is sent.

        Generation failures propagate when ``raise_on_error`` (default);
        auto-trigger callers pass False to log + continue across a batch.
        """
        self.ensure_one()
        # Posting with auto-send on, or Send & Print, is an accountant's
        # action, and an accountant need not hold EDI Manager rights: the
        # edi.message left behind is the transport's bookkeeping. So the
        # message side runs as superuser, once the user has shown they may
        # write this very move (its ACL and its company record rule).
        self._peppol_check_send_access()
        # Re-send reuses the single outbound message for this move: one
        # invoice, one Peppol message (its message_id is the stable UBL
        # cbc:ID), whatever was tried before. Guard against
        # clobbering an in-flight send (double-click / concurrent auto-post):
        # if the existing message is already queued or sent, don't touch it.
        msg = self.sudo().peppol_message_ids.filtered(
            lambda m: m.direction == "out"
        )[:1]
        if msg and msg.state == "done" and not msg.is_test_mode:
            # Delivered on the production network: a second transmission is
            # a second invoice at the customer. A correction is a credit
            # note, not a re-send. (Delivered from a sandbox, it never
            # reached anyone, so it may go again — to production now.)
            if raise_on_error:
                raise UserError(
                    _(
                        "%(name)s was already delivered via Peppol (%(msg)s). "
                        "Correct it with a credit note instead of sending it "
                        "again.",
                        name=self.name,
                        msg=msg.name,
                    )
                )
            return msg
        if msg and msg.state in ("queued", "sent"):
            if raise_on_error:
                raise UserError(
                    _(
                        "A Peppol document for %(name)s is already being sent "
                        "(status: %(state)s). Manage it from the linked EDI "
                        "message before re-sending.",
                        name=self.name,
                        state=msg.state,
                    )
                )
            return msg

        provider = self._peppol_provider()
        try:
            xml_bytes, filename = self._peppol_generate_ubl()
            invoice_pdf, pdf_to_link = self._peppol_invoice_pdf(pdf_values)
            embedded, skipped = self._peppol_attachments_to_embed(
                attachments, pdf_raw=invoice_pdf["raw"], removed=removed)
            xml_bytes = self._peppol_embed_attachments(
                xml_bytes, embedded, invoice_pdf=invoice_pdf)
            # Measured as stored, and so as sent: _store_xml re-indents.
            xml_bytes = self.env["edi.message"]._beautify_xml(xml_bytes)
            self._peppol_check_payload_size(
                xml_bytes if isinstance(xml_bytes, bytes)
                else xml_bytes.encode("utf-8"), provider)
        except Exception as error:
            if raise_on_error:
                raise
            _logger.exception(
                "Error generating Peppol BIS3 for invoice %s", self.name
            )
            self._peppol_report_auto_send_failure(error)
            return False

        xml_str = (
            xml_bytes.decode("utf-8")
            if isinstance(xml_bytes, bytes)
            else xml_bytes
        )
        if msg:
            # Generated again, it goes where a new message would: through the
            # transport and in the mode (test / production) in force now, not
            # the ones of the first attempt — or a document once prepared in
            # a sandbox could never reach production.
            msg.write(
                {
                    "name": filename,
                    "state": "ready",
                    "error_message": False,
                    "blocking_level": False,
                    "provider": provider,
                    "provider_mode": msg._edi_default_provider_mode(provider),
                }
            )
        else:
            msg = self.env["edi.message"].sudo().create(
                {
                    "name": filename,
                    "direction": "out",
                    "provider": provider,
                    "doc_family": "peppol",
                    "state": "ready",
                    "external_id": self.name,
                    "peppol_move_id": self.id,
                    "company_id": self.company_id.id,
                }
            )
        # Store the raw UBL — NO biztalk envelope (Peppol routing is inside
        # the document). message_type/message_id/etc. are computed from it.
        msg._store_xml(xml_str, filename=filename)
        if queue_send:
            self.sudo()._peppol_send(msg)
        self._peppol_link_invoice_pdf(pdf_to_link)

        link = Markup(
            '<a href="#" data-oe-model="edi.message" data-oe-id="%d">%s</a>'
        ) % (msg.id, escape(msg.name))
        # One whole sentence per document kind: Slovak and Czech inflect the
        # participle by the noun's gender (faktúra odoslaná, dobropis
        # odoslaný), so a translated "%(kind)s sent" cannot be right for both.
        if self.move_type == "out_refund":
            body = _("Credit note sent via Peppol: %(link)s (%(state)s).")
        else:
            body = _("Invoice sent via Peppol: %(link)s (%(state)s).")
        body = Markup(body) % {
            "link": link,
            "state": _("queued") if queue_send else _("awaiting manual send"),
        }
        body += Markup("<br/>") + escape(_("Attached: %s", ", ".join(
            [invoice_pdf["name"]] + embedded.mapped("name"))))
        if skipped:
            # Peppol BIS 3 allows a short list of file types (and a format
            # may embed none); what stays out is said aloud, not dropped.
            body += Markup("<br/>") + escape(_(
                "Not attached (not allowed in this e-invoice): %s",
                ", ".join(skipped.mapped("name"))))
        self.message_post(body=body)
        return msg

    def _peppol_report_auto_send_failure(self, error):
        """Say on the invoice that its automatic Peppol send failed, and
        leave the responsible person a To-Do: an invoice that is posted and
        silently not e-invoiced looks exactly like one that was."""
        self.ensure_one()
        try:
            self.message_post(body=_(
                "Not sent via Peppol: the e-invoice could not be generated. "
                "%(error)s Correct it and send it again with Send.",
                error=str(error)))
            self.activity_schedule(
                "mail.mail_activity_data_warning",
                summary=_("Peppol e-invoice not sent"),
                note=str(error),
                user_id=(self.invoice_user_id or self.env.user).id,
            )
        except Exception:
            _logger.exception(
                "Could not report the Peppol failure on invoice %s", self.name)

    # ------------------------------------------------------------------
    # Auto-send resolution + hooks
    # ------------------------------------------------------------------

    def _peppol_auto_send(self):
        """The company's opt-in (Settings > EDI). Off by default, so the
        manual button is the default flow."""
        return self.company_id.sudo().peppol_auto_send

    def write(self, vals):
        res = super().write(vals)
        if vals.get("partner_id"):
            self._peppol_supplier_chosen()
        return res

    def _peppol_supplier_chosen(self):
        """The message a vendor bill came from names the bill's supplier, and
        stops warning once there is one."""
        bills = self.filtered(
            lambda m: m.move_type in ("in_invoice", "in_refund") and m.partner_id)
        # sudo: whoever edits the bill need not be an EDI manager.
        for msg in bills.sudo().peppol_message_ids.filtered(
                lambda m: m.direction == "in" and m.state == "done"):
            if msg.partner_id != msg.peppol_move_id.partner_id:
                msg._peppol_follow_bill(msg.peppol_move_id)

    def _edi_send_companions(self):
        """The e-invoice goes out with the EDI invoice message. For an EDI
        order *Send* opens the EDI dialog instead of Send & Print, so without
        this a customer who takes both got the EDI message alone unless the
        company sends e-invoices on posting. A failure is reported on the
        invoice, as on posting, and does not hold the EDI message back."""
        res = super()._edi_send_companions()
        for move in self:
            if move._peppol_is_eligible() and not move._peppol_outbound_taken():
                move._peppol_emit(queue_send=True, raise_on_error=False)
        return res

    def action_post(self):
        res = super().action_post()
        for move in self.filtered(lambda m: m._peppol_is_eligible()):
            if move._peppol_auto_send():
                move._peppol_emit(queue_send=True, raise_on_error=False)
        for move in self.filtered(lambda m: m._peppol_auto_send()):
            route, reason = move._peppol_route()
            if route == "blocked":
                # Would have gone out on its own; say so rather than let a
                # missing address pass for a sent e-invoice.
                move.message_post(body=_("Not sent via Peppol: %s", reason))
        return res

    # ------------------------------------------------------------------
    # Reset to draft / cancel
    # ------------------------------------------------------------------

    def _peppol_outbound_taken(self):
        """The outbound message of this invoice that is on its way or at the
        customer, or an empty recordset: queued, accepted by the access point,
        or delivered. While there is one the e-invoice is not offered again.

        Delivered from a sandbox does not count, that document reached nobody
        and may still go to production; nor does one withdrawn or failed."""
        self.ensure_one()
        return self.sudo().peppol_message_ids.filtered(
            lambda m: m.direction == "out" and (
                m.state in ("queued", "sent")
                or (m.state == "done" and not m.is_test_mode))
        )[:1]

    def _peppol_transmitted(self):
        """The outbound message that keeps this posted invoice posted: handed
        to the production network, from which there is no recall."""
        self.ensure_one()
        if (self.state != "posted"
                or self.move_type not in ("out_invoice", "out_refund")):
            return self.env["edi.message"]
        return self.sudo().peppol_message_ids.filtered(
            lambda m: m.direction == "out"
            and m.state in ("sent", "done")
            and not m.is_test_mode
        )[:1]

    @api.depends("peppol_message_ids.state", "peppol_message_ids.direction",
                 "peppol_message_ids.is_test_mode")
    def _compute_show_reset_to_draft_button(self):
        """No button where ``_peppol_refuse_if_transmitted`` would refuse."""
        super()._compute_show_reset_to_draft_button()
        for move in self:
            if move.show_reset_to_draft_button and move._peppol_transmitted():
                move.show_reset_to_draft_button = False

    def _check_draftable(self):
        """Reset to draft, and with it Cancel (``button_cancel`` resets a
        posted entry first) and deleting a posted one, all come here."""
        super()._check_draftable()
        self._peppol_refuse_if_transmitted()
        self._peppol_withdraw_unsent()
        self._peppol_drop_sandbox_sent()

    def _peppol_refuse_if_transmitted(self):
        """A posted invoice whose e-invoice the access point has taken stays
        posted.

        Peppol has no recall: ``sent`` (accepted by the access point, on its
        way) and ``done`` (delivered) are at the customer or will be. Taking
        the invoice back in Odoo alone would leave the customer holding an
        invoice the books no longer have. A sandbox transmission reached
        nobody, so it holds nothing back. A transmission that failed
        (``error``) did not reach the customer either, and its invoice may be
        corrected and sent again."""
        states = dict(
            self.env["edi.message"]._fields["state"]._description_selection(
                self.env))
        for move in self:
            gone = move._peppol_transmitted()
            if gone:
                raise UserError(_(
                    "%(name)s cannot be reset to draft or cancelled: its "
                    "e-invoice %(msg)s has been handed to the Peppol network "
                    "(%(state)s), and an e-invoice cannot be recalled. "
                    "Correct it with a credit note.",
                    name=move.display_name,
                    msg=gone.name,
                    state=states.get(gone.state, gone.state),
                ))

    def _peppol_withdraw_unsent(self):
        """Cancel the e-invoices of these invoices that have not left yet, so
        that the send cron (or a job) does not deliver an invoice that was
        just taken back — or, after an edit and a new posting, the version
        from before the edit.

        The rows are locked first, as ``edi.message.action_cancel`` does, and
        the sender locks them too (``_edi_claim_for_send``): an e-invoice
        being transmitted at this moment refuses the reset rather than going
        out under a cancelled message.

        A failed send that never reached the provider (``error`` with no
        provider id) is withdrawn as well: a job runner retries those
        (GRiT), and a retry whose transaction began before this reset would
        still read the invoice as posted. Writing the row is what makes that
        retry's lock fail instead. The error text stays on the message."""
        messages = self.filtered(
            lambda m: m.move_type in ("out_invoice", "out_refund")
        ).sudo().peppol_message_ids.filtered(
            lambda m: m.direction == "out"
            and m.state in ("draft", "ready", "queued", "error")
            and not m._edi_was_transmitted()
        )
        if not messages:
            return
        try:
            messages.lock_for_update(allow_referencing=True)
        except LockError:
            raise UserError(_(
                "The e-invoice of this invoice is being sent right now. Try "
                "again in a moment; if it has gone, correct the invoice with "
                "a credit note."
            )) from None
        # Locked without a serialization failure, the rows are as this
        # transaction read them: one the sender changed meanwhile raises
        # instead, and the request is retried on what it wrote.
        messages._edi_cancel(
            reason=_("The invoice was reset to draft or cancelled."))

    def _peppol_drop_sandbox_sent(self):
        """Stop following the sandbox transmissions of these invoices.

        One still ``sent`` would otherwise count as on its way, and the
        invoice, edited and posted again, could not be sent until the sandbox
        reported a delivery that matters to nobody."""
        messages = self.filtered(
            lambda m: m.move_type in ("out_invoice", "out_refund")
        ).sudo().peppol_message_ids.filtered(
            lambda m: m.direction == "out" and m.state == "sent"
            and m.is_test_mode
        )
        if not messages:
            return
        try:
            messages.lock_for_update(allow_referencing=True)
        except LockError:
            raise UserError(_(
                "The e-invoice of this invoice is being updated right now. "
                "Try again in a moment."
            )) from None
        messages.write({"state": "cancelled"})
        for message in messages:
            message.message_post(body=_(
                "The invoice was reset to draft or cancelled. This document "
                "went to a test environment only and is no longer followed."))

    def action_peppol_send(self):
        """Emit + queue a Peppol BIS3 document for posted customer invoices
        and credit notes, without the Send dialog. No button calls it: in the
        interface an e-invoice goes out through Send (``account.move.send``)
        or on posting. Kept for server actions and custom code."""
        for move in self:
            if not move._peppol_is_eligible():
                raise UserError(
                    _(
                        "%s is not eligible for Peppol sending: it must be a "
                        "posted customer invoice/credit note, a Peppol "
                        "transport provider must be installed, and both your "
                        "company and the customer must have a Peppol address "
                        "(EAS + endpoint) configured.",
                        move.display_name,
                    )
                )
            move._peppol_emit(queue_send=True)

    # ------------------------------------------------------------------
    # Outbound business Invoice Response (buyer accepts/rejects/disputes a
    # received vendor bill)
    # ------------------------------------------------------------------

    def _peppol_source_invoice_message(self):
        """The inbound Peppol Invoice/CreditNote ``edi.message`` this vendor
        bill was created from (carries the supplier's endpoint + invoice id)."""
        self.ensure_one()
        return self.sudo().peppol_message_ids.filtered(
            lambda m: m.direction == "in"
            and m.message_type in ("Invoice", "CreditNote")
        )[:1]

    def _peppol_ir_can_respond(self):
        """True if this is a vendor bill received via Peppol for which we can
        send an Invoice Response back to the supplier."""
        self.ensure_one()
        if self.move_type not in ("in_invoice", "in_refund"):
            return False
        if not self._peppol_provider():
            return False
        if not self._peppol_source_invoice_message():
            return False
        if not self._peppol_partner_addressable(self.partner_id):
            return False
        if not self._peppol_partner_addressable(self.company_id.partner_id):
            return False
        return True

    def _peppol_build_invoice_response(self, code, reason_clarifications=None,
                                       note=None):
        """Build the UBL ApplicationResponse (Peppol Invoice Response,
        invoice_response:3) for this vendor bill. Returns (xml_str, response_id).

        We are the buyer: SenderParty = our company, ReceiverParty = the
        supplier; DocumentReference/ID = the supplier's invoice number.
        """
        self.ensure_one()
        company = self.company_id
        buyer = company.partner_id.commercial_partner_id
        seller = self.partner_id.commercial_partner_id
        src = self._peppol_source_invoice_message()

        invoice_id = (
            (src.message_id if src else False)
            or self.ref
            or self.payment_reference
            or self.name
            or ""
        )
        supplier_endpoint = (
            (src.sender_gln if src else False) or seller.peppol_endpoint or ""
        )
        supplier_eas = seller.peppol_eas or "0245"
        buyer_endpoint = buyer.peppol_endpoint or ""
        buyer_eas = buyer.peppol_eas or "0245"
        doc_type_code = "381" if self.move_type == "in_refund" else "380"
        response_id = str(uuid.uuid4())
        issue_date = fields.Date.to_string(fields.Date.context_today(self))

        status_blocks = ""
        for cl in (reason_clarifications or self.env["edi.peppol.clarification"]):
            status_blocks += (
                "<cac:Status>"
                '<cbc:StatusReasonCode listID="%s">%s</cbc:StatusReasonCode>'
                "<cbc:StatusReason>%s</cbc:StatusReason>"
                "</cac:Status>"
            ) % (
                _xe(cl.list_identifier or "OPStatusReason"),
                _xe(cl.code),
                _xe(cl.name),
            )
        if note:
            status_blocks += (
                "<cac:Status><cbc:StatusReason>%s</cbc:StatusReason></cac:Status>"
                % _xe(note)
            )

        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<ApplicationResponse xmlns="%(ns)s" xmlns:cac="%(cac)s" '
            'xmlns:cbc="%(cbc)s">'
            "<cbc:CustomizationID>%(cust)s</cbc:CustomizationID>"
            "<cbc:ProfileID>%(prof)s</cbc:ProfileID>"
            "<cbc:ID>%(rid)s</cbc:ID>"
            "<cbc:IssueDate>%(date)s</cbc:IssueDate>"
            "<cac:SenderParty>"
            '<cbc:EndpointID schemeID="%(beas)s">%(bend)s</cbc:EndpointID>'
            "<cac:PartyLegalEntity>"
            "<cbc:RegistrationName>%(bname)s</cbc:RegistrationName>"
            "</cac:PartyLegalEntity>"
            "</cac:SenderParty>"
            "<cac:ReceiverParty>"
            '<cbc:EndpointID schemeID="%(seas)s">%(send)s</cbc:EndpointID>'
            "<cac:PartyLegalEntity>"
            "<cbc:RegistrationName>%(sname)s</cbc:RegistrationName>"
            "</cac:PartyLegalEntity>"
            "</cac:ReceiverParty>"
            "<cac:DocumentResponse>"
            "<cac:Response><cbc:ResponseCode>%(code)s</cbc:ResponseCode>"
            "%(status)s</cac:Response>"
            "<cac:DocumentReference><cbc:ID>%(inv)s</cbc:ID>"
            "<cbc:DocumentTypeCode>%(dtc)s</cbc:DocumentTypeCode>"
            "</cac:DocumentReference>"
            "</cac:DocumentResponse>"
            "</ApplicationResponse>"
        ) % {
            "ns": UBL_APPRESPONSE_NS,
            "cac": CAC_NS,
            "cbc": CBC_NS,
            "cust": CUSTOMIZATION_INVOICE_RESPONSE,
            "prof": PROFILE_INVOICE_RESPONSE,
            "rid": response_id,
            "date": issue_date,
            "beas": _xe(buyer_eas),
            "bend": _xe(buyer_endpoint),
            "bname": _xe(buyer.name or ""),
            "sname": _xe(seller.name or ""),
            "seas": _xe(supplier_eas),
            "send": _xe(supplier_endpoint),
            "code": _xe(code),
            "status": status_blocks,
            "inv": _xe(invoice_id),
            "dtc": doc_type_code,
        }
        return xml, response_id

    def _peppol_emit_invoice_response(self, code, reason_clarifications=None,
                                      note=None, queue_send=True):
        """Generate a Peppol Invoice Response for this vendor bill and dispatch
        it back to the supplier via the transport provider."""
        self.ensure_one()
        if not self._peppol_ir_can_respond():
            raise UserError(
                _(
                    "%s cannot be responded to via Peppol: it must be a vendor "
                    "bill received over Peppol, with both parties Peppol-"
                    "addressable and a transport provider installed.",
                    self.display_name,
                )
            )
        # Peppol requires a clarification when rejecting / querying /
        # conditionally accepting — enforce it here too (not only in the
        # wizard) so direct API calls can't emit a schematron-invalid response.
        if code in ("RE", "UQ", "CA") and not (reason_clarifications or note):
            raise UserError(
                _(
                    "A reason (coded clarification or free text) is required "
                    "when the Invoice Response is Rejected, Under query or "
                    "Conditionally accepted."
                )
            )
        xml, response_id = self._peppol_build_invoice_response(
            code, reason_clarifications, note
        )
        filename = "invoice_response_%s.xml" % response_id
        # As in _peppol_emit: the message is bookkeeping, the move is what
        # the user must be allowed to touch.
        self._peppol_check_send_access()
        msg = self.env["edi.message"].sudo().create(
            {
                "name": filename,
                "direction": "out",
                "provider": self._peppol_provider(),
                "doc_family": "peppol",
                "state": "ready",
                "external_id": self.ref or self.name,
                "peppol_move_id": self.id,
                "company_id": self.company_id.id,
            }
        )
        msg._store_xml(xml, filename=filename)
        if queue_send:
            self.sudo()._peppol_send(msg)

        self.peppol_ir_sent_status = code
        label = dict(self._fields["peppol_ir_sent_status"].selection).get(
            code, code
        )
        link = Markup(
            '<a href="#" data-oe-model="edi.message" data-oe-id="%d">%s</a>'
        ) % (msg.id, escape(msg.name))
        self.message_post(
            body=Markup(
                _(
                    "Peppol Invoice Response sent: <strong>%(label)s</strong> "
                    "(%(code)s) — %(link)s."
                )
            )
            % {"label": label or "", "code": code, "link": link},
        )
        return msg

    def action_peppol_invoice_response(self):
        """Open the wizard to send a Peppol Invoice Response for this vendor
        bill."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Peppol Invoice Response"),
            "res_model": "edi.peppol.invoice.response.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_move_id": self.id},
        }
