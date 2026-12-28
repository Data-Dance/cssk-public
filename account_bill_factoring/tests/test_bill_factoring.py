# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestBillFactoring(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # The messages are matched in English; pin the language so the tests
        # also pass in a database with Slovak or Czech loaded.
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.factor = cls.env["res.partner"].create(
            {"name": "Factor", "is_company": True, "is_factoring_company": True}
        )
        cls.factor_bank = cls.env["res.partner.bank"].create(
            {"acc_number": "DE89370400440532013000", "partner_id": cls.factor.id,
             "allow_out_payment": True}
        )
        cls.carrier = cls.env["res.partner"].create(
            {"name": "Carrier", "is_company": True}
        )
        cls.carrier_bank = cls.env["res.partner.bank"].create(
            {"acc_number": "SK3112000000198742637541", "partner_id": cls.carrier.id,
             "allow_out_payment": True}
        )
        cls.stranger = cls.env["res.partner"].create({"name": "Stranger"})
        cls.stranger_bank = cls.env["res.partner.bank"].create(
            {"acc_number": "CZ6508000000192000145399", "partner_id": cls.stranger.id}
        )

    def _bill(self, partner=None, date="2026-12-01", post=False):
        return self.init_invoice(
            "in_invoice", partner=partner or self.carrier,
            invoice_date=fields.Date.from_string(date), amounts=[1000.0], post=post,
        )

    def _factor_carrier(self, since=False):
        self.carrier.write(
            {"factoring_partner_id": self.factor.id, "factoring_date_from": since}
        )

    # ------------------------------------------------------------------
    # The flag on the bill
    # ------------------------------------------------------------------
    def test_unfactored_supplier_is_paid_itself(self):
        bill = self._bill()
        self.assertFalse(bill.is_factored)
        self.assertFalse(bill.factoring_partner_id)
        self.assertEqual(bill.partner_bank_id, self.carrier_bank)

    def test_supplier_default_makes_bill_factored(self):
        self._factor_carrier()
        bill = self._bill()
        self.assertTrue(bill.is_factored)
        self.assertEqual(bill.factoring_partner_id, self.factor)
        self.assertEqual(bill.bank_partner_id, self.factor)
        self.assertEqual(bill.partner_bank_id, self.factor_bank)
        # Booked on the supplier all the same.
        self.assertEqual(bill.partner_id, self.carrier)
        self.assertEqual(bill.commercial_partner_id, self.carrier)

    def test_default_from_a_contact_person(self):
        """A bill addressed to a contact of the supplier follows the company."""
        self._factor_carrier()
        person = self.env["res.partner"].create(
            {"name": "Dispatcher", "parent_id": self.carrier.id}
        )
        self.assertEqual(person.factoring_partner_id, self.factor)
        bill = self._bill(partner=person)
        self.assertTrue(bill.is_factored)
        self.assertEqual(bill.partner_bank_id, self.factor_bank)

    def test_factoring_start_date(self):
        self._factor_carrier(since="2026-12-15")
        self.assertFalse(self._bill(date="2026-12-01").is_factored)
        self.assertTrue(self._bill(date="2026-12-15").is_factored)

    def test_switched_off_on_one_bill(self):
        self._factor_carrier()
        bill = self._bill()
        with Form(bill) as form:
            form.is_factored = False
        self.assertFalse(bill.factoring_partner_id)
        self.assertEqual(bill.partner_bank_id, self.carrier_bank)
        bill.action_post()
        self.assertEqual(bill.state, "posted")

    def test_switched_on_for_one_bill(self):
        """Factoring of single invoices: no default on the supplier."""
        bill = self._bill()
        with Form(bill) as form:
            form.is_factored = True
            form.factoring_partner_id = self.factor
        self.assertEqual(bill.partner_bank_id, self.factor_bank)
        bill.action_post()
        self.assertEqual(bill.state, "posted")

    def test_supplier_default_change_leaves_bills_alone(self):
        self._factor_carrier()
        factored = self._bill()
        self.carrier.factoring_partner_id = False
        plain = self._bill()
        self.assertTrue(factored.is_factored)
        self.assertEqual(factored.partner_bank_id, self.factor_bank)
        self.assertFalse(plain.is_factored)
        self.assertEqual(plain.partner_bank_id, self.carrier_bank)

    def test_credit_note_and_customer_invoice_untouched(self):
        self._factor_carrier()
        refund = self.init_invoice("in_refund", partner=self.carrier, amounts=[10.0])
        invoice = self.init_invoice("out_invoice", partner=self.carrier, amounts=[10.0])
        for move in refund | invoice:
            self.assertFalse(move.is_factored)
            self.assertEqual(move.bank_partner_id, move.company_id.partner_id)

    def test_copy_stays_factored(self):
        """A duplicate keeps the factor's account, so it keeps the factor."""
        bill = self._bill()
        bill.write({"is_factored": True, "factoring_partner_id": self.factor.id})
        copy = bill.copy()
        self.assertTrue(copy.is_factored)
        self.assertEqual(copy.factoring_partner_id, self.factor)
        self.assertEqual(copy.partner_bank_id, self.factor_bank)

    def test_supplier_cannot_factor_itself(self):
        with self.assertRaises(ValidationError):
            self.factor.factoring_partner_id = self.factor

    # ------------------------------------------------------------------
    # Confirming
    # ------------------------------------------------------------------
    def test_factored_bill_needs_the_factors_account(self):
        self._factor_carrier()
        for wrong in (self.carrier_bank, self.env["res.partner.bank"]):
            bill = self._bill()
            bill.partner_bank_id = wrong
            with self.assertRaisesRegex(ValidationError, "must be paid"):
                bill.action_post()
        bill = self._bill()
        bill.action_post()
        self.assertEqual(bill.state, "posted")
        self.assertEqual(bill.partner_bank_id, self.factor_bank)

    def test_factored_bill_needs_a_factor(self):
        bill = self._bill()
        bill.write({"is_factored": True, "factoring_partner_id": False})
        with self.assertRaisesRegex(ValidationError, "no factoring company"):
            bill.action_post()

    def test_posted_factored_bill_keeps_its_account(self):
        self._factor_carrier()
        bill = self._bill(post=True)
        with self.assertRaisesRegex(ValidationError, "must be paid"):
            bill.partner_bank_id = self.carrier_bank

    def test_confirmed_bill_keeps_its_factoring(self):
        self._factor_carrier()
        bill = self._bill(post=True)
        with self.assertRaisesRegex(UserError, "Reset it to draft"):
            bill.is_factored = False
        with self.assertRaisesRegex(UserError, "Reset it to draft"):
            bill.factoring_partner_id = False
        bill.is_factored = True  # unchanged: allowed
        bill.button_draft()
        bill.write({"is_factored": False})
        self.assertEqual(bill.partner_bank_id, self.carrier_bank)
        bill.action_post()

    def test_foreign_account_warning(self):
        bill = self._bill()
        self.assertFalse(bill.factoring_foreign_account)
        bill.partner_bank_id = self.stranger_bank
        self.assertTrue(bill.factoring_foreign_account)
        self.assertEqual(bill.partner_bank_owner_id, self.stranger)
        bill.write({"is_factored": True, "factoring_partner_id": self.factor.id,
                    "partner_bank_id": self.factor_bank.id})
        self.assertFalse(bill.factoring_foreign_account)

    # ------------------------------------------------------------------
    # Paying
    # ------------------------------------------------------------------
    def _register(self, bills, **vals):
        return self.env["account.payment.register"].with_context(
            active_model="account.move", active_ids=bills.ids
        ).create(vals)

    def test_register_payment_pays_the_factor(self):
        self._factor_carrier()
        bill = self._bill(post=True)
        wizard = self._register(bill)
        self.assertEqual(wizard.partner_bank_id, self.factor_bank)
        payment = wizard._create_payments()
        self.assertEqual(payment.partner_id, self.carrier)
        self.assertEqual(payment.partner_bank_id, self.factor_bank)
        self.assertIn(bill.payment_state, ("paid", "in_payment"))

    def test_grouped_payment_keeps_factored_and_plain_apart(self):
        factored = self._bill()
        factored.write({"is_factored": True, "factoring_partner_id": self.factor.id})
        factored.action_post()
        plain = self._bill(post=True)
        payments = self._register(factored | plain, group_payment=True)._create_payments()
        self.assertEqual(len(payments), 2)
        self.assertEqual(
            set(payments.mapped("partner_bank_id").ids),
            {self.factor_bank.id, self.carrier_bank.id},
        )
        self.assertEqual(set(payments.mapped("partner_id").ids), {self.carrier.id})

    def test_manual_payment_may_use_a_factor_account(self):
        payment = self.env["account.payment"].create({
            "payment_type": "outbound",
            "partner_type": "supplier",
            "partner_id": self.carrier.id,
            "amount": 100.0,
            "journal_id": self.company_data["default_journal_bank"].id,
            "partner_bank_id": self.factor_bank.id,
        })
        self.assertIn(self.factor_bank, payment.available_partner_bank_ids)
        self.assertIn(self.carrier_bank, payment.available_partner_bank_ids)
        self.assertNotIn(self.stranger_bank, payment.available_partner_bank_ids)
        # Recomputing the payee's accounts must not drop the factor's.
        payment.partner_id = self.carrier
        payment.journal_id = self.company_data["default_journal_bank"]
        self.assertEqual(payment.partner_bank_id, self.factor_bank)
        payment.action_post()
        self.assertEqual(payment.partner_bank_id, self.factor_bank)

    def test_vat_stays_with_the_supplier(self):
        self._factor_carrier()
        bill = self.init_invoice(
            "in_invoice", partner=self.carrier, amounts=[1000.0],
            taxes=self.tax_purchase_a, post=True,
        )
        payable = bill.line_ids.filtered(
            lambda l: l.account_id.account_type == "liability_payable"
        )
        self.assertEqual(payable.partner_id, self.carrier)
        tax_lines = bill.line_ids.filtered("tax_line_id")
        self.assertTrue(tax_lines)
        self.assertEqual(tax_lines.partner_id, self.carrier)
        self.assertEqual(bill.factoring_partner_id, self.factor)
