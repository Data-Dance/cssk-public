"""A customer who invoices itself is sent nothing."""

from odoo import api, models


class AccountMoveSend(models.AbstractModel):
    _inherit = "account.move.send"

    @api.model
    def _get_default_sending_methods(self, move) -> set:
        """Under self-billing the customer issues the invoice and sends it to
        us. Whatever is recorded here for that customer is our own copy, and
        emailing it would put a second invoice for the one supply in the
        customer's hands. Send & Print therefore proposes the download only;
        the user can still pick a method by hand."""
        if move._edi_invoice_channel() == "self_billed":
            return {"manual"}
        return super()._get_default_sending_methods(move)
