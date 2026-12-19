"""Which companies Odoo's own Peppol service must leave alone.

A Peppol address can be registered with one access point only. A company that
e-invoices through an EDI provider (``edi_base_peppol``: *Allow e-invoicing
via Peppol* on, and a transport such as ePošťák installed) is registered there,
so registering it with Odoo's service as well would put the same address on two
access points: the second registration fails, or takes the company's incoming
invoices away from the first.
"""

from odoo import _, models
from odoo.exceptions import UserError


class ResCompany(models.Model):
    _inherit = "res.company"

    def _peppol_edi_provider_name(self, send_enabled=None):
        """Name of the EDI provider this company e-invoices through, or ``""``
        when Odoo's Peppol service is free to serve it. ``send_enabled``
        stands in for the company's switch (an unsaved Settings form)."""
        self.ensure_one()
        if send_enabled is None:
            send_enabled = self.sudo().peppol_send_enabled
        move = self.env["account.move"]
        if not (send_enabled and move._peppol_transports()):
            return ""
        labels = dict(self.env["edi.message"]._selection_provider())
        return labels.get(move._peppol_chosen_transport()) or _("an EDI provider")

    def _peppol_edi_guard_message(self, send_enabled=None):
        """Why Odoo's Peppol registration is refused for this company, or
        ``""`` when it is not."""
        self.ensure_one()
        provider = self._peppol_edi_provider_name(send_enabled=send_enabled)
        if not provider:
            return ""
        return _(
            "%(company)s e-invoices through %(provider)s (Settings > EDI), so "
            "its Peppol address is registered there. Registering it with "
            "Odoo's Peppol service as well would put the same address on two "
            "access points. To move to Odoo's service, first turn off 'Allow "
            "e-invoicing via Peppol' for this company.",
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
