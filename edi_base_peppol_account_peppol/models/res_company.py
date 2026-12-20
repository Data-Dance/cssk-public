"""Which companies Odoo's own Peppol service must leave alone.

A Peppol address can be registered with one access point only. On 18.0
``edi_base_peppol`` sends through an EDI provider for every company of the
database as soon as a transport such as ePošťák is installed, and the company is
registered there; registering it with Odoo's service as well would put the same
address on two access points: the second registration fails, or takes the
company's incoming invoices away from the first.
"""

from odoo import _, models
from odoo.exceptions import UserError


class ResCompany(models.Model):
    _inherit = "res.company"

    def _peppol_edi_provider_name(self):
        """Name of the EDI provider this company e-invoices through, or ``""``
        when Odoo's Peppol service is free to serve it."""
        self.ensure_one()
        provider = self.env["account.move"]._peppol_provider()
        if not provider:
            return ""
        labels = dict(self.env["edi.message"]._selection_provider())
        return labels.get(provider) or _("an EDI provider")

    def _peppol_edi_guard_message(self):
        """Why Odoo's Peppol registration is refused for this company, or
        ``""`` when it is not."""
        self.ensure_one()
        provider = self._peppol_edi_provider_name()
        if not provider:
            return ""
        return _(
            "%(company)s e-invoices through %(provider)s (Settings > EDI), so "
            "its Peppol address is registered there. Registering it with "
            "Odoo's Peppol service as well would put the same address on two "
            "access points. To move to Odoo's service, first uninstall the "
            "provider's Peppol module.",
            company=self.display_name,
            provider=provider,
        )

    def _peppol_edi_guard(self):
        """Refuse Odoo's Peppol registration for a company served by an EDI
        provider."""
        for company in self:
            message = company._peppol_edi_guard_message()
            if message:
                raise UserError(message)

    def _peppol_create_connection(self, peppol_identifier, auth_token=None):
        # Also reached from the identity provider's callback, past the wizard.
        self._peppol_edi_guard()
        return super()._peppol_create_connection(peppol_identifier, auth_token=auth_token)
