# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""A Slovak customer invoice issued after the supply is booked on the day of
supply, and nothing else moves."""

import importlib.util
from datetime import date

from freezegun import freeze_time
from lxml import etree

from odoo import Command
from odoo.tests import Form, tagged
from odoo.tools.misc import file_path

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.addons.l10n_cssk_core.hooks import post_init_hook

TODAY = "2026-12-05"
ISSUED = date(2026, 12, 5)
SUPPLIED = date(2026, 11, 30)


@tagged("post_install", "-at_install")
@freeze_time(TODAY)
class TestAccountingDateFromSupply(AccountTestInvoicingCommon):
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
            name="Accounting date %s" % code, country_id=country.id,
            currency_id=cls.env.ref("base.EUR").id)
        company.account_fiscal_country_id = country
        cls.accounts[company] = cls.collect_company_accounting_data(company)
        return company

    def _draft(self, company=None, move_type="out_invoice", day=ISSUED,
               supplied=SUPPLIED, **vals):
        company = company or self.sk
        data = self.accounts[company]
        account = data["default_account_revenue"] \
            if move_type.startswith("out_") else data["default_account_expense"]
        return self.env["account.move"].with_company(company).create(dict({
            "move_type": move_type, "partner_id": self.partner_a.id,
            "invoice_date": day, "taxable_supply_date": supplied,
            "invoice_line_ids": [Command.create({
                "name": "x", "price_unit": 100.0, "account_id": account.id,
                "tax_ids": [Command.clear()]})],
        }, **vals))

    def _posted(self, **kwargs):
        move = self._draft(**kwargs)
        move.action_post()
        self.assertEqual(move.state, "posted")
        return move

    # -- the rule ------------------------------------------------------
    def test_booked_in_the_period_of_the_supply(self):
        for move_type in ("out_invoice", "out_refund"):
            move = self._posted(move_type=move_type)
            self.assertEqual(move.date, SUPPLIED, move_type)
            self.assertEqual(move.invoice_date, ISSUED, move_type)
            # The ledgers read the lines: revenue and receivable alike.
            self.assertEqual(set(move.line_ids.mapped("date")), {SUPPLIED})

    def test_due_date_still_runs_from_the_invoice_date(self):
        term = self.env.ref("account.account_payment_term_15days")
        move = self._posted(invoice_payment_term_id=term.id)
        self.assertEqual(move.date, SUPPLIED)
        self.assertEqual(move.invoice_date_due, date(2026, 12, 20))

    def test_date_entered_on_an_existing_draft(self):
        move = self._draft(supplied=False)
        self.assertEqual(move.date, ISSUED)
        move.taxable_supply_date = SUPPLIED
        self.assertEqual(move.date, SUPPLIED)
        move.taxable_supply_date = False
        self.assertEqual(move.date, ISSUED)

    def test_without_an_invoice_date(self):
        """The invoice date core fills in on posting does not undo it."""
        move = self._posted(day=False)
        self.assertEqual(move.invoice_date, ISSUED)
        self.assertEqual(move.date, SUPPLIED)

    def test_new_year(self):
        """December invoiced in January is the old year's revenue, and its
        number is one of the old year."""
        with freeze_time("2027-01-05"):
            move = self._posted(day=date(2027, 1, 5),
                                supplied=date(2026, 12, 31))
            self.assertEqual(move.date, date(2026, 12, 31))
            self.assertIn("2026", move.name)
            own = self._posted(day=date(2027, 1, 5),
                               supplied=date(2027, 1, 5))
            self.assertIn("2027", own.name)

    def test_locked_period(self):
        """The entry goes to the open period, the supply date stays."""
        self.sk.sale_lock_date = SUPPLIED
        move = self._draft()
        self.assertTrue(move.tax_lock_date_message)
        move.action_post()
        self.assertEqual(move.state, "posted")
        self.assertEqual(move.date, ISSUED)
        self.assertEqual(move.taxable_supply_date, SUPPLIED)

    # -- what does not move --------------------------------------------
    def test_supply_after_the_invoice(self):
        """The Confirm button posts it now; an accounting date ahead of today
        would open the wizard that only schedules it."""
        move = self._draft(supplied=date(2026, 12, 31))
        self.assertEqual(move.date, ISSUED)
        self.assertFalse(move.action_validate_moves_with_confirmation())
        self.assertEqual(move.state, "posted")
        self.assertTrue(move.name)
        self.assertEqual(move.date, ISSUED)

    def test_other_documents(self):
        for company, move_type in ((self.sk, "in_invoice"),
                                   (self.sk, "in_refund"),
                                   (self.sk, "out_receipt"),
                                   (self.hu, "out_invoice")):
            with_date = self._draft(company=company, move_type=move_type)
            without = self._draft(company=company, move_type=move_type,
                                  supplied=False)
            self.assertEqual(with_date.date, without.date,
                             (company.name, move_type))
            self.assertNotEqual(with_date.date, SUPPLIED)

    def test_accounting_date_given_explicitly(self):
        """An import or an integration that states the date keeps it."""
        given = date(2026, 12, 3)
        self.assertEqual(self._posted(date=given).date, given)

    def test_reversal(self):
        """The credit note takes its own dates, not those of the invoice."""
        invoice = self._posted()
        wizard = self.env["account.move.reversal"].with_company(
            self.sk).with_context(
            active_model="account.move", active_ids=invoice.ids).create(
            {"date": ISSUED, "journal_id": invoice.journal_id.id})
        wizard.refund_moves()
        refund = wizard.new_move_ids
        self.assertEqual(refund.move_type, "out_refund")
        refund.action_post()
        self.assertEqual(refund.date, ISSUED)

    # -- the setting ---------------------------------------------------
    def test_switched_off(self):
        self.sk.cssk_accounting_date_from_supply = False
        self.assertEqual(self._posted().date, ISSUED)

    def test_since(self):
        self.sk.cssk_accounting_date_from_supply_since = date(2026, 12, 1)
        self.assertEqual(self._posted().date, ISSUED)
        self.sk.cssk_accounting_date_from_supply_since = SUPPLIED
        self.assertEqual(self._posted().date, SUPPLIED)

    def test_changing_the_setting_leaves_posted_documents(self):
        self.sk.cssk_accounting_date_from_supply = False
        move = self._posted()
        self.sk.cssk_accounting_date_from_supply = True
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertEqual(move.date, ISSUED)

    def test_install_leaves_existing_books_alone(self):
        self._posted()
        self._draft(company=self.hu)
        self.assertTrue(self.sk.cssk_accounting_date_from_supply)
        post_init_hook(self.env)
        self.assertFalse(self.sk.cssk_accounting_date_from_supply)
        self.assertTrue(self.hu.cssk_accounting_date_from_supply)

    def test_upgrade_leaves_existing_books_alone(self):
        spec = importlib.util.spec_from_file_location(
            "cssk_accounting_date_pre_migrate",
            file_path("l10n_cssk_core/migrations/19.0.1.32.0/pre-migrate.py"))
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        self._posted()
        self.env.flush_all()
        companies = self.sk | self.hu
        self.env.cr.execute(
            "UPDATE res_company SET cssk_accounting_date_from_supply = NULL"
            " WHERE id IN %s", [tuple(companies.ids)])
        script.migrate(self.env.cr, "19.0.1.31.0")
        self.env.invalidate_all()
        self.assertFalse(self.sk.cssk_accounting_date_from_supply)
        self.assertTrue(self.hu.cssk_accounting_date_from_supply)
        # A second run does not overwrite a choice made since.
        self.sk.cssk_accounting_date_from_supply = True
        self.env.flush_all()
        script.migrate(self.env.cr, "19.0.1.31.0")
        self.env.invalidate_all()
        self.assertTrue(self.sk.cssk_accounting_date_from_supply)

    # -- the screens ---------------------------------------------------
    def test_draft_form_moves_the_accounting_date(self):
        # Only l10n_sk shows the taxable supply date on the form (core's
        # show_taxable_supply_date is False everywhere else), so a database
        # without it, such as a Czech one, has no field to type into.
        if self.env["ir.module.module"]._get("l10n_sk").state != "installed":
            self.skipTest("l10n_sk is not installed")
        form = Form(self.env["account.move"].with_company(self.sk)
                    .with_context(default_move_type="out_invoice"))
        form.invoice_date = ISSUED
        form.taxable_supply_date = SUPPLIED
        self.assertEqual(form.date, SUPPLIED)

    def test_draft_form_shows_the_accounting_date(self):
        arch = etree.fromstring(self.env["account.move"].get_views(
            [(self.env.ref("account.view_move_form").id, "form")]
        )["views"]["form"]["arch"])
        nodes = arch.xpath(
            "//group[@id='header_right_group']/field[@name='date']")
        self.assertEqual(len(nodes), 2)
        core, ours = nodes
        self.assertFalse(core.get("readonly") == "1")
        self.assertEqual(ours.get("readonly"), "1")

    def test_accounting_date_filter_on_customer_lists(self):
        arch = etree.fromstring(self.env["account.move"].with_context(
            default_move_type="out_invoice").get_views(
            [(self.env.ref("account.view_account_invoice_filter").id,
              "search")])["views"]["search"]["arch"])
        node, = arch.xpath("//filter[@name='date']")
        self.assertFalse(node.get("invisible"))
