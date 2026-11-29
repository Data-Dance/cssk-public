from lxml import etree

from datetime import date

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPeriodPicker(TransactionCase):
    """The reported month is picked as a month (widget cssk_period of
    l10n_cssk_core), and a new transaction tax notice opens on the last closed month."""

    def test_a_new_notice_opens_on_the_last_closed_month(self):
        today = fields.Date.context_today(self.env["l10n.sk.transaction.tax"])
        period = self.env["l10n.sk.transaction.tax"].default_get(["period"])["period"]
        period = fields.Date.to_date(period)
        self.assertEqual(period.day, 1)
        self.assertEqual(
            period, fields.Date.subtract(today.replace(day=1), months=1))

    def test_the_form_picks_a_month(self):
        arch = etree.fromstring(
            self.env["l10n.sk.transaction.tax"].get_view(view_type="form")["arch"])
        picker = arch.xpath("//field[@name='period']")
        self.assertEqual(len(picker), 1)
        self.assertEqual(picker[0].get("widget"), "cssk_period")
        self.assertIn("'period_type': 'month'", picker[0].get("options"))

    def test_the_export_refuses_a_month_the_form_cannot_be_filed_for(self):
        """Checked at export, not on save, as for the other monthly and
        quarterly filings."""
        Notice = self.env["l10n.sk.transaction.tax"].with_context(lang="en_US")
        with self.assertRaisesRegex(UserError, "first day"):
            Notice.new({"period": date(2026, 5, 15)})._cssk_check_period_for_export()
        with self.assertRaisesRegex(UserError, "January 2026"):
            Notice.new({"period": date(2025, 12, 1)})._cssk_check_period_for_export()
        self.assertTrue(
            Notice.new({"period": date(2026, 5, 1)})._cssk_check_period_for_export())
