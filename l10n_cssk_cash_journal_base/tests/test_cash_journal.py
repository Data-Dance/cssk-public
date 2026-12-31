# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestCashJournalCommon(AccountTestInvoicingCommon):
    """Fixtures shared by the denník tests.

    The company is put in the ``de`` regime and given a small category
    catalogue, because the engine reads categories off accounts and a test that
    maps nothing would only ever exercise the review path.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # The reasons for review are matched in English; with Slovak
        # loaded they come out in Slovak.
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.company = cls.env.company
        cls.company.cssk_bookkeeping_regime = "de"
        cls.country = cls.company.country_id or cls.env.ref("base.sk")

        def category(code, name, kind, taxable=True, non_cash=False):
            return cls.env["cssk.cash.category"].create({
                "code": code,
                "name": name,
                "country_id": cls.country.id,
                "kind": kind,
                "taxable": taxable,
                "non_cash": non_cash,
            })

        cls.cat_sales = category("P1", "Predaj výrobkov a služieb", "income")
        cls.cat_other_income = category(
            "PN1", "Ostatný príjem neovplyvňujúci ZD", "income", taxable=False)
        cls.cat_goods = category("V1", "Zásoby", "expense")
        cls.cat_services = category("V2", "Služby", "expense")
        cls.cat_private = category(
            "VN1", "Osobná spotreba", "expense", taxable=False)
        cls.cat_transit = category("C1", "Priebežné položky", "transit",
                                   taxable=False)
        cls.cat_loan_in = category(
            "PN2", "Prijatý úver", "income", taxable=False)
        cls.cat_loan_out = category(
            "VN5", "Splátka istiny", "expense", taxable=False)
        cls.cat_depreciation = category(
            "Z1", "Odpisy", "expense", non_cash=True)

        cls.income_account = cls.company_data["default_account_revenue"]
        cls.expense_account = cls.company_data["default_account_expense"]
        cls.income_account.cssk_cash_category_id = cls.cat_sales
        cls.expense_account.cssk_cash_category_id = cls.cat_goods
        # A second expense account under a different category, so that a
        # document can split across two columns of the denník.
        cls.services_account = cls.expense_account.copy({
            "code": "%s9" % cls.expense_account.code,
        })
        cls.services_account.cssk_cash_category_id = cls.cat_services

        cls.bank_journal = cls.company_data["default_journal_bank"]
        cls.cash_journal = cls.company_data["default_journal_cash"]

        # Transit accounts must be reachable for the chain tests; Odoo creates
        # the suspense account with the chart, so only assert it exists.
        cls.suspense_account = cls.bank_journal.suspense_account_id \
            or cls.company.account_journal_suspense_account_id

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    def _generate(self, date_from="2026-01-01", date_to="2026-12-31"):
        return self.env["cssk.cash.journal.line"]._cssk_regenerate(
            self.company,
            fields.Date.to_date(date_from),
            fields.Date.to_date(date_to),
        )

    def _rows(self):
        return self.env["cssk.cash.journal.line"].search([
            ("company_id", "=", self.company.id),
        ])

    def _pay(self, invoice, amount=None, journal=None, payment_date="2026-03-15"):
        """Register a payment on ``invoice``, optionally partial."""
        wizard = self.env["account.payment.register"].with_context(
            active_model="account.move", active_ids=invoice.ids,
        ).create({
            "payment_date": payment_date,
            "journal_id": (journal or self.bank_journal).id,
        })
        if amount is not None:
            wizard.amount = amount
        return wizard._create_payments()

    def _invoice(self, move_type="out_invoice", lines=None, taxes=None,
                 invoice_date="2026-02-01"):
        tax_ids = taxes if taxes is not None else False
        invoice_lines = []
        for price, account in lines:
            invoice_lines.append({
                "name": "line %s" % price,
                "quantity": 1.0,
                "price_unit": price,
                "account_id": account.id,
                "tax_ids": [(6, 0, tax_ids.ids)] if tax_ids else [(5, 0, 0)],
            })
        invoice = self.env["account.move"].create({
            "move_type": move_type,
            "partner_id": self.partner_a.id,
            "invoice_date": fields.Date.to_date(invoice_date),
            "date": fields.Date.to_date(invoice_date),
            "invoice_line_ids": [(0, 0, vals) for vals in invoice_lines],
        })
        invoice.action_post()
        return invoice


class TestCashJournalGeneration(TestCashJournalCommon):

    def test_models_load(self):
        for model in ("cssk.cash.category", "cssk.cash.journal.line",
                      "cssk.cash.journal.generate"):
            self.assertIn(model, self.env)

    def test_invoice_is_not_a_row_until_it_is_paid(self):
        """The document creates a receivable; only money writes the book."""
        self._invoice(lines=[(1000.0, self.income_account)])
        self._generate()
        self.assertFalse(self._rows())

    def test_full_payment_of_an_untaxed_invoice(self):
        invoice = self._invoice(lines=[(1000.0, self.income_account)])
        self._pay(invoice)
        self._generate()
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        row = rows
        self.assertEqual(row.kind, "income")
        self.assertEqual(row.category_id, self.cat_sales)
        self.assertEqual(row.amount, 1000.0)
        self.assertEqual(row.amount_tax, 0.0)
        self.assertEqual(row.date, fields.Date.to_date("2026-03-15"))
        self.assertEqual(row.source_move_id, invoice)
        self.assertFalse(row.needs_review)
        self.assertTrue(row.taxable)

    def test_vat_is_reported_apart_from_the_base(self):
        """A VAT payer's base is net; the VAT rides in its own column.

        SK § 3 ods. 2 písm. c) (income) and § 21 ods. 2 písm. i) (expenses)
        keep a VAT payer's VAT out of the income-tax base, and the denník has a
        DPH column for exactly this.
        """
        invoice = self._invoice(
            lines=[(1000.0, self.income_account)], taxes=self.tax_sale_a)
        self._pay(invoice)
        self._generate()
        row = self._rows()
        self.assertEqual(len(row), 1)
        tax_rate = self.tax_sale_a.amount / 100.0
        self.assertAlmostEqual(row.amount, 1000.0, places=2)
        self.assertAlmostEqual(row.amount_tax, 1000.0 * tax_rate, places=2)

    def test_partial_payment_is_split_pro_rata(self):
        """Two categories on one bill, half paid: each gets half.

        This is the decision the research flagged — Odoo pro-rates, POHODA
        settles VAT first — so it is asserted rather than assumed.
        """
        bill = self._invoice(
            move_type="in_invoice",
            lines=[(600.0, self.expense_account),
                   (400.0, self.services_account)],
        )
        self._pay(bill, amount=500.0)
        self._generate()
        rows = self._rows().sorted("amount", reverse=True)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows.mapped("kind"), ["expense", "expense"])
        self.assertEqual(
            rows.mapped("category_id"), self.cat_goods | self.cat_services)
        self.assertAlmostEqual(rows[0].amount, 300.0, places=2)
        self.assertAlmostEqual(rows[1].amount, 200.0, places=2)
        self.assertAlmostEqual(sum(rows.mapped("amount")), 500.0, places=2)

    def test_rows_of_one_payment_add_up_to_the_money(self):
        """Rounding must not lose or invent a cent."""
        bill = self._invoice(
            move_type="in_invoice",
            lines=[(33.33, self.expense_account),
                   (33.33, self.services_account),
                   (33.34, self.expense_account)],
        )
        self._pay(bill, amount=50.0)
        self._generate()
        rows = self._rows()
        self.assertAlmostEqual(
            sum(rows.mapped("amount")) + sum(rows.mapped("amount_tax")),
            50.0, places=2)

    def test_line_category_overrides_the_account(self):
        bill = self._invoice(
            move_type="in_invoice", lines=[(100.0, self.expense_account)])
        # A private share of a business bill: the accountant retags the line.
        bill.line_ids.filtered(lambda line: line.display_type == "product") \
            .cssk_cash_category_id = self.cat_private
        self._pay(bill)
        self._generate()
        row = self._rows()
        self.assertEqual(row.category_id, self.cat_private)
        self.assertFalse(row.taxable)

    def test_payment_is_not_counted_twice_through_the_outstanding_account(self):
        """A payment lands on an outstanding account, then on the bank.

        Both are ``asset_cash``, so the naive reading books the money twice.
        Only the journal's own account is money; the rest is a chain to follow.
        """
        invoice = self._invoice(lines=[(1000.0, self.income_account)])
        payment = self._pay(invoice)
        self.assertTrue(payment.outstanding_account_id)
        self._generate()
        rows = self._rows()
        self.assertAlmostEqual(sum(rows.mapped("amount_signed")), 1000.0,
                               places=2)

    def test_direct_bank_expense_takes_the_account_category(self):
        """A bank charge has no invoice; the account carries the category."""
        fee_account = self.services_account
        move = self.env["account.move"].create({
            "journal_id": self.bank_journal.id,
            "date": fields.Date.to_date("2026-04-30"),
            "line_ids": [
                (0, 0, {
                    "account_id": fee_account.id,
                    "name": "Bank charges",
                    "debit": 12.0,
                    "credit": 0.0,
                }),
                (0, 0, {
                    "account_id": self.bank_journal.default_account_id.id,
                    "name": "Bank charges",
                    "debit": 0.0,
                    "credit": 12.0,
                }),
            ],
        })
        move.action_post()
        self._generate()
        row = self._rows()
        self.assertEqual(len(row), 1)
        self.assertEqual(row.kind, "expense")
        self.assertEqual(row.category_id, self.cat_services)
        self.assertEqual(row.amount, 12.0)
        self.assertEqual(row.payment_kind, "bank")

    def _taxed_entry(self, lines, journal=None):
        """A journal entry paying ``lines`` [(account, amount, taxes)] out of
        the bank — the shape the Expenses app and a hand-made entry share."""
        journal = journal or self.bank_journal
        move = self.env["account.move"].create({
            "journal_id": journal.id,
            "date": fields.Date.to_date("2026-05-10"),
            "line_ids": [
                (0, 0, {"account_id": account.id, "name": "Výdavok",
                        "debit": amount, "credit": 0.0,
                        "tax_ids": [(6, 0, taxes.ids)]})
                for account, amount, taxes in lines
            ],
        })
        # Odoo adds the VAT lines; the money leg balances whatever they are.
        total = sum(move.line_ids.mapped("debit")) - sum(move.line_ids.mapped("credit"))
        move.write({"line_ids": [(0, 0, {
            "account_id": journal.default_account_id.id, "name": "Výdavok",
            "debit": 0.0, "credit": total})]})
        move.action_post()
        return move

    def test_an_expense_entry_with_vat_is_one_row(self):
        """"Rozdelilo mi to výdavok do dvoch riadkov — zvlášť základ, zvlášť
        DPH." An entry outside an invoice is one row with its VAT, as a paid
        bill is."""
        tax = self.tax_purchase_a
        move = self._taxed_entry([(self.expense_account, 100.0, tax)])
        tax_lines = move.line_ids.filtered(lambda l: l.display_type == "tax")
        self.assertTrue(tax_lines, "fixture: Odoo computed a VAT line")
        self._generate()
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows.category_id, self.cat_goods)
        self.assertAlmostEqual(rows.amount, 100.0, 2)
        self.assertAlmostEqual(rows.amount_tax, sum(tax_lines.mapped("debit")), 2)
        bank_out = -sum(move.line_ids.filtered(
            lambda l: l.account_id == self.bank_journal.default_account_id).mapped("balance"))
        self.assertAlmostEqual(rows.amount + rows.amount_tax, bank_out, 2,
                               msg="the book still adds up to the money")

    def test_vat_follows_each_base_line_of_a_split_entry(self):
        tax = self.tax_purchase_a
        move = self._taxed_entry([(self.expense_account, 100.0, tax),
                                  (self.services_account, 300.0, tax)])
        self._generate()
        rows = self._rows()
        self.assertEqual(len(rows), 2)
        by_cat = {r.category_id: r for r in rows}
        rate = tax.amount / 100.0
        self.assertAlmostEqual(by_cat[self.cat_goods].amount_tax, 100.0 * rate, 2)
        self.assertAlmostEqual(by_cat[self.cat_services].amount_tax, 300.0 * rate, 2)
        bank_out = -sum(move.line_ids.filtered(
            lambda l: l.account_id == self.bank_journal.default_account_id).mapped("balance"))
        self.assertAlmostEqual(
            sum(rows.mapped("amount")) + sum(rows.mapped("amount_tax")), bank_out, 2)

    def test_transfer_between_bank_and_cash_is_a_transit_row(self):
        """Money between one's own pockets is a priebežná položka, not income."""
        move = self.env["account.move"].create({
            "journal_id": self.bank_journal.id,
            "date": fields.Date.to_date("2026-05-02"),
            "line_ids": [
                (0, 0, {
                    "account_id": self.cash_journal.default_account_id.id,
                    "name": "To the till",
                    "debit": 200.0,
                    "credit": 0.0,
                }),
                (0, 0, {
                    "account_id": self.bank_journal.default_account_id.id,
                    "name": "To the till",
                    "debit": 0.0,
                    "credit": 200.0,
                }),
            ],
        })
        move.action_post()
        self._generate()
        rows = self._rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(set(rows.mapped("kind")), {"transit"})
        self.assertFalse(any(rows.mapped("taxable")))
        self.assertEqual(set(rows.mapped("amount")), {200.0})

    def test_unmapped_account_is_flagged_not_guessed(self):
        # ``copy()`` carries the mapping over, which is right for an account
        # that means the same thing — so an unmapped account has to be made
        # unmapped explicitly.
        unmapped = self.expense_account.copy({
            "code": "%s8" % self.expense_account.code,
            "cssk_cash_category_id": False,
        })
        bill = self._invoice(move_type="in_invoice", lines=[(70.0, unmapped)])
        self._pay(bill)
        self._generate()
        row = self._rows()
        self.assertTrue(row.needs_review)
        self.assertFalse(row.category_id)
        self.assertFalse(row.taxable)
        self.assertIn(unmapped.display_name, row.review_reason)

    def test_non_cash_rows_come_from_flagged_categories(self):
        """Depreciation is an expense that never touched the money."""
        depreciation_account = self.expense_account.copy({
            "code": "%s7" % self.expense_account.code,
        })
        depreciation_account.cssk_cash_category_id = self.cat_depreciation
        accumulated = self.expense_account.copy({
            "code": "%s6" % self.expense_account.code,
        })
        move = self.env["account.move"].create({
            "journal_id": self.company_data["default_journal_misc"].id,
            "date": fields.Date.to_date("2026-12-31"),
            "line_ids": [
                (0, 0, {
                    "account_id": depreciation_account.id,
                    "name": "Odpis 2026",
                    "debit": 900.0,
                    "credit": 0.0,
                }),
                (0, 0, {
                    "account_id": accumulated.id,
                    "name": "Odpis 2026",
                    "debit": 0.0,
                    "credit": 900.0,
                }),
            ],
        })
        move.action_post()
        self._generate()
        row = self._rows().filtered("non_cash")
        self.assertEqual(len(row), 1)
        self.assertEqual(row.category_id, self.cat_depreciation)
        self.assertEqual(row.kind, "expense")
        self.assertEqual(row.amount, 900.0)
        self.assertEqual(row.payment_kind, "none")

    def test_a_reversed_odpis_reduces_the_odpisy(self):
        """A reversal credits the depreciation account: a storno, not more
        expense. Úč FO r. 10 must net to 900 - 300, not 900 + 300."""
        depreciation_account = self.expense_account.copy({
            "code": "%s7" % self.expense_account.code,
        })
        depreciation_account.cssk_cash_category_id = self.cat_depreciation
        accumulated = self.expense_account.copy({
            "code": "%s6" % self.expense_account.code,
        })

        def entry(amount, date):
            sign = 1 if amount > 0 else -1
            move = self.env["account.move"].create({
                "journal_id": self.company_data["default_journal_misc"].id,
                "date": fields.Date.to_date(date),
                "line_ids": [
                    (0, 0, {
                        "account_id": depreciation_account.id,
                        "name": "Odpis",
                        "debit": amount if sign > 0 else 0.0,
                        "credit": -amount if sign < 0 else 0.0,
                    }),
                    (0, 0, {
                        "account_id": accumulated.id,
                        "name": "Odpis",
                        "debit": -amount if sign < 0 else 0.0,
                        "credit": amount if sign > 0 else 0.0,
                    }),
                ],
            })
            move.action_post()
            return move

        entry(900.0, "2026-06-30")
        entry(-300.0, "2026-12-31")
        self._generate()
        rows = self._rows().filtered("non_cash").sorted("date")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows.mapped("kind"), ["expense", "expense"])
        self.assertEqual(rows.mapped("counter_entry"), [False, True])
        self.assertEqual(rows.mapped("amount_classified"), [900.0, -300.0])
        figures = self.env["cssk.cash.figures"]._cssk_flows(
            self.company, fields.Date.to_date("2026-01-01"),
            fields.Date.to_date("2026-12-31"))
        self.assertEqual(figures["expense"], 600.0)
        self.assertEqual(figures["by_category"][self.cat_depreciation.id], 600.0)

    def test_regeneration_is_idempotent_and_keeps_manual_rows(self):
        invoice = self._invoice(lines=[(1000.0, self.income_account)])
        self._pay(invoice)
        self._generate()
        first = self._rows()
        self.assertEqual(len(first), 1)

        manual = self.env["cssk.cash.journal.line"].create({
            "company_id": self.company.id,
            "date": fields.Date.to_date("2026-06-01"),
            "kind": "income",
            "category_id": self.cat_other_income.id,
            "amount": 42.0,
            "manual": True,
            "label": "Typed by the accountant",
        })
        self._generate()
        rows = self._rows()
        self.assertEqual(len(rows), 2)
        self.assertIn(manual, rows)
        self.assertEqual(
            len(rows.filtered(lambda row: not row.manual)), 1,
            "regeneration must replace its own rows, not add to them")

    def test_numbering_follows_the_date_order(self):
        """'V časovom slede' (§ 6 ods. 11 ZDP) — the book is read in order."""
        first = self._invoice(lines=[(100.0, self.income_account)])
        second = self._invoice(lines=[(200.0, self.income_account)])
        self._pay(first, payment_date="2026-03-20")
        self._pay(second, payment_date="2026-03-05")
        self._generate()
        rows = self._rows().sorted("date")
        self.assertEqual(rows.mapped("number"), ["2026/00001", "2026/00002"])
        self.assertEqual(rows[0].amount, 200.0)

    def test_the_lock_date_protects_a_filed_period(self):
        invoice = self._invoice(lines=[(1000.0, self.income_account)])
        self._pay(invoice, payment_date="2026-03-15")
        self._generate()
        row = self._rows()
        self.assertEqual(len(row), 1)

        self.company.fiscalyear_lock_date = fields.Date.to_date("2026-06-30")
        with self.assertRaises(UserError):
            self._generate("2026-01-01", "2026-06-30")
        self.assertEqual(self._rows(), row, "a locked row must survive")

        # A window that reaches past the lock date regenerates only the open part.
        self._generate("2026-01-01", "2026-12-31")
        self.assertEqual(self._rows(), row)

    def test_the_start_date_leaves_earlier_payments_alone(self):
        """A mid-year migration: the denník starts when the customer did."""
        invoice = self._invoice(lines=[(100.0, self.income_account)])
        self._pay(invoice, payment_date="2026-02-10")
        later = self._invoice(lines=[(300.0, self.income_account)])
        self._pay(later, payment_date="2026-08-10")
        self.company.cssk_cash_journal_start = fields.Date.to_date("2026-07-01")
        self._generate()
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows.amount, 300.0)


