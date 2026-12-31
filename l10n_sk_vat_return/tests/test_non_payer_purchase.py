# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestSkNonPayerPurchase(AccountTestInvoicingCommon):
    """"Domestic, not a VAT payer" and ``0% NP``.

    A živnostník who is not a VAT payer invoices without VAT: nothing to
    deduct, nothing on the return or KV DPH. The position applies on its own
    to a Slovak contact without a VAT number and maps the product's ordinary
    purchase tax to ``0% NP``, so the bill is right without anyone touching
    the tax."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.position = cls.ref_tax("fp_sk_non_payer")
        cls.np_tax = cls.ref_tax("vs_neplatitel_0")
        cls.domestic = cls.ref_tax("fiscal_position_template_1")
        Partner = cls.env["res.partner"]
        # Synthetic identifiers: checksum-valid, made up, never a real firm.
        cls.non_payer = Partner.create({
            "name": "Živnostník", "is_company": True,
            "country_id": cls.env.ref("base.sk").id,
            "company_registry": "11111119"})
        cls.payer = Partner.create({
            "name": "Platiteľ s.r.o.", "is_company": True,
            "country_id": cls.env.ref("base.sk").id,
            "vat": "SK2020273893"})
        cls.service = cls.env["product.product"].create({
            "name": "Účtovné služby", "type": "service",
            "supplier_taxes_id": [Command.set(cls.ref_tax("vs_tuz_23_s").ids)],
            "taxes_id": [Command.set(cls.ref_tax("vy_tuz_23").ids)],
        })

    @classmethod
    def ref_tax(cls, xmlid):
        return cls.env.ref("account.%s_%s" % (cls.company.id, xmlid))

    def _fpos(self, partner):
        return self.env["account.fiscal.position"].with_company(
            self.company)._get_fiscal_position(partner)

    def _doc(self, partner, move_type="in_invoice"):
        return self.env["account.move"].create({
            "move_type": move_type, "partner_id": partner.id,
            "invoice_date": "2026-06-10", "date": "2026-06-10",
            "invoice_line_ids": [Command.create({
                "product_id": self.service.id, "quantity": 1,
                "price_unit": 265.0})],
        })

    def test_the_position_and_tax_ship_with_the_chart(self):
        self.assertTrue(self.position.cssk_vat_non_payer)
        self.assertTrue(self.position.auto_apply)
        self.assertFalse(self.position.vat_required)
        self.assertLess(self.position.sequence, self.domestic.sequence)
        self.assertEqual(self.np_tax.amount, 0.0)
        self.assertFalse(self.np_tax.repartition_line_ids.tag_ids)
        self.assertFalse(self.np_tax.repartition_line_ids.account_id)

    def test_it_applies_only_without_a_vat_number(self):
        self.assertEqual(self._fpos(self.non_payer), self.position)
        self.assertEqual(self._fpos(self.payer), self.domestic)
        # A foreign contact without a VAT number is not caught.
        foreign = self.non_payer.copy({
            "country_id": self.env.ref("base.cz").id,
            "company_registry": False})
        self.assertNotEqual(self._fpos(foreign), self.position)

    def test_it_wins_over_renumbered_eu_positions(self):
        """Prod numbering 1/2/3: the EU positions' group holds Slovakia."""
        self.domestic.sequence = 1
        self.ref_tax("fiscal_position_template_2").sequence = 2
        self.ref_tax("fp_intra_private").sequence = 3
        self.position.sequence = 0
        self.assertEqual(self._fpos(self.non_payer), self.position)
        self.assertEqual(self._fpos(self.payer), self.domestic)

    def test_a_bill_from_a_non_payer_takes_no_vat(self):
        bill = self._doc(self.non_payer)
        self.assertEqual(bill.fiscal_position_id, self.position)
        self.assertEqual(bill.invoice_line_ids.tax_ids, self.np_tax)
        self.assertEqual(bill.amount_tax, 0.0)
        self.assertEqual(bill.amount_total, 265.0)
        bill.action_post()
        self.assertFalse(bill.line_ids.tax_tag_ids)

    def test_every_domestic_purchase_rate_maps(self):
        for xmlid in ("vs_tuz_23", "vs_tuz_19", "vs_tuz_5",
                      "vs_tuz_23_s", "vs_tuz_19_s", "vs_tuz_5_s",
                      "vs_tuz_23_k", "vs_tuz_19_k", "vs_tuz_5_k"):
            with self.subTest(tax=xmlid):
                self.assertEqual(
                    self.position.map_tax(self.ref_tax(xmlid)), self.np_tax)

    def test_a_sale_to_such_a_contact_keeps_its_vat(self):
        invoice = self._doc(self.non_payer, "out_invoice")
        self.assertEqual(invoice.fiscal_position_id, self.position)
        self.assertEqual(invoice.invoice_line_ids.tax_ids,
                         self.ref_tax("vy_tuz_23"))
        self.assertGreater(invoice.amount_tax, 0.0)

    def test_a_chart_without_the_23_percent_tax_still_gets_it(self):
        """A chart loaded before the 23 % rate has no ``vs_tuz_23``. The tax
        is loaded all the same, mapped from the taxes the company does have,
        and nothing is logged as a warning: an upgrade that logs a traceback
        is rolled back by a hosting platform that reads the log."""
        Chart = self.env["account.chart.template"]
        old_tax = self.ref_tax("vs_tuz_23")
        self.env["ir.model.data"].search([
            ("model", "=", "account.tax"), ("res_id", "=", old_tax.id),
        ]).unlink()
        self.np_tax.unlink()
        with self.assertNoLogs("odoo.addons.l10n_sk_vat_return", "WARNING"), \
                self.assertNoLogs("odoo.addons.account", "WARNING"):
            self.assertEqual(
                Chart._cssk_load_sk_eu_service_taxes(self.company), 1)
        tax = self.ref_tax("vs_neplatitel_0")
        self.assertEqual(self.position.map_tax(self.ref_tax("vs_tuz_19")), tax)
        self.assertEqual(self.position.map_tax(self.ref_tax("vs_tuz_23_s")), tax)
        self.assertEqual(self.position.map_tax(old_tax), old_tax)

    def test_a_missing_tax_group_is_not_a_warning(self):
        Chart = self.env["account.chart.template"]
        group = self.ref_tax("tax_group_vat_0")
        self.env["ir.model.data"].search([
            ("model", "=", "account.tax.group"), ("res_id", "=", group.id),
        ]).unlink()
        self.np_tax.unlink()
        with self.assertNoLogs("odoo.addons.l10n_sk_vat_return", "WARNING"), \
                self.assertNoLogs("odoo.addons.account", "WARNING"):
            self.assertEqual(
                Chart._cssk_load_sk_eu_service_taxes(self.company), 1)
        self.assertTrue(self.ref_tax("vs_neplatitel_0").tax_group_id)

    def test_an_existing_company_gets_them_once(self):
        Chart = self.env["account.chart.template"]
        self.np_tax.unlink()
        self.position.unlink()
        # A company that renumbered its positions.
        self.domestic.sequence = 1
        self.assertEqual(Chart._cssk_load_sk_eu_service_taxes(self.company), 1)
        position = self.ref_tax("fp_sk_non_payer")
        tax = self.ref_tax("vs_neplatitel_0")
        self.assertEqual(position.sequence, 0)
        self.assertTrue(position.cssk_vat_non_payer)
        self.assertEqual(tax.fiscal_position_ids, position)
        self.assertEqual(position.map_tax(self.ref_tax("vs_tuz_23_s")), tax)
        self.assertEqual(Chart._cssk_load_sk_eu_service_taxes(self.company), 0)
        self.assertEqual(self.env["account.fiscal.position"].search_count([
            ("company_id", "=", self.company.id),
            ("cssk_vat_non_payer", "=", True)]), 1)
