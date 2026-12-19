# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""§ 72 odst. 3 a 4 ZDPH on a vybraný osobní automobil.

The figures are the examples of Informace GFŘ č. j.
2032/24/7100-30116-010207 (18. 1. 2024): bod 4 for the technical
improvements, bod 8 for what the return and the kontrolní hlášení carry.
"""

from odoo import Command
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import UserError
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestCzVehicleExpense(AccountTestInvoicingCommon):
    @classmethod
    @AccountTestInvoicingCommon.setup_country("cz")
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.company = cls.company_data["company"]
        cls.company.vat = "CZ25663585"
        cls.company.l10n_cssk_tax_authority_id = cls.env[
            "cssk.tax.authority"].search(
            [("country_code", "=", "CZ"), ("submission_code", "=", "451")],
            limit=1)
        ref = cls.env["account.chart.template"].ref
        Tax = cls.env["account.tax"].with_context(active_test=False)
        cls.car_taxes = Tax.search([
            ("company_id", "=", cls.company.id),
            ("l10n_cz_par72", "=", True)])
        cls.domestic = cls.car_taxes.filtered(
            lambda t: t.l10n_cz_par72_source_tax_id.cz_asset_source_tax_id
            == ref("l10n_cz_21_receipt_domestic_supplies"))
        cls.eu = cls.car_taxes.filtered(
            lambda t: t.l10n_cz_par72_source_tax_id.cz_asset_source_tax_id
            == ref("l10n_cz_21_acquisition_goods_eu"))
        cls.imported = cls.car_taxes.filtered(
            lambda t: t.l10n_cz_par72_source_tax_id.cz_asset_source_tax_id
            == ref("l10n_cz_21_import_goods"))
        cls.new_vehicle = cls.car_taxes.filtered(
            lambda t: t.l10n_cz_par72_source_tax_id
            == ref("l10n_cz_acquisition_transport"))
        cls.customs = cls.car_taxes.filtered(
            lambda t: t.l10n_cz_par72_source_tax_id
            == ref("l10n_cz_import_goods_tax_authority"))
        cls.supplier = cls.env["res.partner"].create({
            "name": "Autosalon s.r.o.", "vat": "CZ46342958",
            "country_id": cls.env.ref("base.cz").id})
        cls.asset_account = cls.env["account.account"].search([
            ("company_ids", "in", cls.company.id),
            ("code", "=like", "042%")], limit=1)
        cls.car = cls.env["l10n.cz.selected.car"].create({
            "name": "1AB 2345 Škoda Superb", "company_id": cls.company.id})

    def _bill(self, amounts, car=None, tax=None, bill_date="2025-03-10",
              move_type="in_invoice", ref="FV-1", post=True, usable=False):
        tax = tax or self.domestic
        bill = self.env["account.move"].create({
            "move_type": move_type, "partner_id": self.supplier.id,
            "ref": ref, "invoice_date": bill_date, "date": bill_date,
            "taxable_supply_date": bill_date,
            "l10n_cz_selected_car_id": car.id if car else False,
            "l10n_cz_par72_usable_date": usable,
            "invoice_line_ids": [Command.create({
                "name": "automobil", "quantity": 1, "price_unit": amount,
                "account_id": self.asset_account.id,
                "tax_ids": [Command.set(tax.ids)]}) for amount in amounts],
        })
        if post:
            bill.action_post()
        return bill

    def _vat(self, bill):
        """(deducted, into the cost of the car)"""
        lines = bill._l10n_cz_par72_tax_lines()
        deducted = lines.filtered(
            lambda l: l.tax_repartition_line_id.factor > 0)
        return (abs(sum(deducted.mapped("balance"))),
                abs(sum((lines - deducted).mapped("balance"))))

    # ------------------------------------------------------------------
    def test_the_taxes_the_company_gets(self):
        self.assertEqual(len(self.car_taxes), 5)
        self.assertEqual(
            (len(self.domestic), len(self.eu), len(self.imported),
             len(self.new_vehicle), len(self.customs)), (1, 1, 1, 1, 1))
        for tax in self.car_taxes:
            self.assertEqual(tax.amount, 21.0)
            self.assertFalse(tax.cz_asset_source_tax_id,
                             "it must not pass for the ř. 47 twin itself")
            self.assertIn("M1 (§ 72 odst. 3)", tax.name)
            for document_type in ("invoice", "refund"):
                legs = tax.repartition_line_ids.filtered(
                    lambda r: r.document_type == document_type
                    and r.repartition_type == "tax")
                zero = legs.filtered(lambda r: not r.factor_percent)
                self.assertEqual(len(zero), 1)
                self.assertFalse(zero.account_id)
                self.assertFalse(zero.tag_ids)
                self.assertFalse(zero.use_in_tax_closing)
            base = tax.invoice_repartition_line_ids.filtered(
                lambda r: r.repartition_type == "base")
            self.assertIn("VAT 47 Base", "".join(base.tag_ids.mapped("name")))
        self.assertIn(self.domestic, self.eu.original_tax_ids,
                      "the intra-Community position maps one to the other")
        self.assertIn(self.domestic, self.imported.original_tax_ids,
                      "and so does the extra-Community one")
        self.assertFalse(self.domestic.original_tax_ids)

    def test_the_generators_leave_a_car_tax_alone(self):
        """No "Majetek" twin of a car tax and no historical rate of one,
        and the module's own pass adds nothing the second time."""
        Tax = self.env["account.tax"].with_context(active_test=False)
        self.company._cz_create_asset_acquisition_taxes()
        self.company._cssk_create_historic_vat_taxes()
        self.assertEqual(self.company._l10n_cz_create_selected_car_taxes(), 0)
        self.assertEqual(Tax.search([
            ("company_id", "=", self.company.id),
            ("l10n_cz_par72", "=", True)]), self.car_taxes)
        self.assertFalse(Tax.search([
            ("company_id", "=", self.company.id),
            ("cz_asset_source_tax_id", "in", self.car_taxes.ids)]))
        self.assertFalse(Tax.search([
            ("company_id", "=", self.company.id),
            ("name", "like", "M1 (§ 72 odst. 3)"),
            ("id", "not in", self.car_taxes.ids)]))

    def test_under_the_limit_all_is_deducted(self):
        bill = self._bill([1000000.0])
        self.assertEqual(self._vat(bill), (210000.0, 0.0))
        self.assertEqual(len(bill._l10n_cz_par72_tax_lines()), 1,
                         "an empty leg makes no line")

    def test_gfr_example_1_ten_million(self):
        """Base in full, tax up to the limit; the rest is cost of the car."""
        bill = self._bill([10000000.0])
        self.assertEqual(self._vat(bill), (420000.0, 1680000.0))
        self.assertEqual(bill.amount_total, 12100000.0)
        lines = bill._l10n_cz_par72_tax_lines()
        cost = lines.filtered(lambda l: not l.tax_repartition_line_id.factor)
        self.assertEqual(cost.account_id, self.asset_account)
        self.assertFalse(cost.tax_tag_ids)
        deducted = lines - cost
        self.assertTrue(deducted.account_id.code.startswith("343"))
        ret = self.env["cssk.vat.return"].create({
            "company_id": self.company.id,
            "version_id": self.env.ref(
                "l10n_cz_vat_return.dphdp3_version_2025").id,
            "statement_type_id": self.env.ref(
                "l10n_cz_vat_return.dphdp3_type_B").id,
            "period_type": "month",
            "date_from": "2025-03-01", "date_to": "2025-03-31"})
        ret.action_compute_lines()
        rows = {line.code: line.value for line in ret.line_ids}
        self.assertEqual(rows["pln23"], 10000000.0, "ř. 40 základ daně")
        self.assertEqual(rows["odp_tuz23_nar"], 420000.0, "ř. 40 v plné výši")
        self.assertEqual(rows["nar_maj"], 10000000.0, "ř. 47 základ")
        self.assertEqual(rows["od_maj"], 420000.0, "ř. 47 odpočet")

    def test_two_lines_share_the_document(self):
        bill = self._bill([1500000.0, 1500000.0])
        self.assertEqual(self._vat(bill), (420000.0, 210000.0))

    def test_odst_4_a_the_limit_is_used_up(self):
        self._bill([2000000.0], car=self.car)
        improvement = self._bill([400000.0], car=self.car,
                                 bill_date="2025-09-01", ref="TZ-1")
        self.assertEqual(self._vat(improvement), (0.0, 84000.0))
        self.assertEqual(self.car.vat_room, 0.0)
        base = improvement.invoice_line_ids
        self.assertFalse(
            [t for t in base.tax_tag_ids.mapped("name") if "VAT 4" in t],
            "nothing is deducted, so nothing is reported on ř. 40 / 47")

    def test_odst_4_b_room_is_left(self):
        self._bill([1000000.0], car=self.car)
        first = self._bill([400000.0], car=self.car,
                           bill_date="2025-09-01", ref="TZ-1")
        second = self._bill([500000.0], car=self.car,
                            bill_date="2026-02-01", ref="TZ-2")
        self.assertEqual(self._vat(first), (84000.0, 0.0))
        self.assertEqual(self._vat(second), (105000.0, 0.0))
        self.assertEqual(self.car.vat_charged, 399000.0)
        self.assertEqual(self.car.vat_room, 21000.0)
        third = self._bill([300000.0], car=self.car,
                           bill_date="2026-06-01", ref="TZ-3")
        self.assertEqual(self._vat(third), (21000.0, 42000.0))

    def test_odst_4_c_the_improvement_crosses_the_limit(self):
        self._bill([1500000.0], car=self.car)
        improvement = self._bill([700000.0], car=self.car,
                                 bill_date="2025-09-01", ref="TZ-1")
        self.assertEqual(self._vat(improvement), (105000.0, 42000.0))
        later = self._bill([100000.0], car=self.car,
                           bill_date="2026-01-10", ref="TZ-2")
        self.assertEqual(self._vat(later), (0.0, 21000.0))

    def test_a_car_bought_over_the_limit_has_none_left(self):
        """630 000 Kč of VAT charged uses the limit although 420 000 was
        deducted: odst. 4 adds up the VAT of the documents."""
        self._bill([3000000.0], car=self.car)
        improvement = self._bill([100000.0], car=self.car,
                                 bill_date="2025-09-01", ref="TZ-1")
        self.assertEqual(self._vat(improvement), (0.0, 21000.0))

    def test_without_a_car_each_bill_is_capped_alone(self):
        self._bill([2000000.0])
        other = self._bill([400000.0], ref="TZ-1")
        self.assertEqual(self._vat(other), (84000.0, 0.0))

    def test_a_credit_note_gives_back_what_falls_under_the_limit(self):
        self._bill([3000000.0], car=self.car)              # 630 000, 420 000
        small = self._bill([500000.0], car=self.car, move_type="in_refund",
                           bill_date="2025-04-01", ref="DOB-1")
        # 525 000 of VAT is left on the car: still over the limit.
        self.assertEqual(self._vat(small), (0.0, 105000.0))
        large = self._bill([1000000.0], car=self.car, move_type="in_refund",
                           bill_date="2025-05-01", ref="DOB-2")
        # 315 000 left: the deduction falls from 420 000 to 315 000.
        self.assertEqual(self._vat(large), (105000.0, 105000.0))
        self.assertEqual(self.car.vat_charged, 315000.0)
        self.assertEqual(self.car.vat_deducted, 315000.0)

    def test_a_discount_line_lowers_the_vat_of_the_document(self):
        """3 000 000 less a discount of 500 000: 525 000 of VAT, of which
        420 000; not 630 000 and 105 000 added up as two charges."""
        bill = self._bill([3000000.0, -500000.0])
        self.assertEqual(self._vat(bill), (420000.0, 105000.0))
        small = self._bill([1000000.0, -100000.0], ref="FV-2")
        self.assertEqual(self._vat(small), (189000.0, 0.0))

    def test_a_credit_note_without_a_car_stands_alone(self):
        self._bill([1000000.0])
        credit = self._bill([100000.0], move_type="in_refund", ref="DOB-1")
        self.assertEqual(self._vat(credit), (21000.0, 0.0))

    def test_a_foreign_bill_is_capped_in_crowns(self):
        eur = self.env.ref("base.EUR")
        eur.active = True
        self.env["res.currency.rate"].create({
            "currency_id": eur.id, "company_id": self.company.id,
            "name": "2025-01-01", "inverse_company_rate": 25.0})
        bill = self.env["account.move"].create({
            "move_type": "in_invoice", "partner_id": self.supplier.id,
            "ref": "EUR-1", "invoice_date": "2025-03-10",
            "date": "2025-03-10", "taxable_supply_date": "2025-03-10",
            "currency_id": eur.id,
            "invoice_line_ids": [Command.create({
                "name": "automobil", "quantity": 1, "price_unit": 120000.0,
                "account_id": self.asset_account.id,
                "tax_ids": [Command.set(self.domestic.ids)]})]})
        bill.action_post()
        # 3 000 000 Kč, VAT 630 000 Kč = 25 200 EUR
        self.assertEqual(self._vat(bill), (420000.0, 210000.0))
        lines = bill._l10n_cz_par72_tax_lines()
        deducted = lines.filtered(
            lambda l: l.tax_repartition_line_id.factor > 0)
        self.assertEqual(deducted.amount_currency, 16800.0)
        self.assertEqual((lines - deducted).amount_currency, 8400.0)

    def test_an_earlier_bill_is_not_reset_from_under_a_later_one(self):
        first = self._bill([1500000.0], car=self.car)
        later = self._bill([700000.0], car=self.car,
                           bill_date="2025-09-01", ref="TZ-1")
        with self.assertRaisesRegex(UserError, "Reset those first"):
            first.button_draft()
        later.button_draft()
        first.button_draft()

    def test_a_stale_split_is_refused_and_recomputed(self):
        improvement = self._bill([700000.0], car=self.car,
                                 bill_date="2025-09-01", ref="TZ-1",
                                 post=False)
        self.assertEqual(self._vat(improvement), (147000.0, 0.0))
        self._bill([1500000.0], car=self.car)
        with self.assertRaisesRegex(UserError, "Přepočítat limit"):
            improvement.action_post()
        improvement.action_l10n_cz_par72_recompute()
        self.assertEqual(self._vat(improvement), (105000.0, 42000.0))
        improvement.action_post()

    def test_setting_the_car_recomputes(self):
        self._bill([2000000.0], car=self.car)
        improvement = self._bill([400000.0], ref="TZ-1", post=False)
        self.assertEqual(self._vat(improvement), (84000.0, 0.0))
        improvement.l10n_cz_selected_car_id = self.car
        self.assertEqual(self._vat(improvement), (0.0, 84000.0))

    def test_an_acquisition_from_another_member_state(self):
        """Self-assessed in full, deducted up to the limit."""
        bill = self._bill([3000000.0], tax=self.eu)
        self.assertEqual(self._vat(bill), (420000.0, 210000.0))
        self.assertEqual(bill.amount_total, 3000000.0,
                         "the supplier is owed the price; the VAT is the "
                         "buyer's own to assess")
        cost = sum(bill.line_ids.filtered(
            lambda l: l.account_id == self.asset_account).mapped("balance"))
        self.assertEqual(cost, 3210000.0,
                         "what is not deducted is a cost of the car")
        output = bill.line_ids.filtered(
            lambda l: l.tax_line_id == self.eu
            and l.tax_repartition_line_id.factor < 0)
        self.assertEqual(abs(sum(output.mapped("balance"))), 630000.0)

    def test_an_imported_car(self):
        """§ 23 odst. 3: the payer assesses the tax of the import in the
        return, on ř. 7 in full, and deducts it on ř. 43 up to the limit."""
        bill = self._bill([3000000.0], tax=self.imported)
        self.assertEqual(self._vat(bill), (420000.0, 210000.0))
        self.assertEqual(bill.amount_total, 3000000.0)
        cost = sum(bill.line_ids.filtered(
            lambda l: l.account_id == self.asset_account).mapped("balance"))
        self.assertEqual(cost, 3210000.0)
        output = bill.line_ids.filtered(
            lambda l: l.tax_line_id == self.imported
            and l.tax_repartition_line_id.factor < 0)
        self.assertEqual(abs(sum(output.mapped("balance"))), 630000.0)
        tags = set(bill.line_ids.tax_tag_ids.mapped("name"))
        self.assertTrue(
            {"VAT 7 Base", "VAT 7 Tax", "VAT 43 Base", "VAT 43 Total",
             "VAT 47 Base", "VAT 47 Total"} <= tags, tags)
        self.assertFalse({t for t in tags if t.startswith("VAT 3 ")})

    def test_the_position_outside_the_union_picks_the_import_tax(self):
        position = self.imported.fiscal_position_ids
        self.assertTrue(position, "copied from the twin with its position")
        self.assertEqual(position[:1].map_tax(self.domestic), self.imported)

    def test_a_new_car_from_a_non_registered_person(self):
        """§ 19: assessed on ř. 9, not ř. 3, and deducted on ř. 43 up to
        the limit (§ 73 odst. 1 písm. b)."""
        self.assertEqual(
            self.new_vehicle.name, "21% Vehicle M1 (§ 72 odst. 3)")
        bill = self._bill([3000000.0], tax=self.new_vehicle)
        self.assertEqual(self._vat(bill), (420000.0, 210000.0))
        self.assertEqual(bill.amount_total, 3000000.0)
        output = bill.line_ids.filtered(
            lambda l: l.tax_line_id == self.new_vehicle
            and l.tax_repartition_line_id.factor < 0)
        self.assertEqual(abs(sum(output.mapped("balance"))), 630000.0)
        tags = set(bill.line_ids.tax_tag_ids.mapped("name"))
        self.assertTrue(
            {"VAT 9 Base", "VAT 9 Tax", "VAT 43 Base", "VAT 43 Total",
             "VAT 47 Base", "VAT 47 Total"} <= tags, tags)
        self.assertFalse({t for t in tags if t.startswith("VAT 3 ")})

    def test_an_import_the_customs_office_assessed(self):
        """§ 73 odst. 1 písm. d): the tax is owed to the office and
        deducted on ř. 42 up to the limit."""
        self.assertEqual(
            self.customs.name, "21% EX G.Custom M1 (§ 72 odst. 3)")
        bill = self._bill([3000000.0], tax=self.customs)
        self.assertEqual(self._vat(bill), (420000.0, 210000.0))
        self.assertEqual(bill.amount_total, 3630000.0,
                         "the tax is paid, not self-assessed")
        tags = set(bill.line_ids.tax_tag_ids.mapped("name"))
        self.assertTrue(
            {"VAT 42 Base", "VAT 42 Total", "VAT 47 Base", "VAT 47 Total"}
            <= tags, tags)
        self.assertFalse({t for t in tags if t.startswith("VAT 40 ")})

    def test_a_customs_document_owes_the_tax_only(self):
        """The car is on the supplier's invoice already: the base is
        entered for the tax and taken off again."""
        bill = self.env["account.move"].create({
            "move_type": "in_invoice", "partner_id": self.supplier.id,
            "ref": "JSD-1", "invoice_date": "2025-03-10",
            "date": "2025-03-10", "taxable_supply_date": "2025-03-10",
            "invoice_line_ids": [
                Command.create({
                    "name": "celní hodnota", "quantity": 1,
                    "price_unit": 3000000.0,
                    "account_id": self.asset_account.id,
                    "tax_ids": [Command.set(self.customs.ids)]}),
                Command.create({
                    "name": "celní hodnota", "quantity": 1,
                    "price_unit": -3000000.0,
                    "account_id": self.asset_account.id,
                    "tax_ids": [Command.clear()]}),
            ],
        })
        bill.action_post()
        self.assertEqual(bill.amount_total, 630000.0)
        self.assertEqual(self._vat(bill), (420000.0, 210000.0))
        cost = sum(bill.line_ids.filtered(
            lambda l: l.account_id == self.asset_account).mapped("balance"))
        self.assertEqual(cost, 210000.0)

    def test_no_position_leads_to_the_two_and_none_hides_them(self):
        for tax in self.new_vehicle | self.customs:
            self.assertFalse(tax.original_tax_ids)
            self.assertFalse(tax.replacing_tax_ids)
            self.assertFalse(tax.fiscal_position_ids)
        for position in self.env["account.fiscal.position"].search(
                [("company_id", "=", self.company.id)]):
            mapped = position.map_tax(self.domestic)
            self.assertFalse(mapped & (self.new_vehicle | self.customs))

    def test_the_two_are_made_once(self):
        self.assertEqual(
            self.company._l10n_cz_create_selected_car_taxes(), 0)

    def test_the_customs_car_shares_the_limit_and_drops_its_row(self):
        self._bill([2000000.0], car=self.car, tax=self.customs)
        improvement = self._bill(
            [100000.0], car=self.car, tax=self.customs, ref="FV-2",
            bill_date="2025-04-10")
        self.assertEqual(self._vat(improvement), (0.0, 21000.0))
        tags = set(improvement.line_ids.tax_tag_ids.mapped("name"))
        self.assertFalse({t for t in tags if t.startswith("VAT 42")}, tags)

    def test_the_improvement_of_an_imported_car_shares_its_limit(self):
        self._bill([1000000.0], car=self.car, tax=self.imported)
        improvement = self._bill(
            [2000000.0], car=self.car, ref="FV-2", bill_date="2025-04-10")
        self.assertEqual(self._vat(improvement), (210000.0, 210000.0))

    def test_a_par74b_correction_follows_the_ratio_of_its_bill(self):
        """A car for 3 000 000 Kč deducted 420 000 of 630 000 Kč. Half of
        it unpaid six months after it fell due gives up half of what was
        DEDUCTED, 210 000 Kč, and the document still comes to zero."""
        bill = self.env["account.move"].create({
            "move_type": "in_invoice", "partner_id": self.supplier.id,
            "ref": "FV-AUTO-74B", "invoice_date": "2025-01-10",
            "date": "2025-01-10", "taxable_supply_date": "2025-01-10",
            "invoice_date_due": "2025-01-24",
            "l10n_cz_selected_car_id": self.car.id,
            "invoice_line_ids": [Command.create({
                "name": "automobil", "quantity": 1, "price_unit": 3000000.0,
                "account_id": self.asset_account.id,
                "tax_ids": [Command.set(self.domestic.ids)]})]})
        bill.action_post()
        self.assertEqual(self._vat(bill), (420000.0, 210000.0))
        self.env["account.payment.register"].with_context(
            active_model="account.move", active_ids=bill.ids).create({
                "amount": 1815000.0, "payment_date": "2025-03-01",
                "journal_id": self.company_data["default_journal_bank"].id,
            })._create_payments()
        cost = self.env["account.account"].search([
            ("company_ids", "in", self.company.id),
            ("code", "=like", "538%")], limit=1)
        wizard = self.env["l10n.cz.par74b.wizard"].create({
            "company_id": self.company.id, "date": "2025-08-15",
            "period_type": "month", "correction_account_id": cost.id})
        self.assertEqual(wizard.bill_ids, bill)
        correction = self.env["account.move"].browse(
            wizard.action_generate()["res_id"])
        self.assertEqual(correction.amount_total, 0.0)
        self.assertEqual(self._vat(correction), (210000.0, 105000.0))
        correction.action_post()
        vat_account = correction.line_ids.filtered(
            lambda l: l.account_id.code.startswith("343"))
        self.assertEqual(sum(vat_account.mapped("balance")), -210000.0,
                         "the deduction goes down by half of 420 000")
        self.assertEqual(self.car.vat_deducted, 420000.0,
                         "the correction is no bill of the car")
        self.assertFalse(correction.l10n_cz_selected_car_id)
        # Set on it by hand all the same, it still uses none of the limit.
        correction.button_draft()
        correction.l10n_cz_selected_car_id = self.car
        correction.action_post()
        self.car.invalidate_recordset()
        self.assertEqual(
            (self.car.vat_charged, self.car.vat_deducted),
            (630000.0, 420000.0))
        self.assertNotIn(correction, self.car._l10n_cz_posted_moves())
        # A second run finds nothing left to correct.
        again = self.env["l10n.cz.par74b.wizard"].create({
            "company_id": self.company.id, "date": "2025-08-15",
            "period_type": "month", "correction_account_id": cost.id})
        self.assertFalse(again.bill_ids)

    def test_a_par74b_ratio_is_rounded_and_within_the_vat(self):
        """A § 74b document deducts the bill's share of its own VAT, to
        the haléř, and nothing where the bill deducted nothing."""
        bill = self._bill([3000000.0], car=self.car)
        correction = self.env["account.move"].new({
            "move_type": "in_refund", "company_id": self.company.id,
            "l10n_cz_par74b_origin_id": bill.id})
        self.assertEqual(correction._l10n_cz_par72_allowed(315000.0), 210000.0)
        self.assertEqual(correction._l10n_cz_par72_allowed(0.04), 0.03)
        for vat in (0.01, 1.0, 333.33, 630000.0):
            self.assertLessEqual(correction._l10n_cz_par72_allowed(vat), vat)
        over = self._bill([1000000.0], car=self.car, ref="FV-2")
        self.assertEqual(self._vat(over), (0.0, 210000.0))
        correction.l10n_cz_par74b_origin_id = over
        self.assertEqual(correction._l10n_cz_par72_allowed(1000.0), 0.0)

    def test_a_par74b_ratio_nets_the_credit_notes_of_the_bill(self):
        """630 000 Kč of VAT deducted 420 000. A credit note for a third
        takes 210 000 of VAT off and gives no deduction back, so the rest
        of the bill carries its VAT deducted in full: a § 74b document of
        it moves all its VAT."""
        bill = self._bill([3000000.0], car=self.car)
        refund = self._bill([1000000.0], car=self.car,
                            move_type="in_refund", ref="OD-1", post=False)
        refund.reversed_entry_id = bill
        refund.action_post()
        self.assertEqual(self._vat(refund), (0.0, 210000.0))
        correction = self.env["account.move"].new({
            "move_type": "in_refund", "company_id": self.company.id,
            "l10n_cz_par74b_origin_id": bill.id})
        self.assertEqual(
            correction._l10n_cz_par72_allowed(420000.0), 420000.0)
        self.assertEqual(
            correction._l10n_cz_par72_allowed(105000.0), 105000.0)

    def test_the_depreciation_limit_goes_to_the_register(self):
        if "tax_vehicle_cap_amount" not in self.company._fields:
            self.assertEqual(
                self.company._l10n_cz_set_vehicle_depreciation_cap(), 0)
            return
        self.company.tax_vehicle_cap_amount = 0.0
        self.assertEqual(
            self.company._l10n_cz_set_vehicle_depreciation_cap(), 1)
        self.assertEqual(self.company.tax_vehicle_cap_amount, 2000000.0)
        self.company.tax_vehicle_cap_amount = 1500000.0
        self.company._l10n_cz_set_vehicle_depreciation_cap()
        self.assertEqual(self.company.tax_vehicle_cap_amount, 1500000.0,
                         "a limit somebody set is theirs")

    # ------------------------------------------------------------------
    # zákon č. 180/2026 Sb.: § 72 odst. 3, 4 and 10 repealed from 1. 1. 2027
    # ------------------------------------------------------------------
    def test_from_2027_there_is_no_limit(self):
        bill = self._bill([3000000.0], car=self.car, bill_date="2027-01-15")
        self.assertFalse(bill._l10n_cz_par72_applies())
        self.assertEqual(self._vat(bill), (630000.0, 0.0))

    def test_2026_bill_for_a_car_usable_from_2027_has_no_limit(self):
        """§ 33 odst. 5: a right that arose from 1. 1. 2024 for a car made
        usable from 1. 1. 2027 (an advance paid in 2026, say)."""
        bill = self._bill([3000000.0], car=self.car, bill_date="2026-11-20",
                          usable="2027-01-10")
        self.assertEqual(self._vat(bill), (630000.0, 0.0))
        self.assertFalse(bill.l10n_cz_par72_increase_due,
                         "nothing was lost to the limit")

    def test_a_car_usable_in_2026_keeps_the_limit(self):
        bill = self._bill([3000000.0], car=self.car, bill_date="2026-11-20",
                          usable="2026-12-01")
        self.assertEqual(self._vat(bill), (420000.0, 210000.0))
        plain = self._bill([3000000.0], bill_date="2026-11-20", ref="FV-2")
        self.assertEqual(self._vat(plain), (420000.0, 210000.0),
                         "with no day given the bill is usable when made")

    def test_an_improvement_from_2027_is_deducted_in_full(self):
        """The car stays where the limit left it; an improvement whose
        right arises in 2027 is outside the repealed paragraphs."""
        self._bill([2000000.0], car=self.car)
        improvement = self._bill([400000.0], car=self.car,
                                 bill_date="2027-03-01", ref="TZ-1")
        self.assertEqual(self._vat(improvement), (84000.0, 0.0))

    def test_a_2026_improvement_usable_from_2027_is_deducted_in_full(self):
        self._bill([2000000.0], car=self.car)
        improvement = self._bill([400000.0], car=self.car,
                                 bill_date="2026-12-10", ref="TZ-1",
                                 usable="2027-02-01")
        self.assertEqual(self._vat(improvement), (84000.0, 0.0))

    def test_an_uncapped_bill_uses_none_of_the_limit(self):
        """A 2026 improvement of a car usable in 2025, after a 2026 bill
        that was outside the limit: only the capped documents add up."""
        self._bill([1500000.0], car=self.car)                  # 315 000
        self._bill([500000.0], car=self.car, bill_date="2026-11-01",
                   ref="TZ-1", usable="2027-01-05")            # outside
        later = self._bill([500000.0], car=self.car, bill_date="2026-12-01",
                           ref="TZ-2")
        self.assertEqual(self._vat(later), (105000.0, 0.0))

    def test_a_2027_credit_note_of_a_capped_car_stays_in_the_limit(self):
        """§ 33 odst. 4: a change of the deduction takes the amount of
        § 72 odst. 3 into account."""
        self._bill([3000000.0], car=self.car)              # 630 000, 420 000
        credit = self._bill([500000.0], car=self.car, move_type="in_refund",
                            bill_date="2027-02-01", ref="DOB-1")
        self.assertTrue(credit._l10n_cz_par72_applies())
        self.assertEqual(self._vat(credit), (0.0, 105000.0))

    def test_odst_6_flags_a_capped_bill_of_a_car_usable_from_2027(self):
        bill = self._bill([3000000.0], car=self.car, bill_date="2026-11-20")
        self.assertEqual(self._vat(bill), (420000.0, 210000.0))
        self.assertFalse(bill.l10n_cz_par72_increase_due)
        # The car turned out to be made usable in January: the posted bill
        # keeps its split, and is flagged for the dodatečné přiznání.
        bill.l10n_cz_par72_usable_date = "2027-01-12"
        self.assertEqual(self._vat(bill), (420000.0, 210000.0))
        self.assertTrue(bill.l10n_cz_par72_increase_due)
        Move = self.env["account.move"]
        self.assertEqual(
            Move.search([("l10n_cz_par72_increase_due", "=", True),
                         ("company_id", "=", self.company.id)]), bill)
        self.assertNotIn(bill, Move.search([
            ("l10n_cz_par72_increase_due", "=", False),
            ("id", "=", bill.id)]))


