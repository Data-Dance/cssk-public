"""Which transaction a payment registered after the fact is recorded on.

A customer who picks *Wire Transfer* on the portal leaves a pending
transaction on the advance. The payment that arrives later, registered by
hand or matched from a bank statement, must settle that transaction rather
than add a second one beside it, and a transaction it does have to create
must not be labelled with a provider that is merely a placeholder for an
uninstalled module (Odoo keeps one, code ``none``, per provider module).
"""

from odoo import fields
from odoo.tests import tagged

from .common import AdvanceInvoiceCommon


@tagged("post_install", "-at_install")
class TestAdvanceTransactionLink(AdvanceInvoiceCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Provider = cls.env["payment.provider"]
        if "custom_mode" not in Provider._fields:
            cls.wire = None
            return
        company = cls.env.company
        # a placeholder ahead of everything, as on a real database
        cls.placeholder = Provider.create({
            "name": "SEPA Direct Debit", "code": "none", "sequence": 1,
            "company_id": company.id,
        })
        cls.wire = Provider.create({
            "name": "Wire Transfer", "code": "custom",
            "custom_mode": "wire_transfer", "state": "enabled",
            "sequence": 30, "company_id": company.id,
        })
        cls.bank = cls.env["account.journal"].search([
            ("type", "=", "bank"), ("company_id", "=", company.id),
        ], limit=1)

    def setUp(self):
        super().setUp()
        if not self.wire:
            self.skipTest("payment_custom is not installed")
        self.advance = self._advance(self._order())

    def _pending_tx(self, provider=None, amount=None):
        provider = provider or self.wire
        return self.env["payment.transaction"].sudo().create({
            "provider_id": provider.id,
            "payment_method_id": self.advance._get_payment_method_for_provider(provider).id,
            "reference": self.env["payment.transaction"]._compute_reference(
                provider.code, prefix=self.advance.name
            ),
            "amount": amount or self.advance.amount_total,
            "currency_id": self.advance.currency_id.id,
            "partner_id": self.partner.id,
            "operation": "offline" if provider.code == "custom" else "online_redirect",
            "state": "pending",
            "sale_order_ids": [(6, 0, self.advance.ids)],
        })

    def _payment(self, amount, date=None):
        return self.env["account.payment"].create({
            "date": date or fields.Date.today(),
            "payment_type": "inbound",
            "partner_type": "customer",
            "partner_id": self.partner.id,
            "amount": amount,
            "journal_id": self.bank.id,
            "currency_id": self.advance.currency_id.id,
        })

    def test_the_customers_pending_transfer_is_settled(self):
        pending = self._pending_tx()
        payment = self._payment(self.advance.amount_total)
        # computed and stored before: the later state change must update it
        self.assertEqual(self.advance.advance_invoice_payment_status, "none")
        self.env.flush_all()

        tx = self.advance._link_payment_to_transaction(payment)

        self.assertEqual(tx, pending)
        self.assertEqual(tx.state, "done")
        self.assertEqual(tx.payment_id, payment)
        self.assertTrue(tx.is_post_processed)
        self.assertEqual(self.advance.transaction_ids, pending)
        # the stored status follows although transaction_ids did not change
        self.assertEqual(self.advance.amount_paid, self.advance.amount_total)
        self.assertEqual(
            self.advance.advance_invoice_payment_status, "paid_fully"
        )
        # post-processing a done transaction without a payment would book
        # the money twice; it has one, so nothing more happens
        tx._post_process()
        self.assertEqual(
            self.env["account.payment"].search_count(
                [("partner_id", "=", self.partner.id)]
            ),
            1,
        )

    def test_a_new_transaction_is_a_wire_transfer_not_a_placeholder(self):
        payment = self._payment(self.advance.amount_total)
        tx = self.advance._link_payment_to_transaction(payment)
        self.assertEqual(tx.provider_id, self.wire)
        self.assertEqual(tx.state, "done")

    def test_an_online_pending_transaction_is_not_taken_over(self):
        online = self._pending_tx(provider=self.placeholder)
        payment = self._payment(self.advance.amount_total)
        tx = self.advance._link_payment_to_transaction(payment)
        self.assertNotEqual(tx, online)
        self.assertEqual(online.state, "pending")

    def test_instalments_cancel_the_transfer_once_paid_in_full(self):
        total = self.advance.amount_total
        pending = self._pending_tx()
        first = self.advance._link_payment_to_transaction(self._payment(total / 2))
        self.assertNotEqual(first, pending)
        self.assertEqual(pending.state, "pending", "half paid: still waiting")

        self.advance._link_payment_to_transaction(self._payment(total / 2))
        self.assertEqual(pending.state, "cancel")
        self.assertEqual(self.advance.amount_paid, total)

    def test_cash_on_delivery_is_not_a_transfer(self):
        modes = self.env["payment.provider"]._fields["custom_mode"]
        if "cash_on_delivery" not in dict(modes._description_selection(self.env)):
            self.skipTest("delivery is not installed")
        cod = self.env["payment.provider"].create({
            "name": "Cash on Delivery", "code": "custom",
            "custom_mode": "cash_on_delivery", "state": "enabled",
            "company_id": self.env.company.id,
        })
        on_delivery = self._pending_tx(provider=cod)
        tx = self.advance._link_payment_to_transaction(
            self._payment(self.advance.amount_total)
        )
        self.assertNotEqual(tx, on_delivery)
        self.assertEqual(on_delivery.state, "pending")

    def test_an_outgoing_payment_settles_no_transfer(self):
        pending = self._pending_tx()
        refund = self._payment(self.advance.amount_total)
        refund.payment_type = "outbound"
        self.assertFalse(self.advance._get_pending_transfer_transaction(refund))
        self.assertEqual(pending.state, "pending")

    def test_paid_on_the_day_the_money_arrived(self):
        """A transfer that reached the bank on the 20th and was matched
        later dates the tax document, and the VAT, the 20th."""
        self._pending_tx()
        arrived = fields.Date.from_string("2026-11-20")
        self.advance._link_payment_to_transaction(
            self._payment(self.advance.amount_total, date=arrived)
        )
        self.assertEqual(self.advance.advance_invoice_paid_date, arrived)
