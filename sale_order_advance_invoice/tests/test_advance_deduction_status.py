# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The advance list says whether a final invoice has deducted the advance.

Payment and accounting status read the same for a paid advance with only a
tax document and for one a final invoice has already deducted. The deduction
status tells them apart, from posted final invoices only.
"""

from odoo import Command
from odoo.tests import tagged

from .common import AdvanceInvoiceCommon


@tagged("post_install", "-at_install")
class TestAdvanceDeductionStatus(AdvanceInvoiceCommon):

    def _documented_advance(self, order, paid=None):
        self._configure_advance_accounts()
        advance = self._advance(order, include_items=True)
        advance.action_confirm()
        self._pay(advance, paid)
        advance.action_create_invoice_direct_for_advance()
        advance.invoice_ids.filtered(lambda m: m.state == "draft").action_post()
        return advance

    def _deductions(self, invoice):
        return invoice.invoice_line_ids.filtered(lambda line: line.price_subtotal < 0)

    def test_an_order_that_is_no_advance_has_no_status(self):
        order = self._order()
        self.assertFalse(order.advance_invoice_deduction_status)

    def test_without_a_final_invoice_nothing_is_deducted(self):
        advance = self._documented_advance(self._order())
        self.assertEqual(advance.advance_invoice_payment_status, "paid_fully")
        self.assertEqual(advance.advance_invoice_deduction_status, "none")

    def test_an_unpaid_advance_is_not_deducted(self):
        advance = self._advance(self._order(), include_items=True)
        advance.action_confirm()
        self.assertEqual(advance.advance_invoice_deduction_status, "none")

    def test_the_final_invoice_deducts_once_it_is_posted(self):
        order = self._order()
        advance = self._documented_advance(order)
        invoice = order._create_invoices(final=True)
        self.assertEqual(
            advance.advance_invoice_deduction_status, "none",
            "a draft final invoice has deducted nothing yet",
        )
        invoice.action_post()
        self.assertEqual(advance.advance_invoice_deduction_status, "fully")

    def test_a_final_invoice_deducting_a_part(self):
        order = self._order()
        advance = self._documented_advance(order)
        invoice = order._create_invoices(final=True)
        # deducted by hand for the 12 % part only
        self._deductions(invoice).filtered(
            lambda line: line.tax_ids == self.tax_standard
        ).unlink()
        invoice.action_post()
        self.assertEqual(advance.advance_invoice_deduction_status, "partially")

    def test_a_half_paid_advance_is_deducted_in_full_for_what_was_paid(self):
        order = self._order()
        advance = self._documented_advance(order, paid=1490.0)
        order._create_invoices(final=True).action_post()
        self.assertEqual(advance.advance_invoice_payment_status, "paid_partially")
        self.assertEqual(advance.advance_invoice_deduction_status, "fully")

    def test_cancelling_the_final_invoice_gives_the_deduction_back(self):
        order = self._order()
        advance = self._documented_advance(order)
        invoice = order._create_invoices(final=True)
        invoice.action_post()
        self.assertEqual(advance.advance_invoice_deduction_status, "fully")
        invoice.button_draft()
        self.assertEqual(advance.advance_invoice_deduction_status, "none")
        invoice.action_post()
        self.assertEqual(advance.advance_invoice_deduction_status, "fully")
        invoice.button_draft()
        invoice.button_cancel()
        self.assertEqual(advance.advance_invoice_deduction_status, "none")

    def test_a_credit_note_on_the_final_invoice_gives_the_deduction_back(self):
        order = self._order()
        advance = self._documented_advance(order)
        invoice = order._create_invoices(final=True)
        invoice.action_post()
        invoice._reverse_moves([{"invoice_date": invoice.invoice_date}]).action_post()
        self.assertEqual(advance.advance_invoice_deduction_status, "none")

    def test_the_status_is_stored_and_searchable(self):
        order = self._order()
        advance = self._documented_advance(order)
        order._create_invoices(final=True).action_post()
        self.env.flush_all()
        self.assertIn(advance, self.env["sale.order"].search([
            ("advance_invoice_deduction_status", "=", "fully"),
        ]))

    def test_a_standalone_advance_linked_to_an_invoice(self):
        self._configure_advance_accounts()
        advance = self.env["sale.order"].create({
            "partner_id": self.partner.id,
            "is_advance_invoice": True,
            "order_line": [Command.create({
                "product_id": self.printer.id, "product_uom_qty": 1,
                "price_unit": 1000.0, "is_downpayment": True,
                "tax_ids": [Command.set(self.tax_standard.ids)],
            })],
        })
        advance.action_confirm()
        self._pay(advance)
        advance.action_create_invoice_direct_for_advance()
        advance.invoice_ids.filtered(lambda m: m.state == "draft").action_post()
        self.assertEqual(advance.advance_invoice_deduction_status, "none")

        invoice = self.env["account.move"].create({
            "move_type": "out_invoice",
            "partner_id": self.partner.id,
            "invoice_line_ids": [Command.create({
                "product_id": self.printer.id, "quantity": 2,
                "price_unit": 1000.0,
                "tax_ids": [Command.set(self.tax_standard.ids)],
            })],
        })
        self.env["account.move.link.advance.invoice.wizard"].create({
            "move_id": invoice.id,
            "advance_invoice_ids": [Command.set(advance.ids)],
        }).action_link_advance_invoices()
        self.assertEqual(advance.advance_invoice_deduction_status, "none")
        invoice.action_post()
        self.assertEqual(advance.advance_invoice_deduction_status, "fully")
        invoice.button_draft()
        self.assertEqual(advance.advance_invoice_deduction_status, "none")

    def test_a_cancelled_advance_has_no_status(self):
        advance = self._advance(self._order(), include_items=True)
        advance.action_confirm()
        advance.action_cancel()
        self.assertFalse(advance.advance_invoice_deduction_status)
