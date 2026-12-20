from odoo import models

# Odoo's "you can send this via Peppol" prompts, which lead to its registration.
ACTIVATION_ALERTS = ("account_peppol_what_is_peppol", "account_peppol_partner_want_peppol")


class AccountMoveSend(models.AbstractModel):
    _inherit = "account.move.send"

    def _get_alerts(self, moves, moves_data):
        alerts = super()._get_alerts(moves, moves_data)
        companies = moves.company_id
        if companies and all(c._peppol_edi_provider_name() for c in companies):
            for key in ACTIVATION_ALERTS:
                alerts.pop(key, None)
        return alerts
