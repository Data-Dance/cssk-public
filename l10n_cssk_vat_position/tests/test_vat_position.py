# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

from freezegun import freeze_time

from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestVatPosition(AccountTestInvoicingCommon):
    """On the Slovak return: the country module ships the form versions the
    position reads. Skipped where it is not installed."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        if "l10n_sk_vat_return" not in cls.env.registry._init_modules:
            cls.skipTest(cls, "needs l10n_sk_vat_return for a form version")
        cls.company = cls.company_data["company"]
        cls.company.write({"vat": "SK2023456787", "city": "Bratislava",
                           "country_id": cls.env.ref("base.sk").id})
        ref = lambda x: cls.env.ref("account.%s_%s" % (cls.company.id, x))
        cls.sale23 = ref("vy_tuz_23")
        cls.purchase23 = ref("vs_tuz_23")

    def _position(self, date_from="2026-06-01", date_to="2026-06-30"):
        return self.env["cssk.vat.position"].create({
            "company_id": self.company.id, "period_type": "month",
            "date_from": date_from, "date_to": date_to,
        })

    def _sale(self, amount, date="2026-06-10", post=True):
        return self.init_invoice("out_invoice", partner=self.partner_a, invoice_date=date,
                                 amounts=[amount], taxes=self.sale23, post=post)

    def _bill(self, amount, date="2026-06-12", partner=None, post=True):
        return self.init_invoice("in_invoice", partner=partner or self.partner_b,
                                 invoice_date=date, amounts=[amount],
                                 taxes=self.purchase23, post=post)

    def test_posted_figure_is_the_returns_own(self):
        self._sale(1000.0)
        self._bill(200.0)
        position = self._position()
        ret = self.env["cssk.vat.return"].create({
            "company_id": self.company.id, "period_type": "month",
            "date_from": "2026-06-01", "date_to": "2026-06-30",
        })
        ret.action_compute_lines()
        self.assertEqual(position.version_id, ret.version_id)
        self.assertAlmostEqual(position.posted_to_pay, ret.to_pay)
        self.assertAlmostEqual(position.posted_to_pay, 230.0 - 46.0)
        self.assertEqual(position.return_id, ret)

    def test_drafts_are_shown_beside_the_posted(self):
        self._sale(1000.0)
        self._bill(500.0, post=False)
        self._sale(100.0, date="2026-07-02", post=False)  # another period
        position = self._position()
        self.assertAlmostEqual(position.posted_to_pay, 230.0)
        self.assertAlmostEqual(position.draft_to_pay, 230.0 - 115.0)
        self.assertEqual(position.draft_count, 1)
        self.assertIn("r32", position.rows_html)
        # The form's helper aggregates are not rows of the tlačivo.
        self.assertNotIn("r_net", position.rows_html)
        self.assertNotIn("(internal)", position.rows_html)

    def test_a_regular_supplier_missing_from_the_period_is_expected(self):
        for month in ("2026-03-05", "2026-04-05", "2026-05-05"):
            self._bill(100.0, date=month)
        self._sale(1000.0)
        position = self._position()
        self.assertEqual(position.expected_count, 1)
        self.assertAlmostEqual(position.expected_vat, 23.0)
        self.assertAlmostEqual(position.forecast_to_pay, 230.0 - 23.0)
        self.assertIn(self.partner_b.name, position.expected_html)

        self._bill(100.0, post=False)  # its June bill arrives as a draft
        position = self._position()
        self.assertEqual(position.expected_count, 0)
        self.assertAlmostEqual(position.forecast_to_pay, 230.0 - 23.0)

    def test_two_bills_in_four_periods_are_not_a_pattern(self):
        for month in ("2026-04-05", "2026-05-05"):
            self._bill(100.0, date=month)
        self.assertEqual(self._position().expected_count, 0)

    def test_the_excess_carried_in_lowers_the_payment(self):
        self.env["cssk.vat.return"].create({
            "company_id": self.company.id, "period_type": "month",
            "date_from": "2026-05-01", "date_to": "2026-05-31",
            "excess_carried_out": 50.0,
        })
        self._sale(1000.0)
        position = self._position()
        self.assertAlmostEqual(position.carried_in, 50.0)
        self.assertAlmostEqual(position.posted_to_pay, 180.0)

    def test_due_date_moves_off_the_weekend(self):
        # 25 July 2026 is a Saturday.
        self.assertEqual(self._position().due_date, datetime.date(2026, 7, 27))

    def test_a_deduction_in_another_period_is_listed_on_both(self):
        bill = self._bill(100.0, post=False)
        bill.cssk_vat_deduction_date = "2026-07-05"
        bill.action_post()
        june, july = self._position(), self._position("2026-07-01", "2026-07-31")
        self.assertEqual(june.deferred_count, 1)
        self.assertAlmostEqual(june.posted_to_pay, 0.0)
        self.assertEqual(july.deferred_count, 1)
        self.assertAlmostEqual(july.posted_to_pay, -23.0)

    def _channel(self):
        channel = self.env["discuss.channel"].create({"name": "Tax cockpit", "channel_type": "channel"})
        self.company.cssk_vat_position_channel_id = channel
        return channel

    def test_the_weekly_digest_posts_the_open_period_with_its_alerts(self):
        channel = self._channel()
        for month in ("2026-03-05", "2026-04-05", "2026-05-05"):
            self._bill(100.0, date=month)
        self._sale(100000.0)
        with freeze_time("2026-07-20"):
            self.env["cssk.vat.position"]._cron_cssk_post_digest()
        message = channel.message_ids[:1]
        self.assertTrue(message)
        body = str(message.body)
        self.assertIn("VAT position 06/2026", body)
        self.assertIn(self.partner_b.name, body, "the missing regular supplier")
        self.assertIn("higher than", body, "23 000 to pay, nothing on the bank")
        self.assertIn("not exported yet", body, "due on 27 July")
        self.assertEqual(message.author_id, self.env.ref("base.partner_root"))

    def test_no_channel_no_digest(self):
        self._sale(1000.0)
        before = self.env["mail.message"].search_count([("model", "=", "discuss.channel")])
        self.env["cssk.vat.position"]._cron_cssk_post_digest()
        self.assertEqual(
            self.env["mail.message"].search_count([("model", "=", "discuss.channel")]), before)

    def test_post_now_from_the_screen(self):
        channel = self._channel()
        self._position().action_post_digest()
        self.assertIn("VAT position 06/2026", str(channel.message_ids[:1].body))

    def test_it_opens_on_the_period_still_to_file(self):
        Position = self.env["cssk.vat.position"].with_company(self.company)
        with freeze_time("2026-07-10"):
            self.assertEqual(Position.default_get(["date_from"])["date_from"],
                             datetime.date(2026, 6, 1))
            ret = self.env["cssk.vat.return"].create({
                "company_id": self.company.id, "period_type": "month",
                "date_from": "2026-06-01", "date_to": "2026-06-30",
            })
            ret.state = "exported"
            self.assertEqual(Position.default_get(["date_from"])["date_from"],
                             datetime.date(2026, 7, 1))
        with freeze_time("2026-07-28"):
            ret.state = "draft"
            self.assertEqual(Position.default_get(["date_from"])["date_from"],
                             datetime.date(2026, 7, 1), "June is overdue, July is open")
