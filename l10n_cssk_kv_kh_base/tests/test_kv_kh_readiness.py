# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestKvKhReadiness(AccountTestInvoicingCommon):
    """A self-assessing purchase tax used on a domestic bill without the
    reverse-charge flag is named on the control statement's panel."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.supplier = cls.env["res.partner"].create({
            "name": "SK supplier", "is_company": True,
            "country_id": cls.env.ref("base.sk").id})
        acc_in = cls.company_data["default_account_tax_purchase"]
        acc_out = cls.company_data["default_account_tax_sale"]

        def legs():
            return [
                (0, 0, {"repartition_type": "base"}),
                (0, 0, {"repartition_type": "tax", "factor_percent": 100,
                        "account_id": acc_in.id}),
                (0, 0, {"repartition_type": "tax", "factor_percent": -100,
                        "account_id": acc_out.id}),
            ]
        cls.rc = cls.tax_purchase_a.copy({"name": "23% PDP unflagged"})
        cls.rc.write({
            "invoice_repartition_line_ids": [(5, 0, 0)] + legs(),
            "refund_repartition_line_ids": [(5, 0, 0)] + legs(),
            "cssk_control_is_reverse_charge": False,
        })

    def _bill(self, tax, partner):
        move = self.env["account.move"].create({
            "move_type": "in_invoice", "partner_id": partner.id,
            "invoice_date": "2026-06-10", "date": "2026-06-10",
            "invoice_line_ids": [(0, 0, {
                "name": "x", "quantity": 1, "price_unit": 100.0,
                "tax_ids": [(6, 0, tax.ids)]})],
        })
        move.action_post()
        return move

    def _items(self):
        statement = self.env["cssk.control.statement"].new({
            "company_id": self.company.id,
            "date_from": "2026-06-01", "date_to": "2026-06-30"})
        return [i for i in statement._cssk_readiness_issues()
                if i["key"] == "kv_tax_reverse_charge_unflagged"]

    def test_an_unflagged_domestic_reverse_charge_is_named(self):
        self.assertTrue(self.rc._cssk_self_assesses(), "premise")
        self._bill(self.rc, self.supplier)
        self._bill(self.tax_purchase_a, self.supplier)
        items = self._items()
        self.assertEqual([i["res_id"] for i in items], [self.rc.id])

    def test_flagged_or_foreign_is_not(self):
        foreign = self.env["res.partner"].create({
            "name": "DE supplier", "country_id": self.env.ref("base.de").id})
        self._bill(self.rc, foreign)
        self.assertFalse(self._items())
        self._bill(self.rc, self.supplier)
        self.rc.cssk_control_is_reverse_charge = True
        self.assertFalse(self._items())