class TestCashJournalAllocation(TestCashJournalCommon):
    """The cases a second-opinion review raised on the draft."""

    def test_a_receipt_net_of_a_charge_keeps_both_full_amounts(self):
        """120 in, 20 deducted: the book says 120 income and 20 expense.

        The draft prorated ``abs(balance)`` over the money and produced
        85.71 / 14.29 — two wrong categories whose net happened to be right.
        A line's own sign and balance decide, so each side is whole.
        """
        move = self.env["account.move"].create({
            "journal_id": self.bank_journal.id,
            "date": fields.Date.to_date("2026-04-02"),
            "line_ids": [
                (0, 0, {
                    "account_id": self.bank_journal.default_account_id.id,
                    "name": "Net receipt", "debit": 100.0, "credit": 0.0,
                }),
                (0, 0, {
                    "account_id": self.income_account.id,
                    "name": "Sale", "debit": 0.0, "credit": 120.0,
                }),
                (0, 0, {
                    "account_id": self.services_account.id,
                    "name": "Charge deducted", "debit": 20.0, "credit": 0.0,
                }),
            ],
        })
        move.action_post()
        self._generate()
        rows = self._rows()
        income = rows.filtered(lambda row: row.kind == "income")
        expense = rows.filtered(lambda row: row.kind == "expense")
        self.assertAlmostEqual(income.amount, 120.0, places=2)
        self.assertAlmostEqual(expense.amount, 20.0, places=2)
        self.assertAlmostEqual(sum(rows.mapped("amount_signed")), 100.0,
                               places=2)

    def test_a_negative_document_line_lands_in_the_other_column(self):
        """A deduction on an invoice must not inflate both categories."""
        invoice = self._invoice(lines=[
            (1000.0, self.income_account),
            (-100.0, self.services_account),
        ])
        self._pay(invoice)
        self._generate()
        rows = self._rows()
        self.assertEqual(len(rows), 2)
        income = rows.filtered(lambda row: row.kind == "income")
        expense = rows.filtered(lambda row: row.kind == "expense")
        self.assertAlmostEqual(income.amount, 1000.0, places=2)
        self.assertAlmostEqual(expense.amount, 100.0, places=2)
        self.assertAlmostEqual(sum(rows.mapped("amount_signed")), 900.0,
                               places=2)

    def test_a_zero_balance_counterpart_absorbs_nothing(self):
        """The remainder must never be filed under a line worth nothing."""
        move = self.env["account.move"].create({
            "journal_id": self.bank_journal.id,
            "date": fields.Date.to_date("2026-04-03"),
            "line_ids": [
                (0, 0, {
                    "account_id": self.bank_journal.default_account_id.id,
                    "name": "Receipt", "debit": 50.0, "credit": 0.0,
                }),
                (0, 0, {
                    "account_id": self.income_account.id,
                    "name": "Sale", "debit": 0.0, "credit": 50.0,
                }),
                (0, 0, {
                    "account_id": self.services_account.id,
                    "name": "Nothing", "debit": 0.0, "credit": 0.0,
                }),
            ],
        })
        move.action_post()
        self._generate()
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows.category_id, self.cat_sales)
        self.assertAlmostEqual(rows.amount, 50.0, places=2)

    def test_money_moved_in_a_misc_journal_is_still_money(self):
        """An accountant's correction touching the bank belongs in the book."""
        move = self.env["account.move"].create({
            "journal_id": self.company_data["default_journal_misc"].id,
            "date": fields.Date.to_date("2026-04-04"),
            "line_ids": [
                (0, 0, {
                    "account_id": self.bank_journal.default_account_id.id,
                    "name": "Correction", "debit": 0.0, "credit": 30.0,
                }),
                (0, 0, {
                    "account_id": self.services_account.id,
                    "name": "Correction", "debit": 30.0, "credit": 0.0,
                }),
            ],
        })
        move.action_post()
        self._generate()
        row = self._rows()
        self.assertEqual(len(row), 1)
        self.assertEqual(row.kind, "expense")
        self.assertEqual(row.category_id, self.cat_services)
        self.assertEqual(row.payment_kind, "bank",
                         "the account decides the money column, not the journal")

    def test_an_unmatched_receipt_is_flagged_as_a_possible_advance(self):
        """Money on a receivable with no document is not a transit row."""
        payment = self.env["account.payment"].create({
            "payment_type": "inbound",
            "partner_type": "customer",
            "partner_id": self.partner_a.id,
            "amount": 500.0,
            "date": fields.Date.to_date("2026-04-05"),
            "journal_id": self.bank_journal.id,
        })
        payment.action_post()
        self._generate()
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows.kind, "income")
        self.assertTrue(rows.needs_review)
        self.assertIn("advance", rows.review_reason)
        self.assertAlmostEqual(rows.amount, 500.0, places=2)

    def test_numbering_is_stable_across_regeneration(self):
        """Two runs of the same book must number the same rows the same way."""
        for day, amount in (("2026-03-04", 100.0), ("2026-03-04", 200.0),
                            ("2026-03-05", 300.0)):
            invoice = self._invoice(lines=[(amount, self.income_account)])
            self._pay(invoice, payment_date=day)
        self._generate()
        first = {row.move_line_id.id: row.number for row in self._rows()}
        self._generate()
        second = {row.move_line_id.id: row.number for row in self._rows()}
        self.assertEqual(first, second)


