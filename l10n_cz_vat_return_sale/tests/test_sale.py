# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestCzVatReturnSale(AccountTestInvoicingCommon):

    @classmethod
    @AccountTestInvoicingCommon.setup_country("cz")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.company.vat = "CZ25663585"
        ref = cls.env["account.chart.template"].with_company(cls.company).ref
        cls.domestic21 = ref("l10n_cz_21_domestic_supplies")
        cls.eu_goods = ref("l10n_cz_supply_goods_eu")
        cls.eu_service = ref("l10n_cz_supply_service_eu")
        cls.position = ref("fiscal_position_intra_community")
        cls.de_business = cls.env["res.partner"].create({
            "name": "DE Business GmbH", "is_company": True,
            "country_id": cls.env.ref("base.de").id, "vat": "DE123456788"})
        cls.cz_business = cls.env["res.partner"].create({
            "name": "CZ s.r.o.", "is_company": True,
            "country_id": cls.env.ref("base.cz").id, "vat": "CZ00177041"})
        cls.service = cls.env["product.product"].create({
            "name": "Connectivity", "type": "service", "lst_price": 100.0,
            "taxes_id": [Command.set(cls.domestic21.ids)]})
        cls.goods = cls.env["product.product"].create({
            "name": "Router", "type": "consu", "lst_price": 50.0,
            "taxes_id": [Command.set(cls.domestic21.ids)]})
        cls.env.user.groups_id |= cls.env.ref("sales_team.group_sale_manager")

    def _order(self, partner):
        return self.env["sale.order"].create({
            "partner_id": partner.id,
            "order_line": [Command.create({"product_id": self.service.id}),
                           Command.create({"product_id": self.goods.id})]})

    def _taxes(self, lines, field):
        return {line.product_id: line[field] for line in lines}

    def test_order_to_an_eu_business_splits_goods_and_services(self):
        order = self._order(self.de_business)
        self.assertEqual(order.fiscal_position_id, self.position)
        self.assertEqual(self._taxes(order.order_line, "tax_id"), {
            self.service: self.eu_service, self.goods: self.eu_goods})

    def test_invoice_from_the_order_keeps_them(self):
        order = self._order(self.de_business)
        order.action_confirm()
        order.order_line.qty_delivered = 1
        invoice = order._create_invoices()
        lines = invoice.invoice_line_ids.filtered("product_id")
        self.assertEqual(self._taxes(lines, "tax_ids"), {
            self.service: self.eu_service, self.goods: self.eu_goods})

    def test_changing_the_customer_remaps_by_kind(self):
        order = self._order(self.cz_business)
        self.assertEqual(set(order.order_line.tax_id), {self.domestic21})
        order.partner_id = self.de_business
        order.action_update_taxes()
        self.assertEqual(self._taxes(order.order_line, "tax_id"), {
            self.service: self.eu_service, self.goods: self.eu_goods})

    def test_reinvoiced_cost_takes_the_service_tax(self):
        order = self._order(self.de_business)
        order.action_confirm()
        bill_line = self.env["account.move.line"].new({
            "product_id": self.service.id, "name": "Travel"})
        values = bill_line._sale_prepare_sale_line_values(order, 10.0)
        self.assertEqual(values["tax_id"], self.eu_service.ids)
