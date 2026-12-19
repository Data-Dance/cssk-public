# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Confirming a Slovak customer invoice fills an empty taxable supply date
with the invoice date, and leaves everything it should not touch alone."""

from datetime import date

from freezegun import freeze_time

from odoo import Command
from odoo.tests import Form, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

TODAY = "2026-12-19"
DAY = date(2026, 12, 10)


@tagged("post_install", "-at_install")
@freeze_time(TODAY)
class TestSupplyDateFill(AccountTestInvoicingCommon):
    chart_template = "generic_coa"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.accounts = {}
        cls.sk = cls._country_company("SK")
        cls.hu = cls._country_company("HU")

    @classmethod
    def _country_company(cls, code):
        country = cls.env.ref("base.%s" % code.lower())
        company = cls._create_company(
            name="Supply date %s" % code, country_id=country.id,
            currency_id=cls.env.ref("base.EUR").id)
        company.account_fiscal_country_id = country
        cls.accounts[company] = cls.collect_company_accounting_data(company)
        return company

    def _draft(self, company=None, move_type="out_invoice", day=DAY, **vals):
        company = company or self.sk
        data = self.accounts[company]
        account = data["default_account_revenue"] \
            if move_type.startswith("out_") else data["default_account_expense"]
        return self.env["account.move"].with_company(company).create(dict({
            "move_type": move_type, "partner_id": self.partner_a.id,
            "invoice_date": day,
            "invoice_line_ids": [Command.create({
                "name": "x", "price_unit": 100.0, "account_id": account.id,
                "tax_ids": [Command.clear()]})],
        }, **vals))

    def test_filled_with_the_invoice_date(self):
        for move_type in ("out_invoice", "out_refund"):
            move = self._draft(move_type=move_type)
            self.assertFalse(move.taxable_supply_date, move_type)
            move.action_post()
            self.assertEqual(move.taxable_supply_date, DAY, move_type)
            self.assertEqual(move.date, DAY, move_type)

    def test_follows_an_invoice_date_changed_on_the_draft(self):
        move = self._draft(day=date(2026, 11, 28))
        move.invoice_date = DAY
        move.action_post()
        self.assertEqual(move.taxable_supply_date, DAY)

    def test_no_invoice_date_means_today(self):
        with freeze_time("2026-11-28"):
            move = self._draft(day=False)
        move.action_post()
        self.assertEqual(str(move.invoice_date), TODAY)
        self.assertEqual(str(move.taxable_supply_date), TODAY)
        self.assertEqual(str(move.date), TODAY)

    def test_an_entered_date_is_kept(self):
        supplied = date(2026, 11, 28)
        move = self._draft(taxable_supply_date=supplied)
        move.action_post()
        self.assertEqual(move.taxable_supply_date, supplied)

    def test_left_empty(self):
        """Vendor bills, receipts and companies of other countries."""
        for company, move_type in ((self.sk, "in_invoice"),
                                   (self.sk, "in_refund"),
                                   (self.sk, "out_receipt"),
                                   (self.hu, "out_invoice")):
            move = self._draft(company=company, move_type=move_type)
            move.action_post()
            self.assertEqual(move.state, "posted")
            self.assertFalse(move.taxable_supply_date,
                             (company.name, move_type))

    def test_period_is_not_moved(self):
        """An accounting date in another month, by hand or by a lock date,
        keeps deciding the VAT period: the date stays empty."""
        by_hand = self._draft(day=date(2026, 11, 28))
        by_hand.date = DAY
        by_hand.action_post()
        self.assertFalse(by_hand.taxable_supply_date)
        self.assertEqual(by_hand.date, DAY)

        locked = self._draft(day=date(2026, 11, 28))
        self.sk.sale_lock_date = date(2026, 11, 30)
        locked.action_post()
        self.assertFalse(locked.taxable_supply_date)
        self.assertGreater(locked.date, date(2026, 11, 30))

    def test_accounting_date_and_rate_entered_by_hand_survive(self):
        usd = self.env.ref("base.USD")
        usd.active = True
        move = self._draft(currency_id=usd.id)
        move.date = date(2026, 12, 12)
        move.invoice_currency_rate = 1.2345
        balance = move.invoice_line_ids.balance
        move.action_post()
        self.assertEqual(move.taxable_supply_date, DAY)
        self.assertEqual(move.date, date(2026, 12, 12))
        self.assertAlmostEqual(move.invoice_currency_rate, 1.2345)
        self.assertAlmostEqual(move.invoice_line_ids.balance, balance)

    def test_scheduled_document_is_filled_when_posted(self):
        future = date(2026, 12, 28)
        move = self._draft(day=future)
        move._post(soft=True)
        self.assertEqual(move.state, "draft")
        self.assertFalse(move.taxable_supply_date)
        with freeze_time("2026-12-28"):
            move._post(soft=True)
        self.assertEqual(move.state, "posted")
        self.assertEqual(move.taxable_supply_date, future)

    def test_placeholder(self):
        self.assertTrue(self._draft().taxable_supply_date_placeholder)
        self.assertFalse(
            self._draft(move_type="in_invoice").taxable_supply_date_placeholder)
        self.assertFalse(
            self._draft(company=self.hu).taxable_supply_date_placeholder)
        form = Form(self.env["account.move"].with_company(self.sk)
                    .with_context(default_move_type="out_invoice"))
        self.assertTrue(form.taxable_supply_date_placeholder)
