"""An advance on a locked order ("Lock Confirmed Sales")."""

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestAdvanceOnLockedOrder(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tax = cls.env["account.tax"].create({
            "name": "VAT 21", "amount_type": "percent", "amount": 21.0,
            "type_tax_use": "sale",
        })
        cls.product = cls.env["product.product"].create({
            "name": "3D printer", "list_price": 1000.0,
            "taxes_id": [Command.set(cls.tax.ids)],
        })
        cls.partner = cls.env["res.partner"].create({"name": "Customer"})

    def _order(self):
        order = self.env["sale.order"].create({
            "partner_id": self.partner.id,
            "order_line": [Command.create({
                "product_id": self.product.id, "product_uom_qty": 2,
                "price_unit": 1000.0,
                "tax_id": [Command.set(self.tax.ids)],
            })],
        })
        order.action_confirm()
        return order

    def _advance(self, order):
        wizard = self.env["sale.advance.invoice.wizard"].with_context(
            active_model="sale.order", active_id=order.id,
            active_ids=order.ids,
        ).create({
            "sale_order_id": order.id,
            "advance_payment_method": "percentage", "amount": 30.0,
        })
        wizard.create_advance_invoice()
        return self.env["sale.order"].search(
            [("advance_invoice_parent_order_id", "=", order.id)], limit=1)

    def test_an_advance_can_be_confirmed_when_its_order_is_locked(self):
        """Confirming the advance updates the tracking line on a locked
        order, where a line's name, quantity and price are protected. This
        series unlocks the order around that write and locks it again;
        19.0 stopped protecting tracking lines instead (19.0.2.8.6)."""
        order = self._order()
        advance = self._advance(order)
        order.action_lock()
        advance.action_confirm()
        self.assertEqual(advance.state, "sale")
        self.assertTrue(order.locked, "the lock is put back")
        entry = order.order_line.filtered(
            lambda line: line.is_advance_tracking and not line.display_type)
        self.assertEqual(len(entry), 1)
        self.assertEqual(entry.advance_source_order_id, advance)

    def test_a_locked_order_still_protects_its_own_lines(self):
        order = self._order()
        self._advance(order)
        order.action_lock()
        own = order.order_line.filtered(
            lambda line: not line.is_advance_tracking
            and not line.display_type)
        with self.assertRaises(UserError):
            own[0].price_unit = 1.0
