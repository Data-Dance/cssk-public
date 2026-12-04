# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Vendor bills against their purchase order. Assertions match rule codes
and data, never the English text, so the suite passes with sk_SK or cs_CZ
loaded."""

import unittest

from lxml import html

from odoo import Command
from odoo.tests import tagged

from odoo.addons.l10n_cssk_guardrails.tests.common import DAY, GuardrailsCase


@tagged("post_install", "-at_install")
class TestPurchaseGuardrails(GuardrailsCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if cls.env["ir.module.module"].search_count([
                ("name", "=", "l10n_cssk_guardrails_3way_match"),
                ("state", "=", "installed")]):
            raise unittest.SkipTest(
                "Odoo Enterprise's 3-way match decides here; "
                "l10n_cssk_guardrails_3way_match tests the rules")
        cls.dozen = cls.env.ref("uom.product_uom_dozen")
        for ctx in cls.countries(cls):
            ctx["po_goods"] = cls.env["product.product"].create({
                "name": "PO goods %s" % ctx["code"], "type": "consu",
                "purchase_method": "receive",
                "taxes_id": False,
                "supplier_taxes_id": [Command.set(ctx["vat_purchase"].ids)]})
            ctx["po_service"] = cls.env["product.product"].create({
                "name": "PO service %s" % ctx["code"], "type": "service",
                "taxes_id": False,
                "supplier_taxes_id": [Command.set(ctx["vat_purchase"].ids)]})

    def _order(self, ctx, product, qty=10.0, price=5.0, uom=None):
        po = self.env["purchase.order"].with_company(ctx["company"]).create({
            "partner_id": ctx["home_business"].id,
            "company_id": ctx["company"].id,
            "currency_id": ctx["company"].currency_id.id,
            "order_line": [Command.create(dict({
                "product_id": product.id, "product_qty": qty,
                "price_unit": price,
            }, **({"product_uom_id": uom.id} if uom else {})))],
        })
        po.button_confirm()
        return po

    def _receive(self, po, qty):
        picking = po.picking_ids.filtered(lambda p: p.state not in (
            "done", "cancel"))
        for move in picking.move_ids:
            # ``qty`` is in the order line's unit; the move may be in another.
            move.quantity = po.order_line.product_uom_id._compute_quantity(
                qty, move.product_uom)
        picking.move_ids.picked = True
        picking.with_context(cancel_backorder=True)._action_done()
        self.assertEqual(po.order_line.qty_received, qty)

    def _bill(self, po, post=True, **line_vals):
        po.action_create_invoice()
        bill = po.invoice_ids.filtered(lambda m: m.state == "draft")[-1:]
        bill.invoice_date = DAY
        bill.date = DAY
        if line_vals:
            bill.invoice_line_ids.filtered("purchase_line_id").write(line_vals)
        if post:
            bill.action_post()
        return bill

    # ------------------------------------------------------------------
    # BILL_QTY_NOT_RECEIVED
    # ------------------------------------------------------------------
    def test_qty_billed_as_received_silent(self):
        for ctx in self.countries():
            po = self._order(ctx, ctx["po_goods"])
            self._receive(po, 4.0)
            bill = self._bill(po)
            self.assertEqual(bill.invoice_line_ids.quantity, 4.0)
            self.assertSilent("BILL_QTY_NOT_RECEIVED", ctx, bill)

    def test_qty_billed_more_than_received_fires(self):
        for ctx in self.countries():
            po = self._order(ctx, ctx["po_goods"])
            self._receive(po, 4.0)
            bill = self._bill(po, quantity=10.0)
            self.assertFires("BILL_QTY_NOT_RECEIVED", ctx, bill)

    def test_ordered_quantities_policy_nothing_received_fires(self):
        """Control policy "On ordered quantities": Odoo proposes the ordered
        quantity before anything arrived, exactly the accountant's case."""
        for ctx in self.countries():
            ctx["po_goods"].purchase_method = "purchase"
            po = self._order(ctx, ctx["po_goods"])
            bill = self._bill(po)
            self.assertEqual(bill.invoice_line_ids.quantity, 10.0)
            self.assertFires("BILL_QTY_NOT_RECEIVED", ctx, bill)
            # Received afterwards: the same bill is silent.
            self._receive(po, 10.0)
            self.assertSilent("BILL_QTY_NOT_RECEIVED", ctx, bill)

    def test_the_bill_that_goes_over_is_reported(self):
        """Two bills on one order line: the first bills what was received,
        the second the rest. Only the second is reported."""
        for ctx in self.countries():
            ctx["po_goods"].purchase_method = "purchase"
            po = self._order(ctx, ctx["po_goods"])
            self._receive(po, 4.0)
            first = self._bill(po, quantity=4.0)
            second = self._bill(po)
            self.assertEqual(second.invoice_line_ids.quantity, 6.0)
            self.assertSilent("BILL_QTY_NOT_RECEIVED", ctx, first)
            self.assertFires("BILL_QTY_NOT_RECEIVED", ctx, second)

    def test_service_silent(self):
        for ctx in self.countries():
            po = self._order(ctx, ctx["po_service"])
            bill = self._bill(po)
            self.assertSilent("BILL_QTY_NOT_RECEIVED", ctx, bill)
            self.assertSilent("BILL_PRICE_NOT_PO", ctx, bill)

    def test_qty_compared_in_order_unit(self):
        """Ordered and received 1 dozen, billed 12 units: all received."""
        for ctx in self.countries():
            po = self._order(ctx, ctx["po_goods"], qty=1.0, price=60.0,
                             uom=self.dozen)
            self._receive(po, 1.0)
            bill = self._bill(po, post=False)
            line = bill.invoice_line_ids.filtered("purchase_line_id")
            line.write({"product_uom_id": self.env.ref(
                "uom.product_uom_unit").id, "quantity": 12.0,
                "price_unit": 5.0})
            bill.action_post()
            self.assertSilent("BILL_QTY_NOT_RECEIVED", ctx, bill)
            self.assertSilent("BILL_PRICE_NOT_PO", ctx, bill)
            line_13 = self._order(ctx, ctx["po_goods"], qty=1.0, price=60.0,
                                  uom=self.dozen)
            self._receive(line_13, 1.0)
            more = self._bill(line_13, post=False)
            more.invoice_line_ids.filtered("purchase_line_id").write({
                "product_uom_id": self.env.ref("uom.product_uom_unit").id,
                "quantity": 13.0, "price_unit": 5.0})
            more.action_post()
            self.assertFires("BILL_QTY_NOT_RECEIVED", ctx, more)

    # ------------------------------------------------------------------
    # BILL_PRICE_NOT_PO
    # ------------------------------------------------------------------
    def test_price_differs_fires(self):
        for ctx in self.countries():
            po = self._order(ctx, ctx["po_goods"])
            self._receive(po, 10.0)
            bill = self._bill(po, price_unit=5.5)
            self.assertFires("BILL_PRICE_NOT_PO", ctx, bill)
            self.assertSilent("BILL_QTY_NOT_RECEIVED", ctx, bill)

    def test_price_same_or_within_rounding_silent(self):
        for ctx in self.countries():
            po = self._order(ctx, ctx["po_goods"])
            self._receive(po, 10.0)
            bill = self._bill(po, price_unit=5.001)
            self.assertSilent("BILL_PRICE_NOT_PO", ctx, bill)

    def test_price_with_discount(self):
        for ctx in self.countries():
            po = self._order(ctx, ctx["po_goods"], price=10.0)
            self._receive(po, 10.0)
            # 10 less 50 % is 5 on the bill: a different net price.
            bill = self._bill(po, discount=50.0)
            self.assertFires("BILL_PRICE_NOT_PO", ctx, bill)
            # The same net price expressed as a discount: silent.
            po2 = self._order(ctx, ctx["po_goods"], price=10.0)
            po2.order_line.discount = 50.0
            self._receive(po2, 10.0)
            bill2 = self._bill(po2)
            self.assertSilent("BILL_PRICE_NOT_PO", ctx, bill2)

    # ------------------------------------------------------------------
    def test_rules_shipped(self):
        for code in ("BILL_QTY_NOT_RECEIVED", "BILL_PRICE_NOT_PO"):
            rule = self._rule(code)
            self.assertEqual(
                (rule.category, rule.banner, rule.level, rule.scope,
                 rule.module, rule.filing_keys or False),
                ("accounting", True, "warn", "document",
                 "l10n_cssk_guardrails_purchase", False), code)
            self.assertTrue(rule.with_context(lang="en_US")._fix_steps(),
                            code)

    def test_on_the_banner(self):
        for ctx in self.countries():
            ctx["company"].cssk_guardrails_banner = True
            po = self._order(ctx, ctx["po_goods"])
            self._receive(po, 4.0)
            bill = self._bill(po, quantity=10.0, price_unit=6.0)
            bill.invalidate_recordset(["cssk_guardrail_banner"])
            tree = html.fromstring(str(bill.cssk_guardrail_banner))
            codes = {li.get("data-cssk-rule") for li in tree.iter("li")}
            self.assertLessEqual({"BILL_QTY_NOT_RECEIVED",
                                  "BILL_PRICE_NOT_PO"}, codes, ctx["code"])
            findings = self.env["cssk.guardrail.finding"].search([
                ("res_model", "=", "account.move"), ("res_id", "=", bill.id),
                ("rule_code", "in", ("BILL_QTY_NOT_RECEIVED",
                                     "BILL_PRICE_NOT_PO"))])
            self.assertEqual(set(findings.mapped("state")), {"open"})
            self.assertEqual(len(findings), 2, ctx["code"])
