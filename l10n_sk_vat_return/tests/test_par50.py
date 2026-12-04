from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import UserError
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestSkPar50(AccountTestInvoicingCommon):
    """§ 50 pomerné odpočítanie dane: the coefficient on the K taxes, the
    final coefficient of the year and its settlement on r19."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.company.write({"vat": "SK2023456787", "city": "Bratislava",
                           "country_id": cls.env.ref("base.sk").id})
        cls.version = cls.env.ref("l10n_sk_vat_return.dph_version_2025")
        ref = lambda x: cls.env.ref("account.%s_%s" % (cls.company.id, x))
        cls.tax_k23 = ref("vs_tuz_23_k")
        cls.tax_sale23 = ref("vy_tuz_23")
        cls.tax_exempt = ref("vy_tuz_0")

    def _coefficient(self, year=2026, pct=70.0):
        return self.env["l10n.sk.vat.coefficient"].create({
            "company_id": self.company.id, "year": year, "coefficient": pct,
            "journal_id": self.company_data["default_journal_misc"].id,
            "expense_account_id":
                self.company_data["default_account_expense"].id,
        })

    def _bill(self, amount=1000.0, date="2026-06-10"):
        return self.init_invoice(
            "in_invoice", partner=self.partner_a, invoice_date=date,
            amounts=[amount], taxes=self.tax_k23, post=True)

    @staticmethod
    def _deducted(move):
        """The tax line on the input-VAT account. Odoo 19 posts the
        non-deductible share as a second tax line, on the cost account."""
        return move.line_ids.filtered(
            lambda l: l.tax_line_id and l.tax_repartition_line_id.account_id)

    def _return(self, date_from, date_to, period_type="month"):
        ret = self.env["cssk.vat.return"].create({
            "company_id": self.company.id, "version_id": self.version.id,
            "date_from": date_from, "date_to": date_to,
            "period_type": period_type,
            "statement_type_id": self.version.statement_type_ids[0].id})
        ret.action_compute_lines()
        return {line.code: line.value for line in ret.line_ids}

    def test_the_k_taxes_are_loaded_and_flagged(self):
        for rate in ("23", "19", "5"):
            tax = self.env.ref("account.%s_vs_tuz_%s_k" % (self.company.id, rate))
            self.assertTrue(tax.l10n_sk_par50_proportional)
        # shipped fully deductible until a coefficient is applied
        self.assertEqual(
            sorted(self.tax_k23.invoice_repartition_line_ids.filtered(
                lambda l: l.repartition_type == "tax").mapped("factor_percent")),
            [0.0, 100.0])

    def test_coefficient_splits_the_vat_between_deduction_and_cost(self):
        coef = self._coefficient(pct=70.0)
        coef.action_apply_to_taxes()
        self.assertTrue(coef.applied)
        bill = self._bill(1000.0)
        vat_line = self._deducted(bill)
        self.assertAlmostEqual(vat_line.balance, 161.0, 2)   # 230 × 70 %
        # the non-deductible 69 is costed on the purchase's own account
        expense_account = bill.invoice_line_ids.account_id
        cost = sum(bill.line_ids.filtered(
            lambda l: l.account_id == expense_account).mapped("balance"))
        self.assertAlmostEqual(cost, 1069.0, 2)              # 1000 + 69
        self.assertAlmostEqual(bill.amount_total, 1230.0, 2)
        vals = self._return("2026-06-01", "2026-06-30")
        self.assertAlmostEqual(vals["r19_total"], 161.0, 2)
        self.assertAlmostEqual(vals["r21"], 161.0, 2)

    def test_a_credit_note_corrects_the_deducted_share_only(self):
        self._coefficient(pct=70.0).action_apply_to_taxes()
        credit = self.init_invoice(
            "in_refund", partner=self.partner_a, invoice_date="2026-06-12",
            amounts=[100.0], taxes=self.tax_k23, post=False)
        credit.ref = "DOB-1"
        if "cssk_control_original_ref" in credit._fields:
            # with KV DPH installed, C.2 needs the supplier's numbers
            credit.cssk_control_original_ref = "FA-1"
        credit.action_post()
        vat_line = self._deducted(credit)
        self.assertAlmostEqual(vat_line.balance, -16.1, 2)
        vals = self._return("2026-06-01", "2026-06-30")
        # r28 is signed as a change to the tax due: a smaller deduction is +
        self.assertAlmostEqual(vals["r28"], 16.1, 2)

    def test_final_coefficient_rounds_up(self):
        # 800 with the right to deduct, 199 exempt → 80.08 % → 81 %
        self.init_invoice("out_invoice", partner=self.partner_a,
                          invoice_date="2026-03-01", amounts=[800.0],
                          taxes=self.tax_sale23, post=True)
        self.init_invoice("out_invoice", partner=self.partner_a,
                          invoice_date="2026-04-01", amounts=[199.0],
                          taxes=self.tax_exempt, post=True)
        coef = self._coefficient()
        coef.action_compute_final()
        self.assertAlmostEqual(coef.numerator, 800.0, 2)
        self.assertAlmostEqual(coef.exempt_amount, 199.0, 2)
        self.assertEqual(coef.final_coefficient, 81.0)
        # an exact ratio is not pushed up a percent
        self.init_invoice("out_invoice", partner=self.partner_a,
                          invoice_date="2026-05-01", amounts=[1.0],
                          taxes=self.tax_exempt, post=True)
        coef.action_compute_final()
        self.assertEqual(coef.final_coefficient, 80.0)

    def test_settlement_moves_the_difference_onto_r19(self):
        coef = self._coefficient(pct=70.0)
        coef.action_apply_to_taxes()
        self._bill(1000.0, "2026-03-10")          # 230 VAT, 161 deducted
        coef.write({"final_coefficient": 80.0, "final_computed": True})  # 184 → +23
        coef.action_post_settlement()
        move = coef.settlement_move_id
        self.assertEqual(str(move.date), "2026-12-31")
        tagged_line = move.line_ids.filtered("tax_tag_ids")
        self.assertAlmostEqual(tagged_line.debit, 23.0, 2)
        vals = self._return("2026-12-01", "2026-12-31")
        self.assertAlmostEqual(vals["r19"], 23.0, 2)
        self.assertAlmostEqual(vals["r33"], 23.0, 2)   # an excess deduction
        nxt = self.env["l10n.sk.vat.coefficient"].search([
            ("company_id", "=", self.company.id), ("year", "=", 2027)])
        self.assertEqual(nxt.coefficient, 80.0)
        with self.assertRaises(UserError):
            coef.action_post_settlement()

    def test_a_lower_final_coefficient_returns_part_of_the_deduction(self):
        coef = self._coefficient(pct=70.0)
        coef.action_apply_to_taxes()
        self._bill(1000.0, "2026-03-10")
        coef.write({"final_coefficient": 60.0, "final_computed": True})  # 138 → −23
        coef.action_post_settlement()
        vals = self._return("2026-12-01", "2026-12-31")
        self.assertAlmostEqual(vals["r19"], -23.0, 2)
        self.assertAlmostEqual(vals["r32"], 23.0, 2)

    def test_settlement_needs_a_final_coefficient(self):
        """A 0 % nobody computed is refused; a computed 0 % is not."""
        coef = self._coefficient(pct=70.0)
        coef.action_apply_to_taxes()
        self._bill(1000.0, "2026-03-10")
        with self.assertRaisesRegex(UserError, "final coefficient"):
            coef.action_post_settlement()

    def test_an_exclusion_cannot_make_the_coefficient_negative(self):
        self.init_invoice("out_invoice", partner=self.partner_a,
                          invoice_date="2026-03-01", amounts=[100.0],
                          taxes=self.tax_sale23, post=True)
        coef = self._coefficient()
        coef.excluded_amount = 500.0
        with self.assertRaises(UserError):
            coef.action_compute_final()

    def test_nothing_to_settle_still_carries_the_coefficient_forward(self):
        coef = self._coefficient(pct=70.0)
        coef.write({"final_coefficient": 70.0, "final_computed": True})
        coef.action_post_settlement()
        self.assertFalse(coef.settlement_move_id)
        nxt = self.env["l10n.sk.vat.coefficient"].search([
            ("company_id", "=", self.company.id), ("year", "=", 2027)])
        self.assertEqual(nxt.coefficient, 70.0)
