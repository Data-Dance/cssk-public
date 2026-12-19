"""Odoo's Peppol registration wizard, closed to a company served by an EDI
provider.

Opening the wizard is answered with a notification instead (the settings
button, the Send dialog's "activate" prompts, re-registration), because some of
those callers build the action while merely rendering, where an error would
break the dialog. Registering raises.
"""

from odoo import _, api, models


class PeppolRegistration(models.TransientModel):
    _inherit = "peppol.registration"

    def _peppol_edi_guarded_company(self):
        company = self.company_id
        if not company and self.env.context.get("default_company_id"):
            company = self.env["res.company"].browse(
                self.env.context["default_company_id"])
        return company or self.env.company

    def _action_open_peppol_form(self, reopen=True):
        message = self._peppol_edi_guarded_company()._peppol_edi_guard_message()
        if message:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": _("Odoo's Peppol service is not used here"),
                    "message": message,
                    "type": "warning",
                    "sticky": True,
                },
                # Callers add to it (the Send dialog's activation prompt).
                "context": {},
            }
        return super()._action_open_peppol_form(reopen=reopen)

    def button_register_peppol_participant(self, selected_auth=None):
        self._peppol_edi_guarded_company()._peppol_edi_guard()
        return super().button_register_peppol_participant(selected_auth=selected_auth)

    @api.model
    def _create_connection(self, peppol_identifier, db_uuid, company, auth_token=None):
        # Also reached from the identity provider's callback, past the wizard.
        company._peppol_edi_guard()
        return super()._create_connection(
            peppol_identifier, db_uuid, company, auth_token=auth_token)
