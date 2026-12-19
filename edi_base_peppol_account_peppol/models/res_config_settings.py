from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    peppol_edi_guard_message = fields.Char(
        compute="_compute_peppol_edi_guard_message",
        string="Peppol through an EDI provider",
        help="Set when the company e-invoices through an EDI provider: Odoo's "
        "own Peppol registration is then hidden and refused.")

    # The form's own switch, not the company's: it follows an unsaved toggle.
    @api.depends("company_id", "peppol_send_enabled")
    def _compute_peppol_edi_guard_message(self):
        for settings in self:
            settings.peppol_edi_guard_message = (
                settings.company_id._peppol_edi_guard_message(
                    send_enabled=settings.peppol_send_enabled))