class TestCashJournalDirectionVersusCategory(TestCashJournalCommon):
    """Where the money went is not where the amount belongs.

    Both cases below were live defects, found when a cooperating accountant
    asked which side of a document (MD/D) the denník should read. The answer is
    neither: the line's sign gives the direction, the category gives the column.
    """

    def test_a_refunded_sale_reduces_income_instead_of_adding_an_expense(self):
        """1000 sold and 200 refunded is príjmy 800, not 1000 against 200.

        The tax base was right either way; the gross columns of DPFO tabuľka 1
        were not, and the sales column of the book read 1200.
        """
        sale = self._invoice(lines=[(1000.0, self.income_account)])
        self._pay(sale, payment_date="2026-03-01")
        refund = self._invoice(
            move_type="out_refund", lines=[(200.0, self.income_account)])
        self._pay(refund, payment_date="2026-03-05")
        self._generate()

        rows = self._rows()
        self.assertEqual(len(rows), 2)
        storno = rows.filtered("counter_entry")
        self.assertEqual(len(storno), 1)
        self.assertEqual(storno.kind, "income",
                         "a refunded sale stays in its sales category")
        self.assertEqual(storno.money_direction, "out",
                         "and the money really did leave the bank")
        self.assertAlmostEqual(storno.amount, 200.0, places=2)
        self.assertAlmostEqual(storno.amount_classified, -200.0, places=2)
        self.assertAlmostEqual(storno.amount_signed, -200.0, places=2)

        figures = self.env["cssk.cash.figures"]._cssk_flows(
            self.company,
            fields.Date.to_date("2026-01-01"),
            fields.Date.to_date("2026-12-31"))
        self.assertAlmostEqual(figures["income"], 800.0, places=2)
        self.assertAlmostEqual(figures["expense"], 0.0, places=2)
        self.assertAlmostEqual(figures["money_income"], 1000.0, places=2)
        self.assertAlmostEqual(figures["money_expense"], 200.0, places=2,
                               msg="the money columns still follow the money")

    def test_a_refund_from_a_supplier_reduces_expenses(self):
        """The mirror case: money in, against an expense category."""
        bill = self._invoice(
            move_type="in_invoice", lines=[(500.0, self.expense_account)])
        self._pay(bill, payment_date="2026-04-01")
        credit = self._invoice(
            move_type="in_refund", lines=[(120.0, self.expense_account)])
        self._pay(credit, payment_date="2026-04-10")
        self._generate()

        storno = self._rows().filtered("counter_entry")
        self.assertEqual(storno.kind, "expense")
        self.assertEqual(storno.money_direction, "in")
        figures = self.env["cssk.cash.figures"]._cssk_flows(
            self.company,
            fields.Date.to_date("2026-01-01"),
            fields.Date.to_date("2026-12-31"))
        self.assertAlmostEqual(figures["expense"], 380.0, places=2)
        self.assertAlmostEqual(figures["income"], 0.0, places=2)

    def test_an_account_mapped_to_a_transit_category_is_a_transit_row(self):
        """'261 Peniaze na ceste' mapped by hand, not configured in Odoo.

        It used to come out as an expense and land in "výdavky neovplyvňujúce
        základ dane" — harmless for the tax base, wrong in the book.
        """
        on_the_way = self.expense_account.copy({
            "code": "%s5" % self.expense_account.code,
            "cssk_cash_category_id": self.cat_transit.id,
            "reconcile": True,
        })
        move = self.env["account.move"].create({
            "journal_id": self.bank_journal.id,
            "date": fields.Date.to_date("2026-05-20"),
            "line_ids": [
                (0, 0, {
                    "account_id": on_the_way.id,
                    "name": "na ceste", "debit": 300.0, "credit": 0.0,
                }),
                (0, 0, {
                    "account_id": self.bank_journal.default_account_id.id,
                    "name": "na ceste", "debit": 0.0, "credit": 300.0,
                }),
            ],
        })
        move.action_post()
        self._generate()
        row = self._rows()
        self.assertEqual(len(row), 1)
        self.assertEqual(row.kind, "transit")
        self.assertEqual(row.money_direction, "out")
        self.assertFalse(row.taxable)

        figures = self.env["cssk.cash.figures"]._cssk_flows(
            self.company,
            fields.Date.to_date("2026-01-01"),
            fields.Date.to_date("2026-12-31"))
        self.assertAlmostEqual(figures["transit_out"], 300.0, places=2)
        self.assertAlmostEqual(figures["expense"], 0.0, places=2)


