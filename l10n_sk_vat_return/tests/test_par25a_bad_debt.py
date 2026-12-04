# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""§ 25a oprava základu dane pri nevymožiteľnej pohľadávke (creditor side).

Stock ``l10n_sk`` ships the ``vy_bad_debt_*`` taxes with r26/r27 on the invoice
legs only, so the relief — issued as a dobropis (``out_refund``) — reached no
row of the DP DPH. ``_cssk_sk_tag_bad_debt_refund_legs`` carries r26/r27 onto
the refund legs as well, and these tests pin that the opravný doklad now lands
on r26 (rozdiel v základe dane) and r27 (rozdiel v dani) with the relief sign:
a reduction of the output tax due, hence negative.
"""

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestSkPar25a(AccountTestInvoicingCommon):

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cid = cls.company.id
        cls.bad_debt_23 = cls.env.ref("account.%s_vy_bad_debt_23" % cid)
        cls.sk = cls.env.ref("base.sk")
        cls.Tag = cls.env["account.account.tag"]
        cls.tag26 = cls.Tag._get_tax_tags("26", cls.sk.id)
        cls.tag27 = cls.Tag._get_tax_tags("27", cls.sk.id)
        # A domestic SK platiteľ whose debt went bad.
        cls.debtor = cls.env["res.partner"].create({
            "name": "Dlžník SK", "country_id": cls.sk.id,
            "vat": "SK2020317068"})
        cls.version = cls.env.ref("l10n_sk_vat_return.dph_version_2025")

    def _legs(self, repartition_type):
        return self.bad_debt_23.refund_repartition_line_ids.filtered(
            lambda r: r.repartition_type == repartition_type)

    def test_refund_legs_carry_r26_and_r27(self):
        # The chart hook ran in setUpClass; the relief document's legs are now
        # tagged, base -> r26, tax -> r27.
        self.assertTrue(self._legs("base").tag_ids & self.tag26,
                        "base refund leg must carry r26")
        self.assertTrue(self._legs("tax").tag_ids & self.tag27,
                        "tax refund leg must carry r27")

    def test_invoice_legs_keep_r26_r27_for_the_ods_8_re_increase(self):
        # The upstream tags on the invoice legs are left intact — those report
        # the § 25a ods. 8 re-increase when the debt is later paid.
        inv_base = self.bad_debt_23.invoice_repartition_line_ids.filtered(
            lambda r: r.repartition_type == "base")
        inv_tax = self.bad_debt_23.invoice_repartition_line_ids.filtered(
            lambda r: r.repartition_type == "tax")
        self.assertTrue(inv_base.tag_ids & self.tag26)
        self.assertTrue(inv_tax.tag_ids & self.tag27)

    def _return(self):
        ret = self.env["cssk.vat.return"].create({
            "company_id": self.company.id, "version_id": self.version.id,
            "date_from": "2026-06-01", "date_to": "2026-06-30",
            "period_type": "month",
            "statement_type_id": self.version.statement_type_ids[0].id,
        })
        ret.action_compute_lines()
        return {line.code: line.value for line in ret.line_ids}

    def test_relief_lands_on_r26_r27_as_a_reduction(self):
        # The opravný doklad: a dobropis for the unpaid 1 000 @ 23 %.
        self.init_invoice(
            "out_refund", partner=self.debtor, invoice_date="2026-06-10",
            amounts=[1000.0], taxes=self.bad_debt_23, post=True)
        vals = self._return()
        # r26 = rozdiel v základe dane, r27 = rozdiel v dani, both negative:
        # the relief reduces the output tax the creditor must pay.
        self.assertAlmostEqual(vals["r26"], -1000.0, places=2)
        self.assertAlmostEqual(vals["r27"], -230.0, places=2)

    def test_hook_is_idempotent(self):
        before = (self._legs("base").tag_ids | self._legs("tax").tag_ids)
        self.env["account.chart.template"]._cssk_sk_tag_bad_debt_refund_legs(
            self.company)
        after = (self._legs("base").tag_ids | self._legs("tax").tag_ids)
        self.assertEqual(before, after, "re-running must not add tags twice")

    def _untag_as_before_the_fix(self, move):
        """Take r26/r27 off the refund legs and off the move's lines, the
        state of a relief booked before the legs were tagged."""
        tags = self.tag26 | self.tag27
        for rep in self.bad_debt_23.refund_repartition_line_ids:
            rep.tag_ids -= tags
        self.env.flush_all()
        self.env.cr.execute(
            "DELETE FROM account_account_tag_account_move_line_rel "
            "WHERE account_move_line_id = ANY(%s) "
            "AND account_account_tag_id = ANY(%s)",
            [move.line_ids.ids, tags.ids])
        self.env["account.move.line"].invalidate_model(["tax_tag_ids"])

    def test_relief_booked_before_the_fix_is_backfilled(self):
        """The upgrade path: base lines carry no repartition line, so they
        must be found through their taxes, not only the tax lines."""
        refund = self.init_invoice(
            "out_refund", partner=self.debtor, invoice_date="2026-06-10",
            amounts=[1000.0], taxes=self.bad_debt_23, post=True)
        self._untag_as_before_the_fix(refund)
        vals = self._return()
        self.assertAlmostEqual(vals["r26"], 0.0, places=2)
        self.assertAlmostEqual(vals["r27"], 0.0, places=2)

        backfilled = self.env["account.chart.template"] \
            ._cssk_sk_tag_bad_debt_refund_legs(self.company)
        self.assertEqual(backfilled, 2, "one base line and one tax line")
        base = refund.line_ids.filtered(
            lambda l: l.tax_ids and not l.tax_repartition_line_id)
        self.assertTrue(base.tax_tag_ids & self.tag26)
        vals = self._return()
        self.assertAlmostEqual(vals["r26"], -1000.0, places=2)
        self.assertAlmostEqual(vals["r27"], -230.0, places=2)

    def test_backfill_repairs_lines_when_the_legs_are_already_tagged(self):
        """A run that tagged the legs but not the lines is repaired by the
        next run."""
        refund = self.init_invoice(
            "out_refund", partner=self.debtor, invoice_date="2026-06-10",
            amounts=[1000.0], taxes=self.bad_debt_23, post=True)
        self._untag_as_before_the_fix(refund)
        for rep in self.bad_debt_23.refund_repartition_line_ids:
            rep.tag_ids |= (self.tag26 if rep.repartition_type == "base"
                            else self.tag27 if rep.repartition_type == "tax"
                            else rep.tag_ids)
        backfilled = self.env["account.chart.template"] \
            ._cssk_sk_tag_bad_debt_refund_legs(self.company)
        self.assertEqual(backfilled, 2)

    def test_invoice_lines_are_not_given_refund_tags(self):
        """An ods. 8 re-increase (out_invoice) keeps its invoice-leg tags
        only: the base-line backfill picks refund-side lines alone."""
        invoice = self.init_invoice(
            "out_invoice", partner=self.debtor, invoice_date="2026-06-10",
            amounts=[1000.0], taxes=self.bad_debt_23, post=True)
        before = {l.id: l.tax_tag_ids for l in invoice.line_ids}
        self.env["account.chart.template"]._cssk_sk_tag_bad_debt_refund_legs(
            self.company)
        self.env["account.move.line"].invalidate_model(["tax_tag_ids"])
        self.assertEqual({l.id: l.tax_tag_ids for l in invoice.line_ids}, before)
