# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestEuServicesOffTheReturn(AccountTestInvoicingCommon):
    """An untagged 0 % EU service is on no row of the Slovak DPH return
    (poučenie: r13 exempt supplies, r14 § 43 goods, r15 transport/export), so
    the VAT return's readiness panel does not report it as missing; a 0 % EU
    goods tax without a grid it still reports."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.customer = cls.env["res.partner"].create({
            "name": "EU customer", "is_company": True,
            "country_id": cls.env.ref("base.de").id, "vat": "DE136695976"})

    def _untagged(self, name, code):
        tax = self.tax_sale_a.copy({"name": name, "amount": 0.0,
                                    "cssk_ec_summary_code": code})
        (tax.invoice_repartition_line_ids
         | tax.refund_repartition_line_ids).tag_ids = False
        return tax

    def test_the_helper(self):
        self.assertTrue(self._untagged("0% EU S x", "2")._cssk_on_no_vat_return_row())
        self.assertTrue(self._untagged("0% EU T x", "1")._cssk_on_no_vat_return_row())
        self.assertFalse(self._untagged("0% EU M x", "0")._cssk_on_no_vat_return_row())
        self.assertFalse(self.tax_sale_a._cssk_on_no_vat_return_row())

    def test_the_vat_return_readiness_skips_services_not_goods(self):
        if "cssk.vat.return" not in self.env:
            self.skipTest("l10n_cssk_vat_return_base is not installed")
        services = self._untagged("0% EU S x", "2")
        goods = self._untagged("0% EU M x", "0")
        move = self.env["account.move"].create({
            "move_type": "out_invoice", "partner_id": self.customer.id,
            "invoice_date": "2026-06-10", "date": "2026-06-10",
            "taxable_supply_date": "2026-06-10",
            "invoice_line_ids": [
                (0, 0, {"name": "s", "quantity": 1, "price_unit": 100.0,
                        "tax_ids": [(6, 0, services.ids)]}),
                (0, 0, {"name": "g", "quantity": 1, "price_unit": 100.0,
                        "tax_ids": [(6, 0, goods.ids)]}),
            ],
        })
        move.action_post()
        ret = self.env["cssk.vat.return"].new({
            "company_id": self.company.id,
            "date_from": "2026-06-01", "date_to": "2026-06-30"})
        named = {i["res_id"] for i in ret._cssk_readiness_issues()
                 if i["key"] == "vat_tax_untagged"}
        self.assertNotIn(services.id, named)
        self.assertIn(goods.id, named)