class TestCashJournalTwoWayAccounts(TestCashJournalCommon):
    """An account that moves both ways needs a category for each direction.

    Raised by a cooperating accountant asking whether a pôžička — neither income
    nor expense, but a receivable or a liability — shows up in the book at all.
    It did, in one column: a loan of 10 000 received and 2 500 repaid netted to
    7 500 of "príjmy neovplyvňujúce ZD" and left "výdavky neovplyvňujúce ZD"
    empty. Her own chart has a worse case in ``343``, where an odvod DPH and a
    nadmerný odpočet share one account.
    """

    def _loan_account(self, both_ways=True):
        account = self.env["account.account"].create({
            "name": "Bankový úver",
            "code": "461100",
            "account_type": "liability_non_current",
            "reconcile": True,
            "cssk_cash_category_id": self.cat_loan_out.id if both_ways
            else self.cat_loan_in.id,
        })
        if both_ways:
            account.cssk_cash_category_in_id = self.cat_loan_in
        return account

    def _bank_move(self, account, amount, incoming, date):
        bank = self.bank_journal.default_account_id
        move = self.env["account.move"].create({
            "journal_id": self.bank_journal.id,
            "date": fields.Date.to_date(date),
            "line_ids": [
                (0, 0, {
                    "account_id": bank.id, "name": "úver",
                    "debit": amount if incoming else 0.0,
                    "credit": 0.0 if incoming else amount,
                }),
                (0, 0, {
                    "account_id": account.id, "name": "úver",
                    "debit": 0.0 if incoming else amount,
                    "credit": amount if incoming else 0.0,
                }),
            ],
        })
        move.action_post()
        return move

    def test_a_loan_and_its_instalment_land_in_opposite_columns(self):
        account = self._loan_account()
        self._bank_move(account, 10000.0, True, "2026-05-02")
        self._bank_move(account, 500.0, False, "2026-06-02")
        self._generate()

        rows = self._rows().sorted("date")
        self.assertEqual(rows.mapped("kind"), ["income", "expense"])
        self.assertEqual(rows.mapped("money_direction"), ["in", "out"])
        self.assertEqual(rows.mapped("category_id"),
                         self.cat_loan_in | self.cat_loan_out)
        self.assertFalse(any(rows.mapped("counter_entry")),
                         "neither is a storno — the account simply moves both ways")
        self.assertFalse(any(rows.mapped("taxable")))
        self.assertFalse(any(rows.mapped("needs_review")))

        figures = self.env["cssk.cash.figures"]._cssk_flows(
            self.company,
            fields.Date.to_date("2026-01-01"),
            fields.Date.to_date("2026-12-31"))
        self.assertAlmostEqual(figures["income_all"], 10000.0, places=2)
        self.assertAlmostEqual(figures["expense_all"], 500.0, places=2)
        self.assertAlmostEqual(figures["income"], 0.0, places=2)
        self.assertAlmostEqual(figures["expense"], 0.0, places=2)

    def test_a_one_way_mapping_on_a_two_way_account_is_flagged(self):
        """Better to ask than to net two columns into one silently."""
        account = self._loan_account(both_ways=False)
        self._bank_move(account, 10000.0, True, "2026-05-02")
        self._bank_move(account, 500.0, False, "2026-06-02")
        self._generate()

        rows = self._rows().sorted("date")
        flagged = rows.filtered("needs_review")
        self.assertEqual(len(flagged), 1)
        self.assertEqual(flagged.money_direction, "out")
        self.assertIn("direction", flagged.review_reason)

    def test_a_dobropis_is_still_a_storno(self):
        """The reversal case must keep netting its own column.

        This is what separates the two: a payment matched to a credit note
        reverses an earlier entry, an instalment on a loan does not.
        """
        sale = self._invoice(lines=[(1000.0, self.income_account)])
        self._pay(sale, payment_date="2026-03-01")
        refund = self._invoice(
            move_type="out_refund", lines=[(200.0, self.income_account)])
        self._pay(refund, payment_date="2026-03-05")
        self._generate()
        storno = self._rows().filtered("counter_entry")
        self.assertEqual(storno.kind, "income")
        self.assertFalse(storno.needs_review,
                         "a dobropis is a storno, not a configuration problem")


