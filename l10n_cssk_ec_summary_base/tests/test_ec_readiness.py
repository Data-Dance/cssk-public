# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestEcReadiness(AccountTestInvoicingCommon):
    """A zero-rated sale to an EU business on a tax with no EC code is named
    on the EC sales list's readiness panel: it is left out of the list."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.customer = cls.env["res.partner"].create({
            "name": "EU customer", "is_company": True,
            "country_id": cls.env.ref("base.de").id, "vat": "DE136695976"})
        cls.uncoded = cls.tax_sale_a.copy({"name": "0% EU uncoded",
                                           "amount": 0.0})
        cls.coded = cls.tax_sale_a.copy({"name": "0% EU coded", "amount": 0.0,
                                         "cssk_ec_summary_code": "0"})

    def _sale(self, tax, partner=None):
        move = self.env["account.move"].create({
            "move_type": "out_invoice", "partner_id": (partner or self.customer).id,
            "invoice_date": "2026-06-10", "date": "2026-06-10",
            "taxable_supply_date": "2026-06-10",
            "invoice_line_ids": [(0, 0, {
                "name": "x", "quantity": 1, "price_unit": 100.0,
                "tax_ids": [(6, 0, tax.ids)]})],
        })
        move.action_post()
        return move

    def _items(self):
        statement = self.env["cssk.ec.summary.statement"].new({
            "company_id": self.company.id,
            "date_from": "2026-06-01", "date_to": "2026-06-30"})
        return [i for i in statement._cssk_readiness_issues()
                if i["key"] == "ec_tax_uncoded"]

    def test_an_uncoded_zero_rated_eu_sale_is_named(self):
        self._sale(self.uncoded)
        self._sale(self.coded)
        items = self._items()
        self.assertEqual([(i["model"], i["res_id"]) for i in items],
                         [("account.tax", self.uncoded.id)])
        self.assertFalse(items[0]["blocking"])

    def test_a_domestic_or_taxed_sale_is_not(self):
        domestic = self.env["res.partner"].create({
            "name": "SK customer", "country_id": self.env.ref("base.sk").id})
        self._sale(self.uncoded, partner=domestic)
        self._sale(self.tax_sale_a)
        self.assertFalse(self._items())
