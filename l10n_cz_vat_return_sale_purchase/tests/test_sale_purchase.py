# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestCzVatReturnSalePurchase(AccountTestInvoicingCommon):

    @classmethod
    @AccountTestInvoicingCommon.setup_country("cz")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.company.vat = "CZ25663585"
        ref = cls.env["account.chart.template"].with_company(cls.company).ref
        cls.eu_service = ref("l10n_cz_21_receipt_service_person_eu")
        cls.subcontractor = cls.env["res.partner"].create({
            "name": "DE Subcontractor GmbH", "is_company": True,
            "country_id": cls.env.ref("base.de").id, "vat": "DE123456788"})
        cls.customer = cls.env["res.partner"].create({
            "name": "CZ s.r.o.", "is_company": True,
            "country_id": cls.env.ref("base.cz").id, "vat": "CZ00177041"})
        cls.service = cls.env["product.product"].create({
            "name": "Installation", "type": "service", "lst_price": 100.0,
            "service_to_purchase": True,
            "taxes_id": [Command.set(ref("l10n_cz_21_domestic_supplies").ids)],
            "supplier_taxes_id": [Command.set(
                ref("l10n_cz_21_receipt_domestic_supplies").ids)],
            "seller_ids": [Command.create({
                "partner_id": cls.subcontractor.id, "price": 60.0})]})
        cls.env.user.groups_id |= (
            cls.env.ref("sales_team.group_sale_manager")
            | cls.env.ref("purchase.group_purchase_manager"))

    def test_subcontracted_service_is_self_assessed_as_a_service(self):
        order = self.env["sale.order"].create({
            "partner_id": self.customer.id,
            "order_line": [Command.create({"product_id": self.service.id})]})
        order.action_confirm()
        purchase_line = self.env["purchase.order.line"].search([
            ("sale_line_id", "=", order.order_line.id)])
        self.assertEqual(purchase_line.taxes_id, self.eu_service)