class TestCashJournalPartialAllocation(TestCashJournalCommon):
    """The three models the internal directive may choose between."""

    def _paid_in_part(self, model, payment=500.0):
        """Rows of ONE invoice under ``model``, as (base, VAT).

        Filtered to the invoice, because regeneration rebuilds the whole period
        and a test that measures every row would also count the invoices its
        earlier assertions created.
        """
        self.company.cssk_cash_partial_allocation = model
        invoice = self._invoice(
            lines=[(1000.0, self.income_account)], taxes=self.tax_sale_a)
        self._pay(invoice, amount=payment)
        self._generate()
        rows = self._rows().filtered(lambda row: row.source_move_id == invoice)
        return sum(rows.mapped("amount")), sum(rows.mapped("amount_tax"))

    def test_pro_rata_is_the_default(self):
        self.assertEqual(self.company.cssk_cash_partial_allocation, "prorata")
        rate = self.tax_sale_a.amount / 100.0
        base, tax = self._paid_in_part("prorata")
        self.assertAlmostEqual(base + tax, 500.0, places=2)
        self.assertAlmostEqual(base, 500.0 / (1 + rate), places=2)

    def test_vat_first_settles_the_whole_vat(self):
        """POHODA's model: the first payment pays the VAT off."""
        rate = self.tax_sale_a.amount / 100.0
        base, tax = self._paid_in_part("vat_first")
        self.assertAlmostEqual(tax, 1000.0 * rate, places=2)
        self.assertAlmostEqual(base, 500.0 - 1000.0 * rate, places=2)
        self.assertAlmostEqual(base + tax, 500.0, places=2)

    def test_base_first_settles_the_base(self):
        base, tax = self._paid_in_part("base_first")
        self.assertAlmostEqual(base, 500.0, places=2)
        self.assertAlmostEqual(tax, 0.0, places=2)

    def test_a_full_payment_is_the_same_under_every_model(self):
        rate = self.tax_sale_a.amount / 100.0
        gross = 1000.0 * (1 + rate)
        results = [self._paid_in_part(model, payment=gross)
                   for model in ("prorata", "vat_first", "base_first")]
        for base, tax in results:
            self.assertAlmostEqual(base, 1000.0, places=2)
            self.assertAlmostEqual(tax, 1000.0 * rate, places=2)


