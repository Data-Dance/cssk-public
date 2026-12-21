# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""§ 46 odst. 1 písm. i): the creditor's correction of a small receivable,
before and after zákon č. 180/2026 Sb."""

from datetime import date

from odoo import Command
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import UserError
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestCzPar46(AccountTestInvoicingCommon):
    @classmethod
    @AccountTestInvoicingCommon.setup_country("cz")
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.company = cls.company_data["company"]
        cls.company.vat = "CZ25663585"
        ref = cls.env["account.chart.template"].ref
        cls.sale21 = ref("l10n_cz_21_domestic_supplies")
        cls.partner = cls.env["res.partner"].create({
            "name": "Dlužník s.r.o.", "vat": "CZ46342958",
            "country_id": cls.env.ref("base.cz").id})

    def _invoice(self, amount, day, due, partner=None):
        move = self.env["account.move"].create({
            "move_type": "out_invoice",
            "partner_id": (partner or self.partner).id,
            "invoice_date": day, "date": day, "taxable_supply_date": day,
            "invoice_date_due": due,
            "invoice_line_ids": [Command.create({
                "name": "zboží", "quantity": 1, "price_unit": amount,
                "tax_ids": [Command.set(self.sale21.ids)]})],
        })
        move.action_post()
        return move

    def _correction(self, invoice, day, ground="i",
                    demands=("2025-06-01", "2025-08-01")):
        refund = invoice._reverse_moves([{
            "date": day, "invoice_date": day, "taxable_supply_date": day}])
        refund.write({
            "l10n_cz_bad_debt": "P",
            "l10n_cz_par46_ground": ground,
            "l10n_cz_par46_demand1_date": demands[0] if demands else False,
            "l10n_cz_par46_demand2_date": demands[1] if demands else False,
        })
        return refund

    # ------------------------------------------------------------------
    # The wording in force until 31. 12. 2026
    # ------------------------------------------------------------------
    def test_old_a_small_receivable_in_december(self):
        invoice = self._invoice(6000.0, "2025-03-10", "2025-03-24")  # 7 260
        refund = self._correction(invoice, "2025-12-15")
        refund.action_post()
        self.assertEqual(refund.state, "posted")

    def test_old_the_last_tax_period_of_the_year(self):
        """§ 46 odst. 9: the correction belongs to December."""
        invoice = self._invoice(6000.0, "2025-03-10", "2025-03-24")
        refund = self._correction(invoice, "2025-11-28")
        with self.assertRaisesRegex(UserError, "odst. 9"):
            refund.action_post()

    def test_old_10000_including_tax(self):
        invoice = self._invoice(10000.0, "2025-03-10", "2025-03-24")  # 12 100
        refund = self._correction(invoice, "2025-12-15")
        with self.assertRaisesRegex(UserError, "bod 1"):
            refund.action_post()

    def test_old_six_months_past_due(self):
        invoice = self._invoice(6000.0, "2025-07-01", "2025-07-20")
        refund = self._correction(invoice, "2025-12-15",
                                  demands=("2025-08-01", "2025-10-01"))
        with self.assertRaisesRegex(UserError, "bod 2"):
            refund.action_post()

    def test_old_20000_per_debtor_and_year(self):
        for n in range(2):
            invoice = self._invoice(6000.0, "2025-03-%02d" % (10 + n),
                                    "2025-03-24")
            self._correction(invoice, "2025-12-15").action_post()
        third = self._invoice(6000.0, "2025-03-12", "2025-03-24")
        refund = self._correction(third, "2025-12-15")
        with self.assertRaisesRegex(UserError, "21780"):
            refund.action_post()
        # another debtor has a cap of its own
        other = self.env["res.partner"].create({"name": "Jiný dlužník"})
        self._correction(self._invoice(6000.0, "2025-03-12", "2025-03-24",
                                       partner=other),
                         "2025-12-15").action_post()

    def test_two_written_demands(self):
        invoice = self._invoice(6000.0, "2025-03-10", "2025-03-24")
        refund = self._correction(invoice, "2025-12-15", demands=None)
        with self.assertRaisesRegex(UserError, "two written demands"):
            refund.action_post()
        refund.l10n_cz_par46_demand1_date = "2025-06-01"
        refund.l10n_cz_par46_demand2_date = "2025-06-01"
        with self.assertRaisesRegex(UserError, "different days"):
            refund.action_post()
        refund.l10n_cz_par46_demand2_date = "2025-12-20"
        with self.assertRaisesRegex(UserError, "different days"):
            refund.action_post()

    # ------------------------------------------------------------------
    # Zákon č. 180/2026 Sb., from 1. 1. 2027
    # ------------------------------------------------------------------
    def test_new_20000_three_months_any_period(self):
        invoice = self._invoice(15000.0, "2026-10-05", "2026-10-19")  # 18 150
        refund = self._correction(invoice, "2027-02-10",
                                  demands=("2026-11-10", "2026-12-10"))
        refund.action_post()
        self.assertEqual(refund.state, "posted")

    def test_new_three_months_past_due(self):
        invoice = self._invoice(15000.0, "2026-11-05", "2026-11-19")
        refund = self._correction(invoice, "2027-02-10",
                                  demands=("2026-12-01", "2027-01-10"))
        with self.assertRaisesRegex(UserError, "2027-02-19"):
            refund.action_post()

    def test_new_100000_per_debtor_and_year(self):
        for n in range(5):                                   # 5 x 18 150
            invoice = self._invoice(15000.0, "2026-09-%02d" % (1 + n),
                                    "2026-09-15")
            self._correction(invoice, "2027-03-01",
                             demands=("2026-11-10", "2026-12-10")
                             ).action_post()
        sixth = self._invoice(15000.0, "2026-09-10", "2026-09-15")
        refund = self._correction(sixth, "2027-03-01",
                                  demands=("2026-11-10", "2026-12-10"))
        with self.assertRaisesRegex(UserError, "100000"):
            refund.action_post()

    def test_a_2024_supply_keeps_the_old_wording_in_2027(self):
        """§ 33 odst. 2: the new wording is for supplies from 1. 1. 2025."""
        invoice = self._invoice(15000.0, "2024-10-01", "2024-10-15")
        refund = self._correction(invoice, "2027-01-15",
                                  demands=("2024-12-01", "2025-02-01"))
        with self.assertRaisesRegex(UserError, "until 31. 12. 2026"):
            refund.action_post()

    def test_a_2024_supply_corrected_in_2027_is_not_tied_to_december(self):
        """Odst. 9 is repealed from 2027 whatever the supply."""
        invoice = self._invoice(6000.0, "2024-10-01", "2024-10-15")
        refund = self._correction(invoice, "2027-02-15",
                                  demands=("2024-12-01", "2025-02-01"))
        refund.action_post()
        self.assertEqual(refund.state, "posted")

    def test_the_cap_sees_credit_notes_posted_together(self):
        refunds = self.env["account.move"]
        for n in range(3):                                   # 3 x 7 260
            invoice = self._invoice(6000.0, "2025-03-%02d" % (10 + n),
                                    "2025-03-24")
            refunds |= self._correction(invoice, "2025-12-15")
        with self.assertRaisesRegex(UserError, "21780"):
            refunds.action_post()

    def test_an_invoice_corrected_twice_counts_once(self):
        invoice = self._invoice(6000.0, "2025-03-10", "2025-03-24")
        first = invoice._reverse_moves([{
            "date": "2025-12-10", "invoice_date": "2025-12-10",
            "taxable_supply_date": "2025-12-10"}])
        first.write({"l10n_cz_bad_debt": "P", "l10n_cz_par46_ground": "i",
                     "l10n_cz_par46_demand1_date": "2025-06-01",
                     "l10n_cz_par46_demand2_date": "2025-08-01"})
        first.invoice_line_ids.price_unit = 2000.0
        first.action_post()
        second = self._correction(invoice, "2025-12-15")
        second.invoice_line_ids.price_unit = 4000.0
        other = self._invoice(6000.0, "2025-03-11", "2025-03-24")
        third = self._correction(other, "2025-12-16")
        second.action_post()
        third.action_post()  # 7 260 + 7 260, not 3 x 7 260
        self.assertEqual(third.state, "posted")

    def test_a_future_dated_correction_waits_for_auto_post(self):
        invoice = self._invoice(6000.0, "2025-03-10", "2025-03-24")
        refund = self._correction(invoice, "2099-11-15")
        refund._post(soft=True)  # odst. 9 would refuse it; not checked yet
        self.assertEqual(refund.state, "draft")

    # ------------------------------------------------------------------
    def test_other_grounds_and_other_documents_are_not_checked(self):
        invoice = self._invoice(50000.0, "2025-03-10", "2025-03-24")
        self._correction(invoice, "2025-05-15", ground="c",
                         demands=None).action_post()
        plain = invoice._reverse_moves([{
            "date": "2025-05-15", "invoice_date": "2025-05-15",
            "taxable_supply_date": "2025-05-15"}])
        plain.action_post()
        self.assertEqual(plain.state, "posted")

    # ------------------------------------------------------------------
    # zdph_44 of the kontrolní hlášení, from 1. 1. 2027
    # ------------------------------------------------------------------
    def test_the_small_receivable_is_s_from_2027(self):
        invoice = self._invoice(6000.0, "2025-03-10", "2025-03-24")
        small = self._correction(invoice, "2027-01-15")
        other = self._correction(invoice, "2027-01-15", ground="c")
        self.assertEqual(small._l10n_cz_zdph_44(date(2027, 1, 1)), "S")
        self.assertEqual(small._l10n_cz_zdph_44(date(2026, 12, 1)), "P")
        self.assertEqual(other._l10n_cz_zdph_44(date(2027, 1, 1)), "P")

    def test_the_flag_s_is_checked_like_ground_i(self):
        invoice = self._invoice(10000.0, "2025-03-10", "2025-03-24")  # 12 100
        refund = self._correction(invoice, "2025-12-15", ground=False)
        refund.l10n_cz_bad_debt = "S"
        with self.assertRaisesRegex(UserError, "bod 1"):
            refund.action_post()

    def test_the_cap_counts_both_ways_of_saying_it(self):
        for n, flag in enumerate("SP"):                      # 2 x 7 260
            refund = self._correction(
                self._invoice(6000.0, "2025-03-%02d" % (10 + n),
                              "2025-03-24"),
                "2025-12-15", ground="i" if flag == "P" else False)
            refund.l10n_cz_bad_debt = flag
            refund.action_post()
        third = self._correction(
            self._invoice(6000.0, "2025-03-15", "2025-03-24"), "2025-12-15")
        with self.assertRaisesRegex(UserError, "21780"):
            third.action_post()
