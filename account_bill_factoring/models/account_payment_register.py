# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    def _get_batch_available_partner_banks(self, batch_result, journal):
        """Offer a factored bill's own account, which is not the supplier's.

        The batch already carries the bill's account (core groups bills by
        it), so once it is available the wizard picks it as the default.
        """
        banks = super()._get_batch_available_partner_banks(batch_result, journal)
        if batch_result["payment_values"]["payment_type"] == "outbound":
            factored = batch_result["lines"].move_id.filtered("is_factored")
            banks |= factored.partner_bank_id._origin
        return banks
