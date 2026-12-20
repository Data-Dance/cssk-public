# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestCzVatReturnPurchase(AccountTestInvoicingCommon):

    @classmethod
    @AccountTestInvoicingCommon.setup_country("cz")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.company.vat = "CZ25663585"
        ref = cls.env["account.chart.template"].with_company(cls.company).ref
        cls.domestic21 = ref("l10n_cz_21_receipt_domestic_supplies")
        cls.eu_goods = ref("l10n_cz_21_acquisition_goods_eu")
        cls.eu_service = ref("l10n_cz_21_receipt_service_person_eu")
        cls.position = ref("fiscal_position_intra_community")
        cls.de_business = cls.env["res.partner"].create({
            "name": "DE Business GmbH", "is_company": True,
            "country_id": cls.env.ref("base.de").id, "vat": "DE123456788"})
        cls.service = cls.env["product.product"].create({
            "name": "Hosting", "type": "service",
            "supplier_taxes_id": [Command.set(cls.domestic21.ids)]})
        cls.goods = cls.env["product.product"].create({
            "name": "Switch", "type": "consu",
            "supplier_taxes_id": [Command.set(cls.domestic21.ids)]})
        cls.env.user.groups_id |= cls.env.ref("purchase.group_purchase_manager")

    def test_order_from_an_eu_business_splits_goods_and_services(self):
        order = self.env["purchase.order"].create({
            "partner_id": self.de_business.id,
            "order_line": [Command.create({"product_id": self.service.id}),
                           Command.create({"product_id": self.goods.id})]})
        self.assertEqual(
            {line.product_id: line.taxes_id for line in order.order_line},
            {self.service: self.eu_service, self.goods: self.eu_goods})

    def test_procurement_line_takes_the_service_tax(self):
        # As ``_prepare_purchase_order`` fills it for a procurement; on an
        # order created in code the onchange that sets it does not run.
        order = self.env["purchase.order"].create({
            "partner_id": self.de_business.id,
            "fiscal_position_id": self.position.id})
        seller = self.env["product.supplierinfo"].create({
            "partner_id": self.de_business.id,
            "product_tmpl_id": self.service.product_tmpl_id.id, "price": 10.0})
        values = self.env["purchase.order.line"]._prepare_purchase_order_line(
            self.service, 1.0, self.service.uom_po_id, self.company, seller, order)
        self.assertEqual(values["taxes_id"], [(6, 0, self.eu_service.ids)])
