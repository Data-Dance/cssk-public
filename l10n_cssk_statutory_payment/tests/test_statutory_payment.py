# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
import re

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

from ..models.statutory_payment_rule import cssk_normalize_text, cssk_parse_period


@tagged("post_install", "-at_install")
class TestStatutoryPayment(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.journal = cls.company_data["default_journal_bank"]
        Account = cls.env["account.account"]
        cls.acc_insurance = Account.create({
            "code": "336900", "name": "Insurance test", "account_type": "liability_current",
            "company_ids": [(6, 0, cls.company.ids)],
        })
        cls.acc_reconcilable = Account.create({
            "code": "336901", "name": "Insurance test (reconcilable)",
            "account_type": "liability_current", "reconcile": True,
            "company_ids": [(6, 0, cls.company.ids)],
        })
        cls.ptype = cls.env["cssk.statutory.payment.type"].create({
            "name": "Test insurance", "code": "test_insurance", "category": "social",
            "period_fallback": "previous_month",
        })
        cls.ptype.with_company(cls.company).account_id = cls.acc_insurance
        cls.rule = cls.env["cssk.statutory.payment.rule"].create({
            "name": "Test insurer", "sequence": 1, "type_id": cls.ptype.id,
            "iban_pattern": r"^XX\d{2}9999", "constant_symbols": "3118",
            "period_source": "specific_symbol",
            "period_pattern": r"(?P<mm>0[1-9]|1[0-2])(?P<yyyy>20\d{2})$",
            "auto_book": True,
        })
        cls.name_rule = cls.env["cssk.statutory.payment.rule"].create({
            "name": "Test insurer by name", "sequence": 2, "type_id": cls.ptype.id,
            "label_pattern": r"test poistovna",
        })

    def _line(self, **vals):
        values = {
            "journal_id": self.journal.id, "date": "2026-05-29", "amount": -1247.50,
            "payment_ref": "Uhrada poistneho",
        }
        values.update(vals)
        return self.env["account.bank.statement.line"].create(values)

    # -- pure helpers ---------------------------------------------------

    def test_period_parsing(self):
        fs = re.compile(r"^(?:1100|1700|8100)(?P<mm>\d{2})(?P<yyyy>\d{4})$")
        self.assertEqual(cssk_parse_period(fs, "1100042026"), (datetime.date(2026, 4, 1), "month"))
        self.assertEqual(cssk_parse_period(fs, "1100422026"), (datetime.date(2026, 4, 1), "quarter"))
        self.assertEqual(cssk_parse_period(fs, "1100442026"), (datetime.date(2026, 10, 1), "quarter"))
        self.assertEqual(cssk_parse_period(fs, "1700992025"), (datetime.date(2025, 1, 1), "year"))
        self.assertEqual(cssk_parse_period(fs, "1100002026"), (datetime.date(2026, 1, 1), "year"))
        self.assertEqual(cssk_parse_period(fs, "1100132026"), (False, False), "no month 13")
        self.assertEqual(cssk_parse_period(fs, "999"), (False, False))

    def test_normalize_text(self):
        self.assertEqual(cssk_normalize_text("  Sociálna   POISŤOVŇA "), "socialna poistovna")

    def test_rule_needs_a_condition_and_valid_patterns(self):
        Rule = self.env["cssk.statutory.payment.rule"]
        with self.assertRaises(ValidationError):
            Rule.create({"name": "everything", "type_id": self.ptype.id})
        with self.assertRaises(ValidationError):
            Rule.create({"name": "bad", "type_id": self.ptype.id, "label_pattern": "("})
        with self.assertRaises(ValidationError):
            Rule.create({"name": "no year", "type_id": self.ptype.id, "label_pattern": "x",
                         "period_source": "specific_symbol", "period_pattern": r"(?P<mm>\d\d)"})

    # -- recognition ----------------------------------------------------

    def test_recognised_with_period_from_the_symbol(self):
        line = self._line(account_number="XX12 9999 0000 0000 0000 0001",
                          constant_symbol="3118", specific_symbol="0000042026")
        self.assertEqual(line.cssk_payment_type_id, self.ptype)
        self.assertEqual(line.cssk_payment_rule_id, self.rule)
        self.assertEqual(line.cssk_payment_period, fields.Date.to_date("2026-04-01"))
        self.assertEqual(line.cssk_payment_period_label, "04/2026")
        self.assertFalse(line.is_reconciled, "auto-booking is off for the company")

    def test_every_condition_must_hold(self):
        line = self._line(account_number="XX1299990000000000000001", constant_symbol="3558",
                          specific_symbol="0000042026")
        self.assertFalse(line.cssk_payment_type_id, "wrong constant symbol")
        incoming = self._line(account_number="XX1299990000000000000001", constant_symbol="3118",
                              amount=50.0)
        self.assertFalse(incoming.cssk_payment_type_id, "rules are outgoing by default")

    def test_name_rule_falls_back_to_previous_month(self):
        line = self._line(partner_name="TEST Poisťovňa, a.s.")
        self.assertEqual(line.cssk_payment_rule_id, self.name_rule)
        self.assertEqual(line.cssk_payment_period, fields.Date.to_date("2026-04-01"))

    def test_hand_set_type_survives_reclassification(self):
        other = self.env["cssk.statutory.payment.type"].create({"name": "Other", "code": "test_other"})
        line = self._line(partner_name="Test poistovna")
        line.cssk_payment_type_id = other
        self.assertFalse(line.cssk_payment_rule_id)
        line._cssk_classify()
        self.assertEqual(line.cssk_payment_type_id, other)

    def test_rule_type_is_dropped_when_no_rule_matches_any_more(self):
        line = self._line(partner_name="Test poistovna")
        self.name_rule.label_pattern = "nobody"
        line._cssk_classify()
        self.assertFalse(line.cssk_payment_type_id)
        self.assertFalse(line.cssk_payment_period)

    # -- booking --------------------------------------------------------

    def test_book_moves_the_suspense_leg(self):
        line = self._line(account_number="XX1299990000000000000001", constant_symbol="3118",
                          specific_symbol="0000042026")
        result = line._cssk_book()
        self.assertEqual(result["booked"], line, result["skipped"])
        self.assertTrue(line.is_reconciled)
        counterpart = line.move_id.line_ids.filtered(lambda l: l.account_id == self.acc_insurance)
        self.assertEqual(counterpart.balance, 1247.50)
        self.assertEqual(counterpart.cssk_payment_type_id, self.ptype)
        self.assertEqual(counterpart.cssk_payment_period, fields.Date.to_date("2026-04-01"))
        self.assertIn("04/2026", counterpart.name)
        # Odoo's own undo puts it back in suspense; the type stays on the line.
        line.action_undo_reconciliation()
        self.assertFalse(line.is_reconciled)
        self.assertEqual(line.cssk_payment_type_id, self.ptype)
        self.assertEqual(line._cssk_book()["booked"], line)

    def test_auto_book_on_import_when_the_company_allows_it(self):
        self.company.cssk_statutory_auto_book = True
        line = self._line(account_number="XX1299990000000000000001", constant_symbol="3118",
                          specific_symbol="0000042026")
        self.assertTrue(line.is_reconciled)
        suggestion = self._line(partner_name="Test poistovna")
        self.assertFalse(suggestion.is_reconciled, "a name-only rule never books by itself")

    def test_book_skips_without_account_or_inside_the_lock_date(self):
        bare = self.env["cssk.statutory.payment.type"].create({"name": "No account", "code": "test_bare"})
        line = self._line(partner_name="Nobody")
        line.cssk_payment_type_id = bare
        result = line._cssk_book()
        self.assertFalse(result["booked"])
        self.assertFalse(line.is_reconciled)

        locked = self._line(partner_name="Test poistovna", date="2026-01-15")
        # Odoo refuses a lock date while unreconciled statement lines sit
        # before it, which is exactly the situation under test: set it below
        # the ORM, as a lock date set before the line was imported would be.
        self.env.cr.execute("UPDATE res_company SET fiscalyear_lock_date = '2026-01-31' WHERE id = %s",
                            [self.company.id])
        self.env.invalidate_all()
        result = locked._cssk_book()
        self.assertFalse(result["booked"])
        self.assertEqual(result["skipped"][0][0], locked)
        self.assertFalse(locked.is_reconciled)
        self.assertEqual(locked.move_id.line_ids.mapped("account_id") & self.acc_insurance,
                         self.env["account.account"], "nothing half-written")

    def _payroll_liability(self, partner):
        payroll = self.env["account.move"].create({
            "move_type": "entry", "date": "2026-04-30", "journal_id": self.company_data["default_journal_misc"].id,
            "line_ids": [
                (0, 0, {"account_id": self.company_data["default_account_expense"].id, "debit": 1247.50}),
                (0, 0, {"account_id": self.acc_reconcilable.id, "credit": 1247.50, "partner_id": partner.id}),
            ],
        })
        payroll.action_post()
        return payroll.line_ids.filtered(lambda l: l.account_id == self.acc_reconcilable)

    def test_book_reconciles_the_one_open_item_it_settles(self):
        self.ptype.with_company(self.company).account_id = self.acc_reconcilable
        insurer = self.env["res.partner"].create({"name": "Test insurer"})
        liability = self._payroll_liability(insurer)
        line = self._line(account_number="XX1299990000000000000001", constant_symbol="3118",
                          specific_symbol="0000042026", partner_id=insurer.id)
        line._cssk_book()
        self.assertTrue(liability.reconciled)

    def test_book_never_reconciles_on_amount_alone(self):
        self.ptype.with_company(self.company).account_id = self.acc_reconcilable
        someone_else = self.env["res.partner"].create({"name": "Another insurer"})
        liability = self._payroll_liability(someone_else)
        no_partner = self._line(account_number="XX1299990000000000000001", constant_symbol="3118",
                                specific_symbol="0000042026")
        self.assertEqual(no_partner._cssk_book()["booked"], no_partner)
        self.assertFalse(liability.reconciled, "same amount, no partner: not an identity")
        insurer = self.env["res.partner"].create({"name": "Test insurer"})
        other_partner = self._line(account_number="XX1299990000000000000001", constant_symbol="3118",
                                   specific_symbol="0000042026", partner_id=insurer.id)
        other_partner._cssk_book()
        self.assertFalse(liability.reconciled, "same amount, another partner")

    def test_retyping_by_hand_replaces_only_a_guessed_period(self):
        vat_like = self.env["cssk.statutory.payment.type"].create({
            "name": "VAT-like", "code": "test_vat_like", "period_fallback": "none",
        })
        guessed = self._line(partner_name="Test poistovna")  # previous month, a guess
        self.assertEqual(guessed.cssk_payment_period, fields.Date.to_date("2026-04-01"))
        guessed.cssk_payment_type_id = vat_like
        self.assertFalse(guessed.cssk_payment_period, "the old type's guess is gone")

        stated = self._line(account_number="XX1299990000000000000001", constant_symbol="3118",
                            specific_symbol="0000022026")  # February, read from the symbol
        stated.cssk_payment_type_id = vat_like
        self.assertEqual(stated.cssk_payment_period, fields.Date.to_date("2026-02-01"),
                         "a period the payment states survives the retype")

    def test_actions_return_a_notification(self):
        line = self._line(partner_name="Test poistovna")
        self.assertEqual(line.action_cssk_classify()["tag"], "display_notification")
        self.assertEqual(line.action_cssk_book()["params"]["type"], "success")
        self.assertTrue(line.is_reconciled)


@tagged("post_install", "-at_install")
class TestStatutoryPaymentCoverage(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.journal = cls.company_data["default_journal_bank"]
        account = cls.env["account.account"].create({
            "code": "336910", "name": "Insurance coverage test", "account_type": "liability_current",
            "company_ids": [(6, 0, cls.company.ids)],
        })
        Type = cls.env["cssk.statutory.payment.type"]
        cls.monthly = Type.create({
            "name": "Monthly insurance", "code": "test_monthly", "category": "social",
            "expected_monthly": True,
        })
        cls.monthly.with_company(cls.company).account_id = account
        cls.occasional = Type.create({"name": "Occasional tax", "code": "test_occasional", "category": "tax"})

    def _paid(self, ptype, period, amount=-100.0):
        period = fields.Date.to_date(period)
        return self.env["account.bank.statement.line"].create({
            "journal_id": self.journal.id, "amount": amount, "payment_ref": ptype.name,
            "date": period + relativedelta(months=1, days=7),
            "cssk_payment_type_id": ptype.id, "cssk_payment_period": period,
            "cssk_payment_period_kind": "month",
        })

    def _wizard(self, date_from, date_to):
        return self.env["cssk.statutory.payment.coverage"].create({
            "company_id": self.company.id, "date_from": date_from, "date_to": date_to,
        })

    def test_months_paid_booked_missing_and_not_due(self):
        self._paid(self.monthly, "2025-01-01")._cssk_book()
        self._paid(self.monthly, "2025-02-01")
        self._paid(self.monthly, "2025-02-01", amount=-20.0)
        self._paid(self.monthly, "2025-04-01")
        self._paid(self.occasional, "2025-03-01")
        wizard = self._wizard("2024-11-01", "2025-06-30")
        rows = wizard._cssk_coverage_rows(today=datetime.date(2025, 7, 5))
        by_type = {row["type"]: [cell["state"] for cell in row["cells"]] for row in rows}
        self.assertEqual(list(by_type), [self.monthly, self.occasional])
        self.assertEqual(by_type[self.monthly], [
            "none", "none",          # 11-12/2024: before the first payment
            "booked",                # 01/2025
            "to_book",               # 02/2025: two payments, not booked
            "missing",               # 03/2025
            "to_book",               # 04/2025
            "missing",               # 05/2025: due by the end of June
            "not_due",               # 06/2025: due by the end of July
        ])
        self.assertEqual(by_type[self.occasional], ["none"] * 4 + ["to_book"] + ["none"] * 3,
                         "a type not expected every month is never missing")
        february = rows[0]["cells"][3]
        self.assertEqual((february["count"], february["amount"]), (2, -120.0))

    def test_first_payment_found_before_the_range(self):
        self._paid(self.monthly, "2024-11-01")
        rows = self._wizard("2025-01-01", "2025-02-28")._cssk_coverage_rows(today=datetime.date(2025, 6, 1))
        self.assertEqual([cell["state"] for cell in rows[0]["cells"]], ["missing", "missing"])

    def test_summary_counts_and_actions(self):
        self._paid(self.monthly, "2025-01-01")._cssk_book()
        self._paid(self.monthly, "2025-02-01")
        Line = self.env["account.bank.statement.line"]
        untyped = Line.create({"journal_id": self.journal.id, "date": "2025-03-03", "amount": -50.0,
                               "payment_ref": "Unknown"})
        Line.create({"journal_id": self.journal.id, "date": "2025-03-04", "amount": 80.0,
                     "payment_ref": "Incoming, no document"})
        wizard = self._wizard("2025-01-01", "2025-12-31")
        self.assertEqual(wizard.line_count, 4)
        self.assertEqual(wizard.unmatched_count, 3)
        self.assertEqual(wizard.to_book_count, 1)
        self.assertEqual(wizard.untyped_count, 1)
        self.assertAlmostEqual(wizard.matched_percent, 25.0)
        self.assertIn("missing", wizard.matrix_html)
        action = wizard.action_open_untyped()
        self.assertEqual(Line.search(action["domain"]), untyped)
        self.assertEqual(Line.search(wizard.action_open_to_book()["domain"]).cssk_payment_type_id, self.monthly)

    def test_empty_range_and_dates_checked(self):
        wizard = self._wizard("2025-01-01", "2025-01-31")
        self.assertEqual(wizard.missing_count, 0)
        self.assertIn("No statutory payments", wizard.matrix_html)
        with self.assertRaises(ValidationError):
            self._wizard("2025-02-01", "2025-01-31")
