"""What the ePošťák mailbox carries."""

from odoo import api, models


class EdiMessage(models.Model):
    _inherit = "edi.message"

    @api.model
    def _peppol_only_providers(self):
        return super()._peppol_only_providers() + ["epostak"]