class TestCashJournalSeveralPartPayments(TestCashJournalCommon):
    """A later part payment is split by what the earlier ones settled.

    Reported by a customer's accountant: under "VAT first" an invoice of
    1 000 + 230 paid as 600 and 630 booked the VAT twice. Each payment was
    split against the whole document, so only the first one came out right —
    and the tests above pay once.

    The figures here are written for the fixture's 15 % tax: an invoice of
    1 000 is 150 of VAT and 1 150 gross.
    """

    def _taxed_invoice(self, model, **kwargs):
        self.assertEqual(self.tax_sale_a.amount, 15.0)
        self.company.cssk_cash_partial_allocation = model
        return self._invoice(
            lines=[(1000.0, self.income_account)], taxes=self.tax_sale_a,
            **kwargs)

    def _split_of(self, payment):
        """(base, VAT) of the rows one payment made."""
        rows = self._rows().filtered(
            lambda row: row.move_id == payment.move_id)
        return (round(sum(rows.mapped("amount")), 2),
                round(sum(rows.mapped("amount_tax")), 2))

    def test_vat_first_the_second_payment_goes_to_the_base(self):
        invoice = self._taxed_invoice("vat_first")
        first = self._pay(invoice, amount=500.0, payment_date="2026-03-01")
        second = self._pay(invoice, amount=650.0, payment_date="2026-04-01")
        self._generate()
        self.assertEqual(self._split_of(first), (350.0, 150.0))
        self.assertEqual(self._split_of(second), (650.0, 0.0))

    def test_base_first_the_second_payment_finishes_the_base_then_the_vat(self):
        invoice = self._taxed_invoice("base_first")
        first = self._pay(invoice, amount=500.0, payment_date="2026-03-01")
        second = self._pay(invoice, amount=650.0, payment_date="2026-04-01")
        self._generate()
        self.assertEqual(self._split_of(first), (500.0, 0.0))
        self.assertEqual(self._split_of(second), (500.0, 150.0))

    def test_vat_first_a_small_first_payment_leaves_vat_for_the_second(self):
        invoice = self._taxed_invoice("vat_first")
        first = self._pay(invoice, amount=100.0, payment_date="2026-03-01")
        second = self._pay(invoice, amount=200.0, payment_date="2026-04-01")
        third = self._pay(invoice, amount=850.0, payment_date="2026-05-01")
        self._generate()
        self.assertEqual(self._split_of(first), (0.0, 100.0))
        self.assertEqual(self._split_of(second), (150.0, 50.0))
        self.assertEqual(self._split_of(third), (850.0, 0.0))

    def test_every_model_adds_up_to_the_document(self):
        """Three payments with awkward amounts: no cent lost or invented."""
        for model in ("prorata", "vat_first", "base_first"):
            invoice = self._taxed_invoice(model)
            payments = [
                self._pay(invoice, amount=amount, payment_date=date)
                for amount, date in ((333.33, "2026-03-01"),
                                     (333.33, "2026-04-01"),
                                     (483.34, "2026-05-01"))]
            self._generate()
            splits = [self._split_of(payment) for payment in payments]
            self.assertAlmostEqual(
                sum(base for base, _tax in splits), 1000.0, 2, model)
            self.assertAlmostEqual(
                sum(tax for _base, tax in splits), 150.0, 2, model)
            for payment, (base, tax) in zip(payments, splits):
                self.assertAlmostEqual(base + tax, payment.amount, 2, model)

    def test_pro_rata_is_unchanged(self):
        invoice = self._taxed_invoice("prorata")
        first = self._pay(invoice, amount=575.0, payment_date="2026-03-01")
        second = self._pay(invoice, amount=575.0, payment_date="2026-04-01")
        self._generate()
        self.assertEqual(self._split_of(first), (500.0, 75.0))
        self.assertEqual(self._split_of(second), (500.0, 75.0))

    def test_an_earlier_period_counts_though_it_is_not_regenerated(self):
        """Last year's payment settled the VAT; this year's finds it paid."""
        invoice = self._taxed_invoice("vat_first", invoice_date="2025-11-01")
        self._pay(invoice, amount=500.0, payment_date="2025-12-10")
        second = self._pay(invoice, amount=650.0, payment_date="2026-01-20")
        self._generate("2026-01-01", "2026-12-31")
        self.assertEqual(self._split_of(second), (650.0, 0.0))

    def test_the_start_of_the_book_does_not_hide_an_earlier_payment(self):
        invoice = self._taxed_invoice("vat_first", invoice_date="2025-11-01")
        self._pay(invoice, amount=500.0, payment_date="2025-12-10")
        second = self._pay(invoice, amount=650.0, payment_date="2026-01-20")
        self.company.cssk_cash_journal_start = fields.Date.to_date("2026-01-01")
        self._generate("2025-01-01", "2026-12-31")
        self.assertEqual(len(self._rows().mapped("move_id")), 1)
        self.assertEqual(self._split_of(second), (650.0, 0.0))

    def test_the_date_decides_not_the_order_of_entry(self):
        """A payment typed in later with an earlier date is the earlier one."""
        invoice = self._taxed_invoice("vat_first")
        typed_first = self._pay(
            invoice, amount=650.0, payment_date="2026-04-01")
        typed_second = self._pay(
            invoice, amount=500.0, payment_date="2026-03-01")
        self._generate()
        self.assertEqual(self._split_of(typed_second), (350.0, 150.0))
        self.assertEqual(self._split_of(typed_first), (650.0, 0.0))

    def test_two_payments_on_one_day_go_in_the_order_they_were_entered(self):
        invoice = self._taxed_invoice("vat_first")
        first = self._pay(invoice, amount=500.0, payment_date="2026-03-01")
        second = self._pay(invoice, amount=650.0, payment_date="2026-03-01")
        self._generate()
        self.assertEqual(self._split_of(first), (350.0, 150.0))
        self.assertEqual(self._split_of(second), (650.0, 0.0))

    def test_regenerating_gives_the_same_book(self):
        invoice = self._taxed_invoice("vat_first")
        first = self._pay(invoice, amount=500.0, payment_date="2026-03-01")
        second = self._pay(invoice, amount=650.0, payment_date="2026-04-01")
        self._generate()
        before = (self._split_of(first), self._split_of(second))
        self._generate()
        self.assertEqual(
            (self._split_of(first), self._split_of(second)), before)

    def test_a_supplier_bill_is_split_the_same_way(self):
        """The directive binds income and expenses alike."""
        self.company.cssk_cash_partial_allocation = "vat_first"
        bill = self._invoice(
            move_type="in_invoice", lines=[(1000.0, self.expense_account)],
            taxes=self.tax_purchase_a)
        first = self._pay(bill, amount=500.0, payment_date="2026-03-01")
        second = self._pay(bill, amount=650.0, payment_date="2026-04-01")
        self._generate()
        self.assertEqual(self._split_of(first), (350.0, 150.0))
        self.assertEqual(self._split_of(second), (650.0, 0.0))
        self.assertEqual(set(self._rows().mapped("kind")), {"expense"})

    def test_a_credit_note_makes_the_document_smaller(self):
        """Invoice 1 000 + 150, credit note 200 + 30, the rest paid.

        The credit note moves no money and makes no row. What is paid is an
        invoice of 800 + 120, whichever model is chosen.
        """
        for model in ("prorata", "vat_first", "base_first"):
            invoice = self._taxed_invoice(model)
            credit_note = self._invoice(
                move_type="out_refund", lines=[(200.0, self.income_account)],
                taxes=self.tax_sale_a, invoice_date="2026-02-10")
            (invoice | credit_note).line_ids.filtered(
                lambda line: line.account_id.account_type == "asset_receivable"
            ).reconcile()
            self.assertAlmostEqual(invoice.amount_residual, 920.0, 2)
            payment = self._pay(invoice, payment_date="2026-03-01")
            self._generate()
            self.assertEqual(self._split_of(payment), (800.0, 120.0), model)

    def test_a_credit_note_between_two_payments(self):
        invoice = self._taxed_invoice("vat_first")
        first = self._pay(invoice, amount=100.0, payment_date="2026-03-01")
        credit_note = self._invoice(
            move_type="out_refund", lines=[(200.0, self.income_account)],
            taxes=self.tax_sale_a, invoice_date="2026-03-10")
        (invoice | credit_note).line_ids.filtered(
            lambda line: line.account_id.account_type == "asset_receivable"
            and not line.reconciled
        ).reconcile()
        second = self._pay(invoice, payment_date="2026-04-01")
        self._generate()
        # The document is 800 + 120: the first 100 is VAT, the remaining 820
        # pays the last 20 of VAT and the whole base.
        self.assertEqual(self._split_of(first), (0.0, 100.0))
        self.assertEqual(self._split_of(second), (800.0, 20.0))

    def test_instalments_pay_the_vat_of_the_document_once(self):
        """Two instalments, each paid on its own: the VAT is not paid twice."""
        self.company.cssk_cash_partial_allocation = "vat_first"
        term = self.env["account.payment.term"].create({
            "name": "Two halves",
            "line_ids": [
                (0, 0, {"value": "percent", "value_amount": 50.0,
                        "nb_days": 0}),
                (0, 0, {"value": "percent", "value_amount": 50.0,
                        "nb_days": 30}),
            ],
        })
        invoice = self.env["account.move"].create({
            "move_type": "out_invoice",
            "partner_id": self.partner_a.id,
            "invoice_date": fields.Date.to_date("2026-02-01"),
            "invoice_payment_term_id": term.id,
            "invoice_line_ids": [(0, 0, {
                "name": "line", "quantity": 1.0, "price_unit": 1000.0,
                "account_id": self.income_account.id,
                "tax_ids": [(6, 0, self.tax_sale_a.ids)],
            })],
        })
        invoice.action_post()
        self.assertEqual(len(invoice.line_ids.filtered(
            lambda line: line.display_type == "payment_term")), 2)
        first = self._pay(invoice, amount=575.0, payment_date="2026-02-01")
        second = self._pay(invoice, amount=575.0, payment_date="2026-03-03")
        self._generate()
        self.assertEqual(self._split_of(first), (425.0, 150.0))
        self.assertEqual(self._split_of(second), (575.0, 0.0))

    def test_one_payment_over_both_instalments(self):
        self.company.cssk_cash_partial_allocation = "base_first"
        term = self.env["account.payment.term"].create({
            "name": "Two halves",
            "line_ids": [
                (0, 0, {"value": "percent", "value_amount": 50.0,
                        "nb_days": 0}),
                (0, 0, {"value": "percent", "value_amount": 50.0,
                        "nb_days": 30}),
            ],
        })
        invoice = self.env["account.move"].create({
            "move_type": "out_invoice",
            "partner_id": self.partner_a.id,
            "invoice_date": fields.Date.to_date("2026-02-01"),
            "invoice_payment_term_id": term.id,
            "invoice_line_ids": [(0, 0, {
                "name": "line", "quantity": 1.0, "price_unit": 1000.0,
                "account_id": self.income_account.id,
                "tax_ids": [(6, 0, self.tax_sale_a.ids)],
            })],
        })
        invoice.action_post()
        payment = self._pay(invoice, amount=1150.0, payment_date="2026-02-01")
        self._generate()
        self.assertEqual(self._split_of(payment), (1000.0, 150.0))

    def test_one_payment_for_two_invoices(self):
        """Each document is split on its own account of what was paid."""
        first_invoice = self._taxed_invoice("vat_first")
        second_invoice = self._taxed_invoice("vat_first")
        earlier = self._pay(
            first_invoice, amount=500.0, payment_date="2026-03-01")
        wizard = self.env["account.payment.register"].with_context(
            active_model="account.move",
            active_ids=(first_invoice | second_invoice).ids,
        ).create({
            "payment_date": "2026-04-01",
            "journal_id": self.bank_journal.id,
            "group_payment": True,
        })
        together = wizard._create_payments()
        self.assertEqual(len(together), 1)
        self._generate()
        self.assertEqual(self._split_of(earlier), (350.0, 150.0))
        rows = self._rows().filtered(
            lambda row: row.move_id == together.move_id)
        on_first = rows.filtered(
            lambda row: row.source_move_id == first_invoice)
        on_second = rows.filtered(
            lambda row: row.source_move_id == second_invoice)
        self.assertAlmostEqual(sum(on_first.mapped("amount")), 650.0, 2)
        self.assertAlmostEqual(sum(on_first.mapped("amount_tax")), 0.0, 2)
        self.assertAlmostEqual(sum(on_second.mapped("amount")), 1000.0, 2)
        self.assertAlmostEqual(sum(on_second.mapped("amount_tax")), 150.0, 2)


