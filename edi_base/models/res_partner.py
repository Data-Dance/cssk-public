from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    edi_auto_send_override = fields.Boolean(
        string="Override EDI auto-send",
        help="Enable per-message-type overrides of the global auto-send "
        "configuration for this customer/vendor. When off (the default), "
        "outbound EDI messages follow the global ir.config_parameter "
        "values. When on, each provider module exposes per-message-type "
        "Selection fields (`always` / `never` / `default`) that take "
        "precedence over the global setting for this commercial partner.",
    )

    edi_invoice_channel = fields.Selection(
        [
            ("edi", "EDI message only"),
            ("peppol", "E-invoice (Peppol) only"),
            ("both", "EDI message and e-invoice"),
            ("self_billed", "Invoiced by the customer (self-billing)"),
        ],
        string="Invoice Exchange",
        help="How this customer's invoices and credit notes are exchanged "
        "electronically. Empty: an invoice of an EDI order goes out as an EDI "
        "message, and as an e-invoice where the company's Peppol settings "
        "say so.\n"
        "EDI message only: never an e-invoice.\n"
        "E-invoice (Peppol) only: no EDI invoice message, also for an EDI "
        "order.\n"
        "EDI message and e-invoice: both, with the same number and data.\n"
        "Invoiced by the customer: the customer issues the invoice in our "
        "name (self-billing) and sends it to us, so nothing is sent from "
        "here: no e-invoice, no EDI message, no email.\n"
        "Set on the company; its addresses and contacts follow it.",
    )

    def _edi_invoice_channel(self):
        """The invoice exchange chosen for this contact's company, or
        ``False``. Read from the commercial partner: an invoice address or a
        delivery place has no channel of its own."""
        self.ensure_one()
        return self.commercial_partner_id.edi_invoice_channel or False

    def _edi_resolve_auto_send(self, override_field_name, config_param):
        """Generic resolver used by all provider auto-send helpers.

        Reads the per-partner Selection override (`always` / `never` /
        `default`) from the commercial partner, cascading. When the
        override is `default` (or `edi_auto_send_override` is off on the
        commercial partner), falls through to the global ir.config_parameter.
        """
        self.ensure_one()
        cp = self.commercial_partner_id
        if cp.edi_auto_send_override and override_field_name in cp._fields:
            override = getattr(cp, override_field_name)
            if override == "always":
                return True
            if override == "never":
                return False
        return (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param(config_param, "True")
            .lower()
            not in ("0", "false")
        )
