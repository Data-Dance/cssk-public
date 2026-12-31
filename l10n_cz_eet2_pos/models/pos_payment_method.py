# -*- coding: utf-8 -*-
from odoo import api, fields, models


class PosPaymentMethod(models.Model):
    _inherit = "pos.payment.method"

    l10n_cz_eet2_contact_payment = fields.Boolean(
        string="EET 2.0 Contact Payment", default=True,
        help="Payments made in person / on premises (cash, card, QR) are "
            "recorded by EET 2.0. Disable for remote payments that are out of "
            "scope (no physical contact). A customer-account method (no "
            "journal and no payment terminal) starts disabled: nothing is "
            "received at the till, and the money is recorded when the "
            "customer settles the account.")

    @api.model_create_multi
    def create(self, vals_list):
        """A method without a journal is a customer account (pay later): no
        payment is received, so it does not start as a contact payment. One
        with a payment terminal is the exception: the card is charged at the
        till whatever the method books to. Only the default changes; an
        explicit choice is kept."""
        explicit = "default_l10n_cz_eet2_contact_payment" in self.env.context
        methods = super().create(vals_list)
        for method, vals in zip(methods, vals_list):
            if (not explicit and "l10n_cz_eet2_contact_payment" not in vals
                    and method.type == "pay_later"
                    and not method.use_payment_terminal):
                method.l10n_cz_eet2_contact_payment = False
        return methods

    @api.model
    def _load_pos_data_fields(self, config_id):
        # The receipt needs the flag to tell an order that still owes a
        # message ("tržba bude odeslána dodatečně") from one out of scope.
        return super()._load_pos_data_fields(config_id) + ["l10n_cz_eet2_contact_payment"]