class TestCashJournalNonDeductibleVat(TestCashJournalCommon):
    """VAT that is not deducted is an expense, not VAT.

    Asked by a customer's accountant: with a 50 % deduction the whole VAT went
    to the VAT column, the half posted to an expense account included. SK
    opatrenie MF/27076/2007-74, § 19 ods. 2 and 4. Only what is posted to the
    VAT account is VAT in the book; the rest takes the category of the account
    it was posted to.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.private_account = cls.expense_account.copy({
            "code": "%s8" % cls.expense_account.code,
        })
        cls.private_account.cssk_cash_category_id = cls.cat_private

    def _half_deducted_tax(self, cost_account):
        """20 %, half to the VAT account and half to ``cost_account`` (or, with
        none, to the account of the purchase)."""
        vat_account = self.company_data["default_account_tax_purchase"]

        def distribution():
            return [
                (0, 0, {"repartition_type": "base"}),
                (0, 0, {"repartition_type": "tax", "factor_percent": 50.0,
                        "account_id": vat_account.id}),
                (0, 0, {"repartition_type": "tax", "factor_percent": 50.0,
                        "account_id": cost_account.id if cost_account
                        else False}),
            ]

        return self.env["account.tax"].create({
            "name": "20 %% half deducted %s" % (cost_account.code or "-"
                                               if cost_account else "-"),
            "amount": 20.0,
            "type_tax_use": "purchase",
            "invoice_repartition_line_ids": distribution(),
            "refund_repartition_line_ids": distribution(),
        })

    def _bill(self, tax):
        return self._invoice(
            move_type="in_invoice", lines=[(100.0, self.expense_account)],
            taxes=tax)

    def test_the_part_on_its_own_account_takes_that_accounts_category(self):
        """100 + 20, half deducted: 100 purchase, 10 VAT, 10 outside the base."""
        bill = self._bill(self._half_deducted_tax(self.private_account))
        self.assertAlmostEqual(bill.amount_total, 120.0, 2)
        self._pay(bill)
        self._generate()
        rows = self._rows()
        self.assertEqual(len(rows), 2)
        purchase = rows.filtered(lambda r: r.category_id == self.cat_goods)
        private = rows.filtered(lambda r: r.category_id == self.cat_private)
        self.assertAlmostEqual(purchase.amount, 100.0, 2)
        self.assertAlmostEqual(purchase.amount_tax, 10.0, 2)
        self.assertAlmostEqual(private.amount, 10.0, 2)
        self.assertAlmostEqual(private.amount_tax, 0.0, 2)
        self.assertFalse(private.taxable)
        self.assertEqual(private.kind, "expense")

    def test_with_no_account_it_joins_the_purchase(self):
        """§ 19 ods. 2: no right to deduct, the VAT is part of the price."""
        bill = self._bill(self._half_deducted_tax(False))
        self._pay(bill)
        self._generate()
        rows = self._rows()
        self.assertEqual(rows.mapped("category_id"), self.cat_goods)
        self.assertAlmostEqual(sum(rows.mapped("amount")), 110.0, 2)
        self.assertAlmostEqual(sum(rows.mapped("amount_tax")), 10.0, 2)

    def test_a_part_payment_splits_it_with_the_base(self):
        """Not with the VAT: under "VAT first" only the 10 on the VAT account
        is settled first, and under "base first" the 110 is."""
        tax = self._half_deducted_tax(self.private_account)
        for model, expected in (
                ("vat_first", [(50.0, 10.0), (60.0, 0.0)]),
                ("base_first", [(60.0, 0.0), (50.0, 10.0)]),
                ("prorata", [(55.0, 5.0), (55.0, 5.0)])):
            self.company.cssk_cash_partial_allocation = model
            bill = self._bill(tax)
            payments = [
                self._pay(bill, amount=60.0, payment_date="2026-03-01"),
                self._pay(bill, amount=60.0, payment_date="2026-04-01")]
            self._generate()
            splits = []
            for payment in payments:
                rows = self._rows().filtered(
                    lambda row: row.move_id == payment.move_id)
                splits.append((round(sum(rows.mapped("amount")), 2),
                               round(sum(rows.mapped("amount_tax")), 2)))
            self.assertEqual(splits, expected, model)
            private = self._rows().filtered(
                lambda row: row.source_move_id == bill
                and row.category_id == self.cat_private)
            self.assertAlmostEqual(sum(private.mapped("amount")), 10.0, 2,
                                   msg=model)
            self.assertAlmostEqual(sum(private.mapped("amount_tax")), 0.0, 2,
                                   msg=model)

    def test_an_expense_entry_outside_a_bill(self):
        """The same for an entry with a tax — the Expenses app, a hand-made
        entry: the deducted half rides on the purchase, the other is a row."""
        tax = self._half_deducted_tax(self.private_account)
        bank = self.bank_journal.default_account_id
        move = self.env["account.move"].create({
            "journal_id": self.bank_journal.id,
            "date": fields.Date.to_date("2026-05-10"),
            "line_ids": [(0, 0, {
                "account_id": self.expense_account.id, "name": "Výdavok",
                "debit": 100.0, "credit": 0.0, "tax_ids": [(6, 0, tax.ids)]})],
        })
        move.write({"line_ids": [(0, 0, {
            "account_id": bank.id, "name": "Výdavok", "debit": 0.0,
            "credit": sum(move.line_ids.mapped("debit"))})]})
        move.action_post()
        self.assertEqual(len(move.line_ids.filtered(
            lambda l: l.display_type == "tax")), 2, "fixture")
        self._generate()
        rows = self._rows()
        purchase = rows.filtered(lambda r: r.category_id == self.cat_goods)
        private = rows.filtered(lambda r: r.category_id == self.cat_private)
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(purchase.amount, 100.0, 2)
        self.assertAlmostEqual(purchase.amount_tax, 10.0, 2)
        self.assertAlmostEqual(private.amount, 10.0, 2)
        self.assertAlmostEqual(private.amount_tax, 0.0, 2)

    def test_a_set_off_makes_no_row_unless_the_country_says_when(self):
        invoice = self._invoice(lines=[(1000.0, self.income_account)])
        bill = self._invoice(
            move_type="in_invoice", lines=[(600.0, self.expense_account)])
        receivable = invoice.line_ids.filtered(
            lambda l: l.account_id.account_type == "asset_receivable")
        payable = bill.line_ids.filtered(
            lambda l: l.account_id.account_type == "liability_payable")
        set_off = self.env["account.move"].create({
            "date": fields.Date.to_date("2026-06-10"),
            "journal_id": self.company_data["default_journal_misc"].id,
            "line_ids": [
                (0, 0, {"account_id": payable.account_id.id,
                        "partner_id": self.partner_a.id,
                        "debit": 600.0, "credit": 0.0}),
                (0, 0, {"account_id": receivable.account_id.id,
                        "partner_id": self.partner_a.id,
                        "debit": 0.0, "credit": 600.0}),
            ],
        })
        set_off.action_post()
        (receivable | set_off.line_ids.filtered("credit")).reconcile()
        (payable | set_off.line_ids.filtered("debit")).reconcile()
        Line = self.env["cssk.cash.journal.line"]
        self.assertEqual(
            Line._cssk_setoff_moves(
                self.company, fields.Date.to_date("2026-01-01"),
                fields.Date.to_date("2026-12-31")), set_off)
        if Line._cssk_setoff_row_date(self.company, set_off) is None:
            self._generate()
            self.assertFalse(self._rows())


class TestCashJournalAdvances(TestCashJournalCommon):
    """A received advance is taxable income when the money arrives.

    Confirmed by the cooperating accountant: "prijatá záloha sa považuje za
    zdaniteľný príjem", classified by what the advance is for — which is why a
    zálohová faktúra should be posted to the account the final supply will land
    on. That is the opposite of the VAT treatment, where an advance invoice is
    not a taxable event of its own.
    """

    def test_an_advance_invoice_carries_the_final_category(self):
        advance = self._invoice(lines=[(300.0, self.income_account)])
        self._pay(advance, payment_date="2026-02-20")
        self._generate()
        row = self._rows()
        self.assertEqual(row.category_id, self.cat_sales)
        self.assertTrue(row.taxable, "taxable income at receipt")
        self.assertFalse(row.needs_review)

    def test_a_payment_with_no_document_still_asks_which_category(self):
        """Nothing says what the advance is for, so it cannot be guessed."""
        payment = self.env["account.payment"].create({
            "payment_type": "inbound",
            "partner_type": "customer",
            "partner_id": self.partner_a.id,
            "amount": 400.0,
            "date": fields.Date.to_date("2026-02-25"),
            "journal_id": self.bank_journal.id,
        })
        payment.action_post()
        self._generate()
        row = self._rows()
        self.assertTrue(row.needs_review)
        self.assertIn("advance", row.review_reason)


class TestCashJournalPrinting(TestCashJournalCommon):
    """The spreadsheet the accountant asked for, beside the PDF."""

    def _wizard(self):
        return self.env["cssk.cash.journal.print"].create({
            "company_id": self.company.id,
            "date_from": fields.Date.to_date("2026-01-01"),
            "date_to": fields.Date.to_date("2026-12-31"),
            "output": "xlsx",
        })

    def test_the_spreadsheet_renders_with_both_sheets(self):
        invoice = self._invoice(
            lines=[(1000.0, self.income_account)], taxes=self.tax_sale_a)
        self._pay(invoice)
        self._generate()
        wizard = self._wizard()
        content, extension = self.env["ir.actions.report"]._render_xlsx(
            "l10n_cssk_cash_journal_base.dennik_xlsx", wizard.ids, data=None)
        self.assertEqual(extension, "xlsx")
        self.assertTrue(content)
        self.assertEqual(content[:2], b"PK", "a real xlsx archive")

    def test_the_spreadsheet_holds_the_rows_of_the_period(self):
        invoice = self._invoice(lines=[(1000.0, self.income_account)])
        self._pay(invoice, payment_date="2026-03-15")
        older = self._invoice(
            lines=[(50.0, self.income_account)], invoice_date="2025-01-10")
        self._pay(older, payment_date="2025-02-01")
        self._generate("2025-01-01", "2026-12-31")
        wizard = self._wizard()
        self.assertEqual(
            len(wizard._cssk_rows()), 1,
            "the period on the wizard decides, not everything in the book")

    def test_a_pdf_needs_a_country_layout(self):
        """The base has no layout of its own; it says so instead of crashing."""
        wizard = self._wizard()
        wizard.output = "pdf"
        if not wizard._cssk_pdf_report():
            with self.assertRaises(UserError):
                wizard.action_print()


class TestCashJournalAccountForm(TestCashJournalCommon):
    """The mapping has a page of its own on the account form.

    Worth a test because the inbound field existed for days with no UI at all —
    added for two-way accounts, reachable only from the chart mapping or the
    shell — and because an inherited page that stops matching its anchor fails
    silently at install on the next Odoo version.
    """

    def test_the_account_form_has_a_cash_journal_page_with_both_fields(self):
        arch = self.env["account.account"].get_view(
            self.env.ref("account.view_account_form").id, "form")["arch"]
        self.assertIn('name="cssk_cash_journal"', arch)
        self.assertIn('name="cssk_cash_category_id"', arch)
        self.assertIn('name="cssk_cash_category_in_id"', arch,
                      "the inbound category needs somewhere to be set")

    def test_both_fields_are_writable_from_the_form(self):
        account = self.expense_account
        account.write({
            "cssk_cash_category_id": self.cat_loan_out.id
            if hasattr(self, "cat_loan_out") else self.cat_goods.id,
            "cssk_cash_category_in_id": self.cat_other_income.id,
        })
        self.assertTrue(account.cssk_cash_category_in_id)


class TestCashCategoryConstraints(TestCashJournalCommon):

    def test_a_transit_category_cannot_reach_the_tax_base(self):
        with self.assertRaises(ValidationError):
            self.env["cssk.cash.category"].create({
                "code": "C9",
                "name": "Bad transit",
                "country_id": self.country.id,
                "kind": "transit",
                "taxable": True,
            })

    def test_a_category_code_is_unique_per_country(self):
        from psycopg2.errors import UniqueViolation
        with self.assertRaises(UniqueViolation), self.env.cr.savepoint():
            self.env["cssk.cash.category"].create({
                "code": "V1",
                "name": "Duplicate",
                "country_id": self.country.id,
                "kind": "expense",
            })

    def test_jednoduche_uctovnictvo_is_not_offered_to_a_czech_company(self):
        """CZ closed it to sole traders (§ 1f zákona 563/1991 Sb.)."""
        self.company.country_id = self.env.ref("base.cz")
        with self.assertRaises(ValidationError):
            self.company.cssk_bookkeeping_regime = "ju"


class TestCashJournalBalances(TestCashJournalCommon):
    """The ledger balances behind SK tabuľka 1a and CZ oddíl D."""

    def _account(self, code, account_type="asset_current"):
        return self.env["account.account"].create({
            "code": code,
            "name": "Balance test %s" % code,
            "account_type": account_type,
        })

    def _entry(self, account, amount, date="2026-05-01", post=True):
        counterpart = self.company_data["default_account_assets"]
        move = self.env["account.move"].create({
            "move_type": "entry",
            "date": fields.Date.to_date(date),
            "journal_id": self.company_data["default_journal_misc"].id,
            "line_ids": [
                (0, 0, {"account_id": account.id, "debit": amount, "credit": 0.0}),
                (0, 0, {"account_id": counterpart.id, "debit": 0.0, "credit": amount}),
            ],
        })
        if post:
            move.action_post()
        return move

    def test_a_slot_with_several_prefixes_sums_all_of_them(self):
        """Every multi-prefix slot (SK r1, r2, r6; CZ d1, d6) used to be 0."""
        first = self._account("977101")
        second = self._account("978101")
        third = self._account("979101")
        self._entry(first, 100.0)
        self._entry(second, 20.0)
        self._entry(third, 3.0)
        self._entry(first, 5000.0, post=False)
        self._entry(first, 7000.0, date="2027-01-15")
        figures = self.env["cssk.cash.figures"]
        date = fields.Date.to_date("2026-12-31")
        self.assertAlmostEqual(
            figures._cssk_balance(self.company, date, ["9771"]), 100.0, places=2)
        self.assertAlmostEqual(
            figures._cssk_balance(self.company, date, ["9771", "9781"]),
            120.0, places=2,
            msg="two prefixes are a union, not an intersection")
        self.assertAlmostEqual(
            figures._cssk_balance(self.company, date, ["9771", "9781", "9791"]),
            123.0, places=2,
            msg="a draft entry and one after the date stay out")

    def test_the_company_filter_survives_several_prefixes(self):
        other = self.setup_other_company()["company"]
        self._entry(self._account("977201"), 40.0)
        figures = self.env["cssk.cash.figures"]
        date = fields.Date.to_date("2026-12-31")
        self.assertAlmostEqual(
            figures._cssk_balance(other, date, ["9772", "9782"]), 0.0, places=2,
            msg="another company's lines must not be counted")


@tagged("post_install", "-at_install")
class TestCashCategoryViews(TransactionCase):
    def test_the_tax_return_row_is_shown_on_the_category(self):
        """Which DPFO / Příloha č. 1 row a category feeds decides the tax
        return, and no view showed it."""
        from lxml import etree
        for view_type in ("list", "form"):
            arch = self.env["cssk.cash.category"].get_views(
                [(False, view_type)])["views"][view_type]["arch"]
            self.assertTrue(etree.fromstring(arch).xpath(
                "//field[@name='tax_return_code']"), view_type)
