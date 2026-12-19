# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

# Shapes copied from a Slovak company's real VÚB statement (2026), with the
# taxpayer's personal tax account and the employer's variable symbol replaced.
OUD = "1234567890"


def fs_iban(prefix):
    return "SK00 8180 %s %s" % (prefix, OUD)


@tagged("post_install", "-at_install")
class TestSkStatutoryPayment(AccountTestInvoicingCommon):

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.journal = cls.company_data["default_journal_bank"]

    def _line(self, **vals):
        values = {"journal_id": self.journal.id, "date": "2026-05-29", "amount": -100.0}
        values.update(vals)
        return self.env["account.bank.statement.line"].create(values)

    def _code(self, line):
        return line.cssk_payment_type_id.code

    def test_wage_tax_advance_by_account_prefix(self):
        line = self._line(
            amount=-279.05, payment_ref="Uhrada preddavkovej dane",
            account_number=fs_iban("500259"), partner_name="Financne riaditelstvo Slovenskej republiky",
            variable_symbol="1100042026",
        )
        self.assertEqual(self._code(line), "wage_tax_advance")
        self.assertEqual(line.cssk_payment_period, datetime.date(2026, 4, 1))
        self.assertTrue(line.cssk_payment_rule_id.auto_book)

    def test_the_prefix_not_the_symbol_names_the_tax(self):
        # 1100MMRRRR is the variable symbol of VAT, wage-tax advances and
        # road-tax advances alike; only the account prefix tells them apart.
        vat = self._line(account_number=fs_iban("500240"), variable_symbol="1100062026")
        quarterly = self._line(account_number=fs_iban("500240"), variable_symbol="1100422026")
        road = self._line(account_number=fs_iban("501163"), variable_symbol="1100062026")
        cit = self._line(account_number=fs_iban("500224"), variable_symbol="1700992025")
        self.assertEqual(self._code(vat), "vat")
        self.assertEqual((vat.cssk_payment_period, vat.cssk_payment_period_kind), (datetime.date(2026, 6, 1), "month"))
        self.assertEqual(quarterly.cssk_payment_period_label, "Q2/2026")
        self.assertEqual(self._code(road), "road_tax")
        self.assertEqual(self._code(cit), "income_tax")
        self.assertEqual(cit.cssk_payment_period_label, "2025")

    def test_social_insurance(self):
        line = self._line(
            amount=-1247.50, payment_ref="Uhrada soc. poist.",
            account_number="SK00 8180 0000 0070 0000 0001", partner_name="Socialna poistovna, pobocka Bratislava",
            variable_symbol="1000000001", constant_symbol="3118", specific_symbol="0000042026",
        )
        self.assertEqual(self._code(line), "social_insurance")
        self.assertEqual(line.cssk_payment_period, datetime.date(2026, 4, 1))
        self.assertTrue(line.cssk_payment_rule_id.auto_book)

    def test_social_insurance_penalty_is_not_premium(self):
        line = self._line(account_number="SK0081800000007000000001", constant_symbol="1118")
        self.assertEqual(self._code(line), "penalty")

    def test_health_insurance(self):
        line = self._line(
            amount=-400.0, payment_ref="Dovera ZP",
            account_number="SK0081800000007000000002", partner_name="DOVERA zdravotna poistovna, a.s.",
            variable_symbol="5400000000", constant_symbol="3558", specific_symbol="0000042026",
        )
        self.assertEqual(self._code(line), "health_insurance")
        self.assertEqual(line.cssk_payment_period, datetime.date(2026, 4, 1))
        self.assertTrue(line.cssk_payment_rule_id.auto_book)

    def test_transaction_tax_withheld_by_the_bank(self):
        line = self._line(
            date="2026-09-03", amount=-40.41, payment_ref="Transakčná daň za transakcie",
            account_number="SK0002000000000000000001",
            variable_symbol="999", constant_symbol="8148", specific_symbol="202608",
        )
        self.assertEqual(self._code(line), "sk_financial_transaction_tax")
        self.assertEqual(line.cssk_payment_period, datetime.date(2026, 8, 1))
        older = self._line(date="2026-01-05", amount=-29.79, payment_ref="Transakčná daň za transakcie")
        self.assertEqual(self._code(older), "sk_financial_transaction_tax")
        self.assertEqual(older.cssk_payment_period, datetime.date(2025, 12, 1), "the month before")

    def test_lines_without_account_or_symbols_are_only_suggestions(self):
        sp = self._line(payment_ref="Uhrada soc. poist.", partner_name="Socialna poistovna, pobocka Bratislava")
        zp = self._line(payment_ref="Dovera ZP", partner_name="DOVERA zdravotna poistovna, a.s.")
        fs = self._line(payment_ref="Financne riaditelstvo", partner_name="Financne riaditelstvo")
        fee = self._line(amount=-1.5, payment_ref="Popl.za zmenu   -Trv/autom.prevodu")
        account_fee = self._line(amount=-13.0, payment_ref="Vedenie konta Biznis ucet")
        self.assertEqual(
            [self._code(x) for x in (sp, zp, fs, fee, account_fee)],
            ["social_insurance", "health_insurance", "tax_other", "bank_fee", "bank_fee"],
        )
        self.assertFalse(any((sp | zp | fs | fee | account_fee).mapped("cssk_payment_rule_id.auto_book")))

    def test_wage_by_constant_symbol(self):
        line = self._line(amount=-1815.40, payment_ref="Osobny ucet", partner_name="Employee",
                          account_number="SK0011000000000000000001",
                          variable_symbol="0000042026", constant_symbol="0038")
        self.assertEqual(self._code(line), "net_wage")
        self.assertEqual(line.cssk_payment_period, datetime.date(2026, 4, 1))
        self.assertTrue(line.cssk_payment_rule_id.auto_book)
        no_period = self._line(constant_symbol="0138", variable_symbol="123")
        self.assertEqual(no_period.cssk_payment_period, datetime.date(2026, 4, 1), "the month before")

    def test_symbols_filled_in_later_are_recognised_but_not_booked(self):
        """A feed that dropped the symbols (GoCardless did) leaves a wage and a
        wage-tax advance unrecognised or only suggested; when a later feed
        fills them in, the rules run again. Booking stays a separate step."""
        self.company.cssk_statutory_auto_book = True
        wage = self._line(amount=-931.40, date="2026-06-22", payment_ref="Osobny ucet J.Novak",
                          partner_name="Employee")
        tax = self._line(amount=-489.47, date="2026-06-22", payment_ref="Uhrada preddavkovej dane",
                         partner_name="Financne riaditelstvo Slovenskej republiky")
        self.assertFalse(wage.cssk_payment_type_id)
        self.assertEqual(self._code(tax), "tax_other")
        wage.write({"account_number": "SK0011000000000000000001",
                    "variable_symbol": "0000052026", "constant_symbol": "0038"})
        tax.write({"account_number": fs_iban("500259"), "variable_symbol": "1100052026"})
        self.assertEqual(self._code(wage), "net_wage")
        self.assertEqual(wage.cssk_payment_period, datetime.date(2026, 5, 1))
        self.assertEqual(self._code(tax), "wage_tax_advance")
        self.assertEqual(tax.cssk_payment_period, datetime.date(2026, 5, 1))
        self.assertFalse(any((wage | tax).mapped("is_reconciled")), "recognised, not booked")

    def test_a_type_set_by_hand_survives_symbols_filled_in_later(self):
        line = self._line(payment_ref="Osobny ucet", partner_name="Employee")
        bank_fee = self.env.ref("l10n_cssk_statutory_payment.type_bank_fee")
        line.cssk_payment_type_id = bank_fee
        line.write({"variable_symbol": "0000052026", "constant_symbol": "0038"})
        self.assertEqual(line.cssk_payment_type_id, bank_fee)

    def test_road_tax_by_text_is_a_suggestion(self):
        line = self._line(amount=-33.33, payment_ref="Cestna dan", partner_name="Cestna dan")
        self.assertEqual(self._code(line), "road_tax")
        self.assertFalse(line.cssk_payment_rule_id.auto_book)

    def test_a_payment_to_the_accountant_for_payroll_is_not_a_wage(self):
        line = self._line(amount=-15.0, payment_ref="Faktura ucto a mzdy 11/2026", partner_name="Accountant s.r.o.")
        self.assertFalse(line.cssk_payment_type_id)

    def test_booking_lands_on_the_slovak_chart_accounts(self):
        self.company.cssk_statutory_auto_book = True
        lines = (
            self._line(account_number=fs_iban("500259"), variable_symbol="1100042026")
            | self._line(account_number="SK0081800000007000000001", constant_symbol="3118",
                         specific_symbol="0000042026")
            | self._line(payment_ref="Transakčná daň za transakcie", variable_symbol="999",
                         constant_symbol="8148", specific_symbol="202604")
            | self._line(account_number=fs_iban("500240"), variable_symbol="1100042026")
        )
        self.assertTrue(all(lines.mapped("is_reconciled")))
        codes = [
            line.move_id.line_ids.filtered("cssk_payment_type_id").account_id.code[:3]
            for line in lines
        ]
        self.assertEqual(codes, ["342", "336", "538", "343"])

    def test_someone_elses_tax_account_is_not_booked_automatically(self):
        self.company.cssk_statutory_auto_book = True
        self.company.l10n_sk_tax_account_number = OUD
        own = self._line(account_number=fs_iban("500224"), variable_symbol="1700992025")
        owner = self._line(account_number="SK00 8180 500208 9999999999", variable_symbol="1700992025")
        self.assertTrue(own.is_reconciled)
        self.assertEqual(self._code(owner), "income_tax", "still recognised")
        self.assertFalse(owner.is_reconciled, "but left for a person to decide")

    def test_rules_do_not_apply_to_a_czech_company(self):
        self.company.account_fiscal_country_id = self.env.ref("base.cz")
        line = self._line(account_number=fs_iban("500259"), variable_symbol="1100042026")
        self.assertFalse(line.cssk_payment_type_id)
