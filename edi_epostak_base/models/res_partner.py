from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    # 17.0: core's EAS list lacks 0245, the Slovak participant scheme every
    # ePošťák mailbox is addressed by (it arrives with 18.0's l10n_sk_peppol).
    # Declared here too, since this module does not depend on edi_base_peppol
    # or l10n_sk_ubl_bis3; Odoo merges the repeated selection_add.
    peppol_eas = fields.Selection(
        selection_add=[("0245", "0245 - Slovakia DIČ (tax identification number)")],
        ondelete={"0245": "set null"},
    )
