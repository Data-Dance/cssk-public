from odoo import _, models
from odoo.exceptions import UserError


class AccountMoveSendWizard(models.TransientModel):
    _inherit = "account.move.send.wizard"

    def _compute_sending_method_checkboxes(self):
        """Once the e-invoice has gone, its method stays in the list greyed
        out and says why, as ``account_peppol`` does with its own: the dialog
        is still good for an e-mail, and nothing suggests that the e-invoice
        would go out a second time."""
        super()._compute_sending_method_checkboxes()
        for wizard in self:
            checkboxes = wizard.sending_method_checkboxes or {}
            checkbox = checkboxes.get("edi_peppol")
            if not checkbox or not wizard.move_id._peppol_outbound_taken():
                continue
            wizard.sending_method_checkboxes = {
                **checkboxes,
                "edi_peppol": {
                    **checkbox,
                    "checked": False,
                    "readonly": True,
                    "label": _("%(method)s: already submitted, status: %(status)s",
                               method=checkbox["label"],
                               status=wizard.move_id.peppol_status),
                },
            }

    def action_send_and_print(self, allow_fallback_pdf=False):
        """A dialog opened before the e-invoice went out (another tab, a
        colleague) still has it ticked: say so rather than skip it."""
        self.ensure_one()
        if ("edi_peppol" in (self.sending_methods or ())
                and self.move_id._peppol_outbound_taken()):
            raise UserError(_(
                "The e-invoice of %(name)s has been submitted in the meantime "
                "(status: %(status)s). Close this window and open Send again.",
                name=self.move_id.display_name,
                status=self.move_id.peppol_status))
        return super().action_send_and_print(
            allow_fallback_pdf=allow_fallback_pdf)