@tagged("post_install", "-at_install")
class TestCzVehicleExpenseControlStatement(TestCzVehicleExpense):
    """B.2 of the kontrolní hlášení; skipped without l10n_cz_kh."""

    def test_b2_has_the_full_base_and_the_capped_tax(self):
        version = self.env.ref(
            "l10n_cz_kh.cz_kh_version_2025", raise_if_not_found=False)
        if not version:
            self.skipTest("l10n_cz_kh is not installed")
        self.company.write({
            "street": "Diabasová 1141/11", "zip": "155 00",
            "city": "Praha 13", "phone": "+420 511 447 174",
            "email": "dph@example.cz",
            "l10n_cz_epo_signatory_first_name": "Jana",
            "l10n_cz_epo_signatory_last_name": "Nováková",
            "l10n_cz_epo_signatory_position": "jednatelka",
        })
        self._bill([10000000.0], ref="FV-AUTO-1")
        st = self.env["cssk.control.statement"].create({
            "company_id": self.company.id, "version_id": version.id,
            "date_from": "2025-03-01", "date_to": "2025-03-31",
            "period_type": "month",
            "statement_type_id": self.env.ref("l10n_cz_kh.cz_kh_type_B").id,
        })
        st.action_compute_lines()
        self.assertEqual(len(st.cz_b2_ids), 1)
        self.assertAlmostEqual(st.cz_b2_ids.base_std, 10000000.0, places=2)
        self.assertAlmostEqual(st.cz_b2_ids.tax_std, 420000.0, places=2)
