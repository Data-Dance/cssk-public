# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged

PARTNER = "odoo.addons.l10n_cssk_payment_reliability.models.res_partner.ResPartner"


@tagged("post_install", "-at_install")
class TestReliability(AccountTestInvoicingCommon):
    @classmethod
    def get_default_groups(cls):
        # account_payment_order (OCA) moves the bank-account access rule to
        # its own group; without it these setups cannot create bank accounts.
        return super().get_default_groups() | (
            cls.env.ref("account_payment_order.group_account_payment", False)
            or cls.env["res.groups"]
        )

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # The messages are matched in English; pin the language so the tests
        # also pass in a database with Slovak or Czech loaded.
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.company = cls.company_data["company"]
        # The relevance gate keys on the fiscal country; no full SK chart needed.
        cls.company.account_fiscal_country_id = cls.env.ref("base.sk")
        cls.bank = cls.env["res.partner.bank"].create({
            "acc_number": "SK6807200002891987426353",
            "partner_id": cls.partner_a.id,
        })

    def _bill(self):
        bill = self.init_invoice(
            "in_invoice", partner=self.partner_a, invoice_date="2026-06-10",
            amounts=[100.0], taxes=self.env["account.tax"],
        )
        bill.partner_bank_id = self.bank
        return bill

    def _run(self, bill, accounts, reliability):
        with patch(f"{PARTNER}._cssk_get_registered_accounts", return_value=accounts), \
             patch(f"{PARTNER}._cssk_get_tax_reliability", return_value=reliability):
            bill._cssk_run_reliability_check()

    def test_registered_account_ok(self):
        bill = self._bill()
        self._run(bill, ["SK6807200002891987426353"], "reliable")
        self.assertEqual(bill.cssk_bank_acc_status, "registered")
        self.assertEqual(bill.cssk_supplier_reliability, "reliable")
        self.assertFalse(bill.cssk_reliability_warning)
        self.assertTrue(bill.cssk_reliability_checked_on)

    def test_unregistered_account_warns(self):
        bill = self._bill()
        self._run(bill, ["SK9999999999999999999999"], "reliable")
        self.assertEqual(bill.cssk_bank_acc_status, "not_registered")
        # the liability since 1. 1. 2025 is § 69 ods. 13 písm. c); ods. 14
        # is now the deregistration list
        self.assertIn("§ 69 ods. 13 písm. c) SK", bill.cssk_reliability_warning)
        self.assertTrue(bill.cssk_reliability_alert)

    def test_unreliable_supplier_warns(self):
        bill = self._bill()
        self._run(bill, ["SK6807200002891987426353"], "unreliable")
        self.assertEqual(bill.cssk_bank_acc_status, "registered")
        self.assertIn("reliability", bill.cssk_reliability_warning.lower())

    def test_a_supplier_that_is_no_vat_payer_has_its_own_status(self):
        """The register says the subject is not a VAT payer: no account to
        compare and no liability, so neither "unknown" nor a warning."""
        bill = self._bill()
        self._run(bill, None, "not_vat_payer")
        self.assertEqual(bill.cssk_bank_acc_status, "not_vat_payer")
        self.assertEqual(bill.cssk_supplier_reliability, "not_vat_payer")
        self.assertFalse(bill.cssk_reliability_warning)

    def test_provider_unavailable_is_unknown(self):
        bill = self._bill()
        self._run(bill, None, None)
        self.assertEqual(bill.cssk_bank_acc_status, "unknown")
        self.assertFalse(bill.cssk_reliability_warning)

    def test_check_uses_single_combined_query(self):
        """The bill check goes through the combined provider hook exactly
        once instead of firing one roundtrip per individual hook."""
        bill = self._bill()
        with patch(
            f"{PARTNER}._cssk_get_reliability_data",
            return_value=(["SK6807200002891987426353"], "reliable"),
        ) as mock_data, patch(
            f"{PARTNER}._cssk_get_registered_accounts",
            side_effect=AssertionError("bill check must use the combined hook"),
        ), patch(
            f"{PARTNER}._cssk_get_tax_reliability",
            side_effect=AssertionError("bill check must use the combined hook"),
        ):
            bill._cssk_run_reliability_check()
        self.assertEqual(mock_data.call_count, 1)
        self.assertEqual(bill.cssk_bank_acc_status, "registered")
        self.assertEqual(bill.cssk_supplier_reliability, "reliable")

    def test_autocheck_on_post(self):
        bill = self._bill()
        with patch(f"{PARTNER}._cssk_get_registered_accounts",
                   return_value=["SK9999999999999999999999"]), \
             patch(f"{PARTNER}._cssk_get_tax_reliability", return_value="reliable"):
            bill.action_post()
        self.assertEqual(bill.state, "posted")  # never blocked
        self.assertEqual(bill.cssk_bank_acc_status, "not_registered")
        self.assertTrue(bill.cssk_reliability_warning)

    # ------------------------------------------------------------------
    # deregistration listing, payment check, scheduled re-check
    # ------------------------------------------------------------------

    def test_a_deregistration_listing_warns(self):
        bill = self._bill()
        with patch(f"{PARTNER}._cssk_get_vat_deregistration",
                   return_value="listed since 2026-09-01"):
            self._run(bill, ["SK6807200002891987426353"], "reliable")
        self.assertEqual(bill.cssk_vat_deregistration, "listed since 2026-09-01")
        self.assertIn("cancelling their registration", bill.cssk_reliability_warning)

    def test_an_unavailable_deregistration_list_is_not_a_warning(self):
        bill = self._bill()
        self._run(bill, ["SK6807200002891987426353"], "reliable")
        self.assertFalse(bill.cssk_vat_deregistration)
        self.assertFalse(bill.cssk_reliability_warning)

    def _payment(self, bank=None):
        return self.env["account.payment"].create({
            "payment_type": "outbound",
            "partner_type": "supplier",
            "partner_id": self.partner_a.id,
            "amount": 100.0,
            "partner_bank_id": (bank or self.bank).id,
            "journal_id": self.company_data["default_journal_bank"].id,
        })

    def test_a_supplier_payment_is_checked_when_posted(self):
        """The liability attaches to paying the account, so the payment is
        checked against the account it actually pays — and still posts."""
        payment = self._payment()
        with patch(f"{PARTNER}._cssk_get_registered_accounts",
                   return_value=["SK9999999999999999999999"]), \
             patch(f"{PARTNER}._cssk_get_tax_reliability", return_value="reliable"):
            payment.action_post()
        self.assertNotEqual(payment.state, "draft")
        self.assertEqual(payment.cssk_bank_acc_status, "not_registered")
        self.assertIn("§ 69 ods. 13 písm. c) SK", payment.cssk_reliability_warning)

    def test_a_customer_payment_is_not_checked(self):
        payment = self.env["account.payment"].create({
            "payment_type": "inbound",
            "partner_type": "customer",
            "partner_id": self.partner_a.id,
            "amount": 100.0,
            "journal_id": self.company_data["default_journal_bank"].id,
        })
        with patch(f"{PARTNER}._cssk_get_reliability_data",
                   side_effect=AssertionError("must not be checked")):
            payment.action_post()
        self.assertFalse(payment.cssk_reliability_checked_on)

    def test_a_register_failure_does_not_block_the_payment(self):
        payment = self._payment()
        with patch(f"{PARTNER}._cssk_get_reliability_data",
                   side_effect=RuntimeError("register down")):
            payment.action_post()
        self.assertNotEqual(payment.state, "draft")

    def test_the_cron_rechecks_only_stale_unpaid_bills(self):
        stale = self._bill()
        fresh = self._bill()
        draft = self._bill()
        with patch(f"{PARTNER}._cssk_get_reliability_data",
                   return_value=(["SK6807200002891987426353"], "reliable")):
            stale.action_post()
            fresh.action_post()
        stale.cssk_reliability_checked_on = "2020-01-01 00:00:00"
        checked = []
        Move = type(self.env["account.move"])
        original = Move._cssk_run_reliability_check

        def spy(move):
            checked.append(move.id)
            return original(move)

        with patch.object(Move, "_cssk_run_reliability_check", spy), \
             patch.object(type(self.env["ir.cron"]), "_commit_progress",
                          return_value=float("inf")), \
             patch(f"{PARTNER}._cssk_get_reliability_data",
                   return_value=(["SK6807200002891987426353"], "reliable")):
            self.env["account.move"]._cron_cssk_recheck_open_bills()
        self.assertIn(stale.id, checked)
        self.assertNotIn(fresh.id, checked)
        self.assertNotIn(draft.id, checked)
        self.assertGreater(stale.cssk_reliability_checked_on.year, 2020)

    # ------------------------------------------------------------------
    # the contact's own rating, and an empty published list
    # ------------------------------------------------------------------

    def test_a_bill_check_keeps_the_contact_rating(self):
        """cssk_tax_reliability on the contact was never written by anything."""
        bill = self._bill()
        self._run(bill, ["SK6807200002891987426353"], "less_reliable")
        self.assertEqual(self.partner_a.cssk_tax_reliability, "less_reliable")
        self.assertTrue(self.partner_a.cssk_reliability_checked_on)

    def test_an_unavailable_rating_leaves_the_contact_alone(self):
        self.partner_a.cssk_tax_reliability = "reliable"
        bill = self._bill()
        self._run(bill, None, None)
        self.assertEqual(self.partner_a.cssk_tax_reliability, "reliable")

    def test_the_contact_can_be_checked_on_demand(self):
        person = self.env["res.partner"].create(
            {"name": "Kontakt", "parent_id": self.partner_a.id})
        action = self.env.ref(
            "l10n_cssk_payment_reliability.action_cssk_refresh_reliability")
        self.assertEqual(action.binding_model_id.model, "res.partner")
        with patch(f"{PARTNER}._cssk_get_tax_reliability",
                   return_value="highly_reliable"), \
             patch.object(type(self.env.user), "_bus_send"):
            person.action_cssk_refresh_reliability()
        # Written where the bill check reads it: on the company.
        self.assertEqual(self.partner_a.cssk_tax_reliability, "highly_reliable")

    def test_a_payer_with_nothing_published_gets_its_own_warning(self):
        bill = self._bill()
        self._run(bill, [], "reliable")
        self.assertEqual(bill.cssk_bank_acc_status, "not_registered")
        self.assertIn("published no bank account", bill.cssk_reliability_warning)

    # ------------------------------------------------------------------
    # telling the user why a check got no answer
    # ------------------------------------------------------------------

    def test_a_missing_country_module_is_named(self):
        """Called on the base function itself, past any provider installed
        in the same database: the base is what answers when none is."""
        from odoo.addons.l10n_cssk_payment_reliability.models.res_partner import (
            ResPartner as BasePartner,
        )
        self.partner_a.country_id = self.env.ref("base.sk")
        problem = BasePartner._cssk_reliability_setup_problem(
            self.partner_a.with_env(self.env))
        self.assertIn("l10n_sk_payment_reliability", problem)

    def test_a_foreign_supplier_is_out_of_scope(self):
        self.partner_a.country_id = self.env.ref("base.de")
        self.assertIn(
            "only Slovak and Czech suppliers",
            self.partner_a.with_env(self.env)._cssk_reliability_setup_problem(),
        )

    def test_manual_check_reports_the_setup_problem(self):
        bill = self._bill()
        with patch(f"{PARTNER}._cssk_get_registered_accounts", return_value=None), \
             patch(f"{PARTNER}._cssk_get_tax_reliability", return_value=None), \
             patch(f"{PARTNER}._cssk_reliability_setup_problem",
                   return_value="No key here."):
            action = bill.action_cssk_check_reliability()
        self.assertEqual(action["tag"], "display_notification")
        self.assertEqual(action["params"]["message"], "No key here.")
        self.assertEqual(bill.cssk_bank_acc_status, "unknown")

    def test_manual_check_reports_a_silent_register(self):
        bill = self._bill()
        with patch(f"{PARTNER}._cssk_get_registered_accounts", return_value=None), \
             patch(f"{PARTNER}._cssk_get_tax_reliability", return_value=None), \
             patch(f"{PARTNER}._cssk_reliability_setup_problem", return_value=False):
            action = bill.action_cssk_check_reliability()
        self.assertIn("did not answer", action["params"]["message"])

    def test_manual_check_with_both_answers_says_nothing(self):
        bill = self._bill()
        with patch(f"{PARTNER}._cssk_get_registered_accounts",
                   return_value=["SK6807200002891987426353"]), \
             patch(f"{PARTNER}._cssk_get_tax_reliability", return_value="reliable"), \
             patch(f"{PARTNER}._cssk_reliability_setup_problem",
                   return_value="must not be asked"):
            self.assertIs(bill.action_cssk_check_reliability(), True)
