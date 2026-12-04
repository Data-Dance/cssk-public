# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import base64
from datetime import date

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import UserError
from odoo.tests import Form, tagged

from freezegun import freeze_time


@tagged("post_install", "-at_install")
class TestVatPeriodLock(AccountTestInvoicingCommon):
    """A submitted VAT return sets the company's tax lock date to its period
    end, and every path that reads or writes the period afterwards behaves."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.env.user.lang = "en_US"
        cls.company = cls.company_data["company"]
        cls.company.vat = "SK2023456787"
        cls.company.tax_lock_date = False
        cls.company.l10n_cssk_tax_authority_id = cls.env[
            "cssk.tax.authority"].sudo().create({
                "name": "Daňový úrad Lock", "code": "SK-LOCK",
                "country_id": cls.env.ref("base.sk").id,
                "submission_code": "Daňový úrad Lock",
            })
        template = cls.env["ir.ui.view"].create({
            "name": "cssk vat period lock test template", "type": "qweb",
            "arch": "<t t-name='cssk_vat_period_lock_template'><DPH/></t>",
        })
        schema = (
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b'<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">'
            b'<xs:element name="DPH"/></xs:schema>')
        cls.version = cls.env["cssk.vat.return.version"].create({
            "name": "LOCK", "country_id": cls.env.ref("base.sk").id,
            "valid_from": "2025-01-01",
            "xml_template_ref_id": template.id,
            "xml_root_element": "DPH",
            "xml_schema_filename": "lock.xsd",
            "xml_schema_data": base64.b64encode(schema),
            "statement_type_ids": [
                (0, 0, {"code": "R", "name": "Riadny", "fa_xml_value": "R"}),
                (0, 0, {"code": "D", "name": "Dodatočné", "fa_xml_value": "D"}),
                (0, 0, {"code": "O", "name": "Opravné", "fa_xml_value": "O"}),
            ],
            "line_def_ids": [(0, 0, {
                "code": "r01", "name": "base", "sequence": 1, "kind": "tags",
                "tag_formula": "-01"})],
        })

    def _return(self, date_from="2026-06-01", date_to="2026-06-30",
                company=None):
        company = company or self.company
        ret = self.env["cssk.vat.return"].create({
            "company_id": company.id, "version_id": self.version.id,
            "date_from": date_from, "date_to": date_to,
            "period_type": "month",
            "statement_type_id": self.version.statement_type_ids[0].id,
        })
        ret.action_compute_lines()
        return ret

    def _submit(self, ret):
        ret.action_export_xml()
        ret.action_submit()
        return ret

    def _bill(self, day, post=True):
        move = self.env["account.move"].create({
            "move_type": "in_invoice",
            "partner_id": self.partner_a.id,
            "invoice_date": day, "date": day, "taxable_supply_date": day,
            "invoice_line_ids": [(0, 0, {
                "name": "x", "quantity": 1, "price_unit": 100.0,
                "tax_ids": [(6, 0, self.tax_purchase_a.ids)],
            })],
        })
        if post:
            move.action_post()
        return move

    # ------------------------------------------------------------------
    def test_submitting_locks_the_period_and_says_so(self):
        ret = self._submit(self._return())
        self.assertEqual(self.company.tax_lock_date, date(2026, 6, 30))
        body = ret.message_ids[:1].body
        self.assertIn("Tax return lock date", body)
        self.assertIn("does not unlock", body)

    def test_a_filing_channel_locks_the_period_too(self):
        """The channel path (cssk.submission._sync_statement_filed) marks the
        return submitted through action_submit, so it locks the same way."""
        ret = self._return()
        ret.action_export_xml()
        action = ret.action_create_submission(channel="pfs_manual")
        sub = self.env["cssk.submission"].browse(action["res_id"])
        sub._mark_delivered(external_ref="POD-LOCK")
        self.assertEqual(ret.state, "submitted")
        self.assertEqual(self.company.tax_lock_date, date(2026, 6, 30))

    def test_the_lock_never_moves_backwards(self):
        self.company.tax_lock_date = "2026-08-31"
        ret = self._submit(self._return())
        self.assertEqual(self.company.tax_lock_date, date(2026, 8, 31))
        self.assertIn("left as it is", ret.message_ids[:1].body)

    def test_the_switch_turns_it_off(self):
        self.company.cssk_vat_submit_locks_tax = False
        self._submit(self._return())
        self.assertFalse(self.company.tax_lock_date)

    def test_the_switch_is_on_by_default(self):
        company = self.env["res.company"].create({"name": "Fresh lock co"})
        self.assertTrue(company.cssk_vat_submit_locks_tax)

    def test_only_the_return_s_own_company_is_locked(self):
        other = self.setup_other_company(name="Other lock co")["company"]
        other.tax_lock_date = False
        self._submit(self._return())
        self.assertEqual(self.company.tax_lock_date, date(2026, 6, 30))
        self.assertFalse(other.tax_lock_date)

    def test_reset_or_cancel_does_not_unlock(self):
        ret = self._submit(self._return())
        ret.action_reset_to_draft()
        self.assertEqual(self.company.tax_lock_date, date(2026, 6, 30))
        ret.state = "cancelled"
        self.assertEqual(self.company.tax_lock_date, date(2026, 6, 30))

    def test_an_additional_return_for_a_locked_period_computes_and_exports(self):
        """Every kind of return reads the period; none writes into it. The
        amendment computes, exports and submits under the lock, and its own
        submission locks the same date again without complaint."""
        bill = self._bill("2026-06-10")
        original = self._submit(self._return())
        self.assertEqual(self.company.tax_lock_date, date(2026, 6, 30))
        action = original.action_create_amendment()
        amendment = self.env["cssk.vat.return"].browse(action["res_id"])
        amendment.statement_type_id = self.version.statement_type_ids[1]
        amendment.action_compute_lines()
        self.assertEqual(amendment.state, "preview")
        self.assertIn(bill, self.env["account.move"].browse(
            amendment._cssk_period_move_ids(
                self.company, amendment.date_from, amendment.date_to)))
        amendment.action_export_xml()
        amendment.action_submit()
        self.assertEqual(amendment.state, "submitted")
        self.assertEqual(self.company.tax_lock_date, date(2026, 6, 30))

    def test_a_draft_bill_in_the_locked_period_lands_after_the_lock(self):
        """Odoo 19 posts a bill dated in a locked tax period on the first
        open day instead; its taxable supply date stays. With the default
        claim basis the deduction follows the accounting date, so it is in
        the open period; with 'Taxable supply date' (52a1e5c3c, for books
        locked early) it belongs to the filed period, which then needs an
        additional return — the lock does not hide it."""
        draft = self._bill("2026-06-15", post=False)
        self._submit(self._return())
        draft.action_post()
        self.assertGreater(draft.date, date(2026, 6, 30))
        self.assertEqual(draft.taxable_supply_date, date(2026, 6, 15))
        june = self.env["cssk.vat.return"].new({
            "company_id": self.company.id,
            "date_from": "2026-06-01", "date_to": "2026-06-30"})
        ids = june._cssk_period_move_ids(
            self.company, date(2026, 6, 1), date(2026, 6, 30))
        self.assertNotIn(draft.id, ids)
        self.company.cssk_vat_claim_period_basis = "tax_point"
        ids = june._cssk_period_move_ids(
            self.company, date(2026, 6, 1), date(2026, 6, 30))
        self.assertIn(draft.id, ids)

    def test_the_vat_closing_of_a_submitted_return_still_posts(self):
        """The closing entry clears 343 into the settlement account. Its
        lines carry no tax, so the tax lock does not move or refuse it."""
        self._bill("2026-06-10")
        # The fixture's one-row form computes no tax, so let the closing book
        # the whole 343 balance as "rounding": what is under test is the
        # lock, not the agreement between ledger and return.
        self.version.write({"own_tax_line_code": "r01",
                            "excess_line_code": "r01"})
        self.company.l10n_cssk_vat_closing_tolerance = 1000.0
        ret = self._submit(self._return())
        ret.action_cssk_vat_closing()
        move = ret.l10n_cssk_closing_move_ids
        move.action_post()
        self.assertEqual(move.state, "posted")
        self.assertEqual(move.date, date(2026, 6, 30))

    def test_a_later_edit_is_refused_until_an_exception_is_granted(self):
        bill = self._bill("2026-06-10")
        ret = self._submit(self._return())
        with self.assertRaises(UserError):
            bill.button_draft()
        wizard = Form(self.env["cssk.vat.lock.exception.wizard"].with_context(
            default_return_id=ret.id))
        wizard.reason = "Wrong VAT on a June bill"
        wizard.save().action_confirm()
        exception = self.env["account.lock_exception"].search(
            [("company_id", "=", self.company.id)], order="id desc", limit=1)
        self.assertEqual(exception.lock_date, date(2026, 5, 31))
        self.assertEqual(exception.reason, "Wrong VAT on a June bill")
        self.assertTrue(exception.end_datetime)
        self.company.invalidate_recordset()
        bill.button_draft()
        self.assertEqual(bill.state, "draft")
        # The company's own lock date is untouched: the exception is the
        # opening, and it expires.
        self.assertEqual(self.company.tax_lock_date, date(2026, 6, 30))

    def test_only_a_manager_grants_the_exception(self):
        ret = self._submit(self._return())
        clerk = self.env["res.users"].with_context(
            no_reset_password=True).create({
                "name": "Lock clerk", "login": "cssk_lock_clerk",
                "company_id": self.company.id,
                "company_ids": [(6, 0, self.company.ids)],
                "group_ids": [(6, 0, [
                    self.env.ref("base.group_user").id,
                    self.env.ref("account.group_account_user").id])],
            })
        wizard = self.env["cssk.vat.lock.exception.wizard"].create({
            "return_id": ret.id, "reason": "x"})
        with self.assertRaises(UserError):
            wizard.with_user(clerk).action_confirm()

    # ------------------------------------------------------------------
    # a corrective return before the filing deadline
    # ------------------------------------------------------------------
    def _corrective(self):
        original = self._submit(self._return())
        action = original.action_create_amendment()
        corrective = self.env["cssk.vat.return"].browse(action["res_id"])
        corrective.statement_type_id = self.version.statement_type_ids.filtered(
            lambda t: t.fa_xml_value == "O")
        return corrective

    def test_the_filing_deadline_is_25_days_off_a_weekend(self):
        ret = self._return()
        # 30 June + 25 days is Saturday 25 July 2026: the Monday after.
        self.assertEqual(ret.cssk_filing_deadline, date(2026, 7, 27))

    def test_the_filing_deadline_moves_past_public_holidays(self):
        # 30 November + 25 days is Friday 25 December 2026, a day of rest,
        # and the weekend follows: Monday 28 December (§ 27 ods. 4 DP).
        ret = self._return("2026-11-01", "2026-11-30")
        self.assertEqual(ret.cssk_filing_deadline, date(2026, 12, 28))
        # 2025: Thursday 25 December, Friday 26, the weekend: Monday 29.
        ret = self._return("2025-11-01", "2025-11-30")
        self.assertEqual(ret.cssk_filing_deadline, date(2025, 12, 29))
        # An ordinary weekday stays where it is: 31 August + 25 days is
        # Friday 25 September 2026.
        ret = self._return("2026-08-01", "2026-08-31")
        self.assertEqual(ret.cssk_filing_deadline, date(2026, 9, 25))

    def test_a_corrective_return_is_in_time_until_the_moved_deadline(self):
        original = self._submit(self._return("2026-11-01", "2026-11-30"))
        corrective = self.env["cssk.vat.return"].browse(
            original.action_create_amendment()["res_id"])
        corrective.statement_type_id = self.version.statement_type_ids.filtered(
            lambda t: t.fa_xml_value == "O")
        for today, in_time in [("2026-12-25", True), ("2026-12-28", True),
                               ("2026-12-29", False)]:
            with freeze_time(today):
                corrective.invalidate_recordset(
                    ["cssk_corrective_needs_exception"])
                self.assertEqual(
                    corrective.cssk_corrective_needs_exception, in_time, today)

    def test_a_corrective_return_in_time_offers_the_exception(self):
        corrective = self._corrective()
        with freeze_time("2026-07-20"):
            corrective.invalidate_recordset(["cssk_corrective_needs_exception"])
            self.assertTrue(corrective.cssk_corrective_needs_exception)
            # and the wizard opens the period it names
            wizard = self.env["cssk.vat.lock.exception.wizard"].create({
                "return_id": corrective.id, "reason": "opravné"})
            wizard.action_confirm()
        exception = self.env["account.lock_exception"].search(
            [("company_id", "=", self.company.id)], order="id desc", limit=1)
        self.assertEqual(exception.lock_date, date(2026, 5, 31))

    def test_after_the_deadline_it_does_not(self):
        corrective = self._corrective()
        with freeze_time("2026-07-28"):
            corrective.invalidate_recordset(["cssk_corrective_needs_exception"])
            self.assertFalse(corrective.cssk_corrective_needs_exception)

    def test_an_additional_return_does_not(self):
        corrective = self._corrective()
        corrective.statement_type_id = self.version.statement_type_ids.filtered(
            lambda t: t.fa_xml_value == "D")
        with freeze_time("2026-07-20"):
            corrective.invalidate_recordset(["cssk_corrective_needs_exception"])
            self.assertFalse(corrective.cssk_corrective_needs_exception)

    def test_a_branch_locked_by_its_parent_gets_the_exception_on_the_parent(self):
        """Core reads the lock of every company up the chain, and counts an
        exception only on the company whose lock it lowers."""
        branch = self.env["res.company"].create({
            "name": "Lock branch", "parent_id": self.company.id})
        self.company.tax_lock_date = "2026-06-30"
        ret = self.env["cssk.vat.return"].create({
            "company_id": branch.id, "version_id": self.version.id,
            "date_from": "2026-06-01", "date_to": "2026-06-30",
            "period_type": "month",
            "statement_type_id": self.version.statement_type_ids[0].id,
        })
        self.assertFalse(branch.tax_lock_date)
        self.assertEqual(ret._cssk_effective_tax_lock(), date(2026, 6, 30))
        self.env["cssk.vat.lock.exception.wizard"].create({
            "return_id": ret.id, "reason": "branch"}).action_confirm()
        exception = self.env["account.lock_exception"].search(
            [("reason", "=", "branch")])
        self.assertEqual(exception.company_id, self.company)

    # ------------------------------------------------------------------
    # the return's own switch, and undoing its lock
    # ------------------------------------------------------------------
    def _unlock(self, ret, user=None, reason="wrong period filed"):
        wizard = self.env["cssk.vat.unlock.wizard"].create(
            {"return_id": ret.id, "reason": reason})
        if user:
            wizard = wizard.with_user(user)
        return wizard.action_confirm()

    def test_the_return_s_switch_defaults_from_the_company(self):
        self.assertTrue(self._return().cssk_lock_on_submit)
        self.company.cssk_vat_submit_locks_tax = False
        self.assertFalse(self._return(date_from="2026-07-01",
                                      date_to="2026-07-31").cssk_lock_on_submit)

    def test_an_opted_out_return_does_not_lock_and_says_so(self):
        ret = self._return()
        ret.cssk_lock_on_submit = False
        self._submit(ret)
        self.assertFalse(self.company.tax_lock_date)
        self.assertFalse(self.company.cssk_tax_lock_return_id)
        body = ret.message_ids.filtered(
            lambda m: "deliberately not locked" in (m.body or ""))[:1].body
        self.assertTrue(body)
        self.assertIn(self.env.user.display_name, body)

    def test_the_switch_is_fixed_once_submitted(self):
        ret = self._submit(self._return())
        with self.assertRaises(UserError):
            ret.cssk_lock_on_submit = False
        self.assertTrue(ret.cssk_lock_on_submit)

    def test_unlock_moves_back_to_the_previous_return(self):
        may = self._submit(self._return("2026-05-01", "2026-05-31"))
        june = self._submit(self._return())
        self.assertEqual(self.company.cssk_tax_lock_return_id, june)
        self.assertFalse(may.cssk_can_unlock)
        self.assertTrue(june.cssk_can_unlock)
        self._unlock(june)
        self.assertEqual(self.company.tax_lock_date, date(2026, 5, 31))
        self.assertEqual(self.company.cssk_tax_lock_return_id, may)
        body = june.message_ids[:1].body
        self.assertIn("wrong period filed", body)
        self.assertIn("31.05.2026", body.replace("05/31/2026", "31.05.2026"))
        june.invalidate_recordset()
        may.invalidate_recordset()
        self.assertFalse(june.cssk_can_unlock)
        self.assertTrue(may.cssk_can_unlock)

    def test_unlock_skips_a_previous_return_that_did_not_lock(self):
        may = self._return("2026-05-01", "2026-05-31")
        may.cssk_lock_on_submit = False
        self._submit(may)
        june = self._submit(self._return())
        self._unlock(june)
        self.assertFalse(self.company.tax_lock_date)

    def test_unlock_clears_the_lock_without_a_previous_return(self):
        june = self._submit(self._return())
        self._unlock(june)
        self.assertFalse(self.company.tax_lock_date)
        self.assertFalse(self.company.cssk_tax_lock_return_id)

    def test_the_button_goes_once_a_later_return_holds_the_lock(self):
        june = self._submit(self._return())
        self.assertTrue(june.cssk_can_unlock)
        july = self._submit(self._return("2026-07-01", "2026-07-31"))
        june.invalidate_recordset()
        self.assertFalse(june.cssk_can_unlock)
        self.assertTrue(july.cssk_can_unlock)
        with self.assertRaises(UserError):
            self._unlock(june)
        self.assertEqual(self.company.tax_lock_date, date(2026, 7, 31))

    def test_a_lock_set_by_hand_is_not_the_return_s(self):
        june = self._submit(self._return())
        self.company.write({"tax_lock_date": "2026-06-30",
                            "cssk_tax_lock_return_id": False})
        june.invalidate_recordset()
        self.assertFalse(june.cssk_can_unlock)

    def test_only_a_manager_unlocks(self):
        june = self._submit(self._return())
        clerk = self.env["res.users"].with_context(
            no_reset_password=True).create({
                "name": "Unlock clerk", "login": "cssk_unlock_clerk",
                "company_id": self.company.id,
                "company_ids": [(6, 0, self.company.ids)],
                "group_ids": [(6, 0, [
                    self.env.ref("base.group_user").id,
                    self.env.ref("account.group_account_user").id])],
            })
        with self.assertRaises(UserError):
            self._unlock(june, user=clerk)
        self.assertEqual(self.company.tax_lock_date, date(2026, 6, 30))

    def test_unlock_touches_only_the_return_s_company(self):
        other = self.setup_other_company(name="Other unlock co")["company"]
        other.tax_lock_date = "2026-06-30"
        june = self._submit(self._return())
        self._unlock(june)
        self.assertFalse(self.company.tax_lock_date)
        self.assertEqual(other.tax_lock_date, date(2026, 6, 30))

    def test_a_branch_return_unlocks_its_own_lock_not_the_parent_s(self):
        branch = self.env["res.company"].create({
            "name": "Unlock branch", "parent_id": self.company.id})
        self.company.tax_lock_date = "2026-08-31"
        ret = self.env["cssk.vat.return"].create({
            "company_id": branch.id, "version_id": self.version.id,
            "date_from": "2026-06-01", "date_to": "2026-06-30",
            "period_type": "month",
            "statement_type_id": self.version.statement_type_ids[0].id,
        })
        # The branch has no fiscal country of its own in this fixture, so
        # the export's period check refuses it; the lock is what is tested.
        ret.write({"state": "submitted"})
        ret._cssk_lock_tax_period()
        self.assertEqual(branch.tax_lock_date, date(2026, 6, 30))
        self.assertTrue(ret.cssk_can_unlock)
        self._unlock(ret)
        self.assertFalse(branch.tax_lock_date)
        self.assertEqual(self.company.tax_lock_date, date(2026, 8, 31))

    def test_a_corrective_return_of_the_same_period_takes_the_lock_over(self):
        """The latest submission holds the lock, and unlocking steps back one
        submission at a time: the corrective one hands it to the original of
        the same period, which hands it to the month before."""
        may = self._submit(self._return("2026-05-01", "2026-05-31"))
        june = self._submit(self._return())
        action = june.action_create_amendment()
        fix = self.env["cssk.vat.return"].browse(action["res_id"])
        fix.statement_type_id = self.version.statement_type_ids.filtered(
            lambda t: t.fa_xml_value == "O")
        fix.action_compute_lines()
        self._submit(fix)
        self.assertEqual(self.company.cssk_tax_lock_return_id, fix)
        june.invalidate_recordset()
        self.assertFalse(june.cssk_can_unlock)
        self._unlock(fix)
        self.assertEqual(self.company.tax_lock_date, date(2026, 6, 30))
        self.assertEqual(self.company.cssk_tax_lock_return_id, june)
        self._unlock(june)
        self.assertEqual(self.company.tax_lock_date, date(2026, 5, 31))
        self.assertEqual(self.company.cssk_tax_lock_return_id, may)
