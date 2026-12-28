# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class AccountPayment(models.Model):
    _inherit = "account.payment"

    @api.depends("partner_id", "company_id", "payment_type")
    def _compute_available_partner_bank_ids(self):
        """An outgoing payment may also go to a factoring company's account.

        Core offers only the payee's own accounts and replaces any other one,
        which would turn the payment of a factored bill back to the supplier.
        """
        super()._compute_available_partner_bank_ids()
        outbound = self.filtered(lambda p: p.payment_type == "outbound" and p.partner_id)
        if not outbound:
            return
        factor_banks = self.env["res.partner.bank"].search([
            ("partner_id.is_factoring_company", "=", True),
            ("company_id", "in", [False, *outbound.company_id.ids]),
        ])
        for pay in outbound:
            pay.available_partner_bank_ids |= factor_banks.filtered(
                lambda b: b.company_id.id in (False, pay.company_id.id)
            )
