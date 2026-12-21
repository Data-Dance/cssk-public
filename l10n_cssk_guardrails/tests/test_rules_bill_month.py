# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""BILL_SUPPLY_OTHER_MONTH. Assertions match severities, never the English
text, so the suite passes with sk_SK or cs_CZ loaded."""

from datetime import date
from unittest.mock import patch

from odoo.tests import tagged

from .common import DAY, GuardrailsCase

CODE = "BILL_SUPPLY_OTHER_MONTH"
SEP28 = date(2026, 9, 28)
SEP30 = date(2026, 9, 30)


@tagged("post_install", "-at_install")
class TestBillMonthRule(GuardrailsCase):

    def _bill(self, ctx, move_type="in_invoice", supplied=SEP28, booked=DAY,
              post=True, **vals):
        """The accounting date is written last: a country module (l10n_cz)
        derives it from the supply date."""
        tax = ctx["vat"] if move_type.startswith("out_") else ctx["vat_purchase"]
        self.bills = getattr(self, "bills", 0) + 1
        move = self._move(ctx, ctx["home_business"], [(ctx["goods"], tax)],
                          move_type=move_type, post=False,
                          taxable_supply_date=supplied,
                          ref="BILL %s" % self.bills, **vals)
        if not supplied:
            # Raw, because l10n_cz refills the field.
            move.flush_recordset()
            self.env.cr.execute(
                "UPDATE account_move SET taxable_supply_date = NULL "
                "WHERE id = %s", (move.id,))
            move.invalidate_recordset()
        if booked:
            move.date = booked
        if post:
            move.action_post()
        if booked:
            self.assertEqual(move.date, booked)
        return move

    def _severity(self, ctx, move):
        found = self._fired_on(CODE, ctx, move, records=move)
        self.assertLessEqual(len(found), 1)
        return found[0]["severity"] if found else None

    def test_booked_in_a_later_month(self):
        for ctx in self.countries():
            for move_type in ("in_invoice", "in_refund"):
                for post in (False, True):
                    move = self._bill(ctx, move_type, post=post)
                    self.assertEqual(self._severity(ctx, move), "warning",
                                     (ctx["code"], move_type, post))

    def test_sweep_lists_it_in_the_month_it_is_booked(self):
        for ctx in self.countries():
            move = self._bill(ctx)
            self.assertFires(CODE, ctx, move)
            self.assertSilent(CODE, ctx, move, date_from=date(2026, 9, 1),
                              date_to=SEP30)

    def test_same_or_earlier_month(self):
        for ctx in self.countries():
            for supplied, booked in (
                (SEP28, SEP30),
                (date(2026, 10, 1), date(2026, 10, 31)),
                (date(2026, 11, 2), DAY),
            ):
                move = self._bill(ctx, supplied=supplied, booked=booked)
                self.assertIsNone(self._severity(ctx, move),
                                  (ctx["code"], supplied, booked))

    def test_december_booked_in_january(self):
        """An earlier month by the year, not by the month's number."""
        for ctx in self.countries():
            move = self._bill(ctx, supplied=date(2025, 12, 31),
                              booked=date(2026, 1, 5), day=date(2026, 1, 5))
            self.assertEqual(self._severity(ctx, move), "warning", ctx["code"])

    def test_without_a_supply_date_the_bill_date_counts(self):
        for ctx in self.countries():
            for day, expected in ((SEP28, "warning"), (DAY, None)):
                move = self._bill(ctx, supplied=False, day=day)
                self.assertEqual(self._severity(ctx, move), expected,
                                 (ctx["code"], day))

    def test_draft_without_any_date(self):
        for ctx in self.countries():
            move = self._bill(ctx, supplied=False, day=False,
                              booked=False, post=False, date=DAY)
            self.assertIsNone(self._severity(ctx, move), ctx["code"])

    def test_locked_month_is_information(self):
        for field in ("purchase_lock_date", "tax_lock_date"):
            for ctx in self.countries():
                with self.subTest(field=field, country=ctx["code"]):
                    move = self._bill(ctx)
                    # Part of the month locked: its last day is still open.
                    ctx["company"][field] = SEP28
                    self.assertEqual(self._severity(ctx, move), "warning")
                    ctx["company"][field] = SEP30
                    self.assertEqual(self._severity(ctx, move), "info")
                    ctx["company"][field] = False

    def test_sale_lock_does_not_concern_a_bill(self):
        ctx = self.ctx["SK"]
        move = self._bill(ctx)
        ctx["company"].sale_lock_date = SEP30
        self.assertEqual(self._severity(ctx, move), "warning")

    def test_customer_invoices_left_alone(self):
        for ctx in self.countries():
            for move_type in ("out_invoice", "out_refund"):
                move = self._bill(ctx, move_type)
                self.assertIsNone(self._severity(ctx, move), move_type)

    def test_service_period_on_every_line(self):
        """The fields come from modules this one does not depend on, so a
        field every line has stands in for them."""
        ctx = self.ctx["SK"]
        move = self._bill(ctx, post=False)
        with patch("odoo.addons.l10n_cssk_guardrails.models."
                   "cssk_guardrail_rules_bill_month.SERVICE_PERIOD_FIELDS",
                   ("no_such_field", "discount")):
            self.assertEqual(self._severity(ctx, move), "warning")
            move.invoice_line_ids.discount = 10
            self.assertIsNone(self._severity(ctx, move))
            move.invoice_line_ids[0].copy({"move_id": move.id, "discount": 0})
            self.assertEqual(self._severity(ctx, move), "warning")

    def test_vat_period_kept_in_the_supply_date(self):
        """The company puts the VAT period of a bill in the taxable supply
        date; the supply itself is in the delivery date."""
        company = self.ctx["SK"]["company"]
        if "cssk_vat_claim_period_basis" not in company._fields:
            self.skipTest("l10n_cssk_core is not installed")
        ctx = self.ctx["SK"]
        company.cssk_vat_claim_period_basis = "tax_point"
        move = self._bill(ctx, supplied=SEP28, delivery_date=DAY)
        self.assertIsNone(self._severity(ctx, move))
        move = self._bill(ctx, supplied=DAY, delivery_date=SEP28)
        self.assertEqual(self._severity(ctx, move), "warning")

    # --- on the document ------------------------------------------------
    def test_banner_follows_the_accounting_date(self):
        for ctx in self.countries():
            ctx["company"].cssk_guardrails_banner = True
            move = self._bill(ctx, post=False)
            self.assertIn(CODE, str(move.cssk_guardrail_banner))
            finding = self.env["cssk.guardrail.finding"].search([
                ("rule_id.code", "=", CODE), ("res_id", "=", move.id)])
            self.assertEqual(finding.state, "open")
            move.date = SEP30
            move.invalidate_recordset()
            self.assertEqual(finding.state, "resolved")
            self.assertNotIn(CODE, str(move.cssk_guardrail_banner))

    def test_dismissal_survives_posting_and_locking(self):
        ctx = self.ctx["SK"]
        ctx["company"].cssk_guardrails_banner = True
        move = self._bill(ctx, post=False)
        finding = self.env["cssk.guardrail.finding"].search([
            ("rule_id.code", "=", CODE), ("res_id", "=", move.id)])
        self.env["cssk.guardrail.dismiss"].create({
            "finding_ids": [(6, 0, finding.ids)], "reason": "small amount",
        }).action_dismiss()
        move.action_post()
        self.assertEqual(finding.state, "dismissed")
        ctx["company"].purchase_lock_date = SEP30
        self.engine.with_company(ctx["company"]).run_sweep(
            ctx["company"], date(2026, 10, 1), date(2026, 10, 31),
            rules=self._rule(CODE))
        self.assertEqual(finding.state, "dismissed")

    def test_metadata(self):
        rule = self._rule(CODE)
        self.assertTrue(rule.banner)
        self.assertFalse(rule._filing_keys())
