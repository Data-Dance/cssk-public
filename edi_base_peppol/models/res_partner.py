"""The contact's invoice delivery channel, with the e-invoice as one option.

Odoo's ``invoice_sending_method`` is the channel the Send & Print wizard uses.
**17.0 has no such field** (it is 18.0+ core), so it is declared here with
18.0's definition, company-dependent, plus ours; on the way to 18.0 core's
definition takes over the same name and the values stay. It gains ``edi_peppol``: an e-invoice through the Peppol access point of an
installed EDI provider (GRiT, Editel, ePošťák). The key is not ``peppol``,
which Odoo's own ``account_peppol`` (Peppol through Odoo's IAP service) adds to
the same field; the two must never be confused, or one invoice could leave
through two access points.

An explicit choice on the contact wins (``account.move._peppol_route``).
Choosing email for a business the Slovak mandate covers is allowed, since
there are exceptions, but the contact says what it means.
"""

from odoo import _, api, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    # 17.0: declared in full; 18.0's core field is ("manual", "email"),
    # company-dependent, which ``selection_add`` extends there.
    invoice_sending_method = fields.Selection(
        string="Invoice sending",
        selection=[
            ("manual", "Download"),
            ("email", "by Email"),
            ("edi_peppol", "by e-invoice (Peppol)"),
        ],
        company_dependent=True,
        help="How this customer's invoices go out. Empty: the company's "
             "default, which is an e-invoice where the Peppol scope says so.",
    )
    peppol_sending_warning = fields.Char(compute="_compute_peppol_sending_warning")
    # 17.0: core's EAS list lacks 0245, the Slovak participant scheme (it
    # arrives with 18.0's l10n_sk_peppol). A Peppol layer must be able to
    # store and address it; which partners get it is l10n_sk_ubl_bis3's call.
    peppol_eas = fields.Selection(
        selection_add=[("0245", "0245 - Slovakia DIČ (tax identification number)")],
        ondelete={"0245": "set null"},
    )

    # ------------------------------------------------------------------
    # 17.0: the format API 18.0+ core provides (``invoice_edi_format``,
    # ``_get_edi_builder(format)``, ``_get_ubl_cii_formats_info`` with its
    # ``on_peppol`` / ``embed_attachments`` flags) does not exist. These
    # answer the same three questions from 17.0's ``ubl_cii_format`` and
    # argument-less ``_get_edi_builder()``.
    # ------------------------------------------------------------------

    def _peppol_builder_for_format(self, edi_format):
        """The builder 17.0 core picks for ``edi_format``, or None."""
        self.ensure_one()
        if not edi_format:
            return None
        if edi_format == self.ubl_cii_format:
            return self._get_edi_builder()
        # _get_edi_builder() reads the partner's own format, so ask a draft
        # partner that has the other one.
        return self.new({"ubl_cii_format": edi_format})._get_edi_builder()

    def _peppol_is_peppol_format(self, edi_format):
        """Whether ``edi_format`` may go on the Peppol network: its builder
        is Peppol BIS 3 or a national variant of it (XRechnung, NLCIUS, the
        Slovak one...). Factur-X, a CII format, is not."""
        builder = self._peppol_builder_for_format(edi_format)
        return builder is not None and isinstance(
            builder, type(self.env["account.edi.xml.ubl_bis3"]))

    @api.model
    def _peppol_format_embeds_attachments(self, edi_format):
        """17.0 core embeds attachments for ``ubl_bis3`` only
        (``account.move.send._get_ubl_available_attachments``); a national
        BIS 3 variant named ``ubl_bis3_<country>`` does the same, as 18.0
        records for the Slovak one."""
        return bool(edi_format) and (
            edi_format == "ubl_bis3" or edi_format.startswith("ubl_bis3_"))

    def _peppol_edi_format(self):
        """The format to put on Peppol for this (commercial) partner: its
        own when that is a Peppol one, else the one 17.0 suggests for its
        country, else plain BIS 3."""
        self.ensure_one()
        edi_format = self.ubl_cii_format
        if self._peppol_is_peppol_format(edi_format):
            return edi_format
        suggested = self._get_ubl_cii_formats().get(self._deduce_country_code())
        if self._peppol_is_peppol_format(suggested):
            return suggested
        return "ubl_bis3"

    def _peppol_is_sk_business(self):
        """Whether the Slovak mandate counts this contact as a business.

        § 85o ods. 3 of the VAT Act (from 1. 1. 2027): a *taxable person*
        established in Slovakia — any business, VAT-registered or not, a
        sole trader included — or a non-taxable legal person. Odoo has no
        field for "taxable person", so any business identifier stands for
        it: a company, a VAT number, an IČO (company ID) or a DIČ. Only a
        contact with none of them is taken for a consumer.
        """
        partner = self.commercial_partner_id
        return bool(
            partner.is_company
            or partner.vat
            or partner.company_registry
            or ("l10n_sk_dic" in partner._fields and partner.l10n_sk_dic)
        )

    @api.depends_context("company")
    @api.depends("invoice_sending_method", "country_id", "is_company", "vat",
                 "company_registry")
    def _compute_peppol_sending_warning(self):
        company = self.env.company.sudo()
        mandate = (company.peppol_send_enabled and company.peppol_scope == "sk_mandate"
                   and company.account_fiscal_country_id.code == "SK")
        for partner in self:
            commercial = partner.commercial_partner_id
            in_mandate = (mandate and commercial.country_id.code == "SK"
                          and commercial._peppol_is_sk_business())
            method = partner.invoice_sending_method
            partner.peppol_sending_warning = _(
                "This customer is a Slovak business: from 1. 1. 2027 its invoices "
                "must be e-invoices, so sending them by email does not meet the "
                "mandate."
            ) if in_mandate and method and method != "edi_peppol" else False
