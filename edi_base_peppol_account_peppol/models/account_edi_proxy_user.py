from odoo import models


class AccountEdiProxyClientUser(models.Model):
    _inherit = "account_edi_proxy_client.user"

    def _register_proxy_user(self, company, proxy_type, edi_mode):
        # The lowest common step of every way into Odoo's Peppol service.
        if proxy_type == "peppol":
            company._peppol_edi_guard()
        return super()._register_proxy_user(company, proxy_type, edi_mode)

    def _peppol_register_sender_as_receiver(self):
        # A company already sending through Odoo would start receiving there
        # too: its incoming invoices would leave the EDI provider.
        self.company_id._peppol_edi_guard()
        return super()._peppol_register_sender_as_receiver()
