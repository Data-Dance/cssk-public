# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestSkOutOfScopePurchase(AccountTestInvoicingCommon):
    """``0% OUT``: a purchase outside the scope of Slovak VAT.

    A flight (place of supply where the transport takes place, § 16 ods. 4)
    or a foreign toll carrying the foreign state's VAT (§ 16 ods. 1) has no
    Slovak VAT at all. Booked with no tax, it looks exactly like a forgotten
    EU self-assessment; booked with this tax, it says what it is, and it is
    on no row of the return, in no section of KV DPH and not on the súhrnný
    výkaz."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.out = cls.ref_tax("vs_mimo_0")
        cls.domestic = cls.ref_tax("vs_tuz_23")
        cls.version = cls.env.ref("l10n_sk_vat_return.dph_version_2025")
        Partner = cls.env["res.partner"]
        # Synthetic identifiers: checksum-valid, made up, never a real firm.
        cls.eu_airline = Partner.create({
            "name": "Airline EU", "is_company": True,
            "country_id": cls.env.ref("base.ie").id, "vat": "IE6388047V"})
        cls.foreign_toll = Partner.create({
            "name": "Toll operator", "is_company": True,
            "country_id": cls.env.ref("base.ch").id})
        cls.domestic_supplier = Partner.create({
            "name": "Dodávateľ s.r.o.", "is_company": True,
            "country_id": cls.env.ref("base.sk").id,
            "vat": "SK2020273893", "company_registry": "11111119"})

    @classmethod
    def ref_tax(cls, xmlid):
        return cls.env.ref("account.%s_%s" % (cls.company.id, xmlid))

    def _bill(self, partner, tax, amount=1000.0, move_type="in_invoice"):
        bill = self.env["account.move"].create({
            "move_type": move_type, "partner_id": partner.id,
            "invoice_date": "2026-06-10", "date": "2026-06-10",
            "taxable_supply_date": "2026-06-10",
            "invoice_line_ids": [Command.create({
                "name": "Line", "quantity": 1, "price_unit": amount,
                "tax_ids": [Command.set(tax.ids)]})],
        })
        bill.action_post()
        return bill

    def _values(self):
        ret = self.env["cssk.vat.return"].create({
            "company_id": self.company.id, "version_id": self.version.id,
            "date_from": "2026-06-01", "date_to": "2026-06-30",
            "period_type": "month",
            "statement_type_id": self.version.statement_type_ids[0].id,
        })
        ret.action_compute_lines()
        return ret, {line.code: line.value for line in ret.line_ids}

    def test_the_tax_is_an_untagged_zero_rate_purchase_tax(self):
        self.assertEqual(self.out.amount, 0.0)
        self.assertEqual(self.out.amount_type, "percent")
        self.assertEqual(self.out.type_tax_use, "purchase")
        self.assertFalse(self.out.tax_scope, "services and goods alike")
        self.assertFalse(self.out.fiscal_position_ids)
        self.assertFalse(self.out.original_tax_ids)
        reps = self.out.repartition_line_ids
        self.assertEqual(len(reps), 4)
        self.assertFalse(reps.tag_ids)
        self.assertFalse(reps.account_id)

    def test_no_fiscal_position_maps_it_away(self):
        for fp in self.env["account.fiscal.position"].search(
                [("company_id", "=", self.company.id)]):
            with self.subTest(fp=fp.name):
                self.assertEqual(fp.map_tax(self.out), self.out)

    def test_it_is_on_no_row_of_the_return(self):
        self._bill(self.domestic_supplier, self.domestic, 500.0)
        _ret, before = self._values()
        self.assertTrue(any(before.values()), "the domestic bill is on it")
        flight = self._bill(self.eu_airline, self.out, 1000.0)
        toll = self._bill(self.foreign_toll, self.out, 80.0)
        refund = self._bill(self.eu_airline, self.out, 200.0, "in_refund")
        for move in flight | toll | refund:
            self.assertEqual(move.amount_tax, 0.0)
            self.assertFalse(move.line_ids.tax_tag_ids, move.name)
        ret, after = self._values()
        self.assertEqual(after, before)
        self.assertFalse(
            [i for i in ret._cssk_readiness_issues()
             if i["key"] == "vat_tax_untagged"],
            "outside the scope by design, not missing from the return")

    def test_it_is_in_no_section_of_kv_dph(self):
        """B.1 / B.2 / B.3 report self-assessed or deducted tax; this has
        neither, and a credit note of it corrects nothing C.2 reports.
        Checked where the control statement is installed."""
        if "cssk_control_section_code" not in self.env["account.move.line"]._fields:
            self.skipTest("l10n_sk_kv_dph is not installed")
        if "cssk_control_is_reverse_charge" in self.out._fields:
            self.assertFalse(self.out.cssk_control_is_reverse_charge)
        moves = (self._bill(self.eu_airline, self.out)
                 | self._bill(self.foreign_toll, self.out)
                 | self._bill(self.domestic_supplier, self.out)
                 | self._bill(self.eu_airline, self.out, 100.0, "in_refund")
                 | self._bill(self.foreign_toll, self.out, 10.0, "in_refund")
                 | self._bill(self.domestic_supplier, self.out, 10.0,
                              "in_refund"))
        for move in moves:
            line = move.invoice_line_ids
            with self.subTest(partner=move.partner_id.name,
                              move_type=move.move_type):
                self.assertFalse(line.cssk_control_section_code)

    def test_it_is_not_on_the_ec_sales_list(self):
        if "cssk_ec_summary_code" not in self.out._fields:
            self.skipTest("l10n_sk_ec_sales is not installed")
        self.assertFalse(self.out.cssk_ec_summary_code)
        self.assertFalse(self.out._cssk_on_no_vat_return_row())

    def test_an_existing_company_gets_it_once(self):
        Chart = self.env["account.chart.template"]
        self.out.unlink()
        self.assertEqual(Chart._cssk_load_sk_eu_service_taxes(self.company), 1)
        again = self.ref_tax("vs_mimo_0")
        self.assertFalse(again.repartition_line_ids.tag_ids)
        self.assertEqual(Chart._cssk_load_sk_eu_service_taxes(self.company), 0)
        self.assertEqual(self.env["account.tax"].search_count([
            ("company_id", "=", self.company.id),
            ("name", "=", again.name)]), 1)

    def test_a_missing_eu_position_does_not_withhold_it(self):
        """The loader goes one tax at a time: a company without "Eu intra"
        loses the EU-service taxes, not the out-of-scope one."""
        self.ref_tax("vs_eu_s_23").unlink()
        self.out.unlink()
        self.ref_tax("fiscal_position_template_2").unlink()
        with self.assertLogs(
                "odoo.addons.l10n_sk_vat_return.models.account_chart_template",
                level="WARNING"):
            loaded = self.env["account.chart.template"]\
                ._cssk_load_sk_eu_service_taxes(self.company)
        self.assertEqual(loaded, 1)
        self.assertTrue(self.ref_tax("vs_mimo_0"))
