# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""SUPPLY_DATE_MISMATCH. Assertions match severities and facts, never the
English text, so the suite passes with sk_SK or cs_CZ loaded."""

from datetime import date

from freezegun import freeze_time
from psycopg2.errors import CheckViolation

from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import DAY, GuardrailsCase

CODE = "SUPPLY_DATE_MISMATCH"
SEP28 = date(2026, 9, 28)


@tagged("post_install", "-at_install")
class TestSupplyDateRule(GuardrailsCase):

    def _invoice(self, ctx, move_type="out_invoice", day=DAY, **vals):
        tax = ctx["vat"] if move_type.startswith("out_") else ctx["vat_purchase"]
        return self._move(ctx, ctx["home_business"], [(ctx["goods"], tax)],
                          move_type=move_type, day=day, **vals)

    def _severity(self, ctx, move):
        """The finding's severity on the document itself, or None."""
        found = self._fired_on(CODE, ctx, move, records=move)
        self.assertLessEqual(len(found), 1)
        return found[0]["severity"] if found else None

    def _empty(self, ctx, move):
        """No supply date, as 19.0's l10n_sk leaves it; raw, because l10n_cz
        refills the field."""
        move.flush_recordset()
        self.env.cr.execute("UPDATE account_move SET taxable_supply_date = NULL "
                            "WHERE id = %s", (move.id,))
        move.invalidate_recordset()
        return move

    def test_dates_that_agree(self):
        for ctx in self.countries():
            for vals in ({}, {"delivery_date": DAY},
                         {"taxable_supply_date": date(2026, 10, 2)}):
                self.assertIsNone(
                    self._severity(ctx, self._invoice(ctx, **vals)),
                    (ctx["code"], vals))

    def test_supply_in_a_later_month(self):
        """The Czech default: a backdated invoice with today's DUZP."""
        for ctx in self.countries():
            move = self._invoice(ctx, taxable_supply_date=date(2026, 11, 3))
            self.assertEqual(self._severity(ctx, move), "warning", ctx["code"])
            # Reported in the period the VAT goes to.
            self.assertFires(CODE, ctx, move, date_from=date(2026, 11, 1),
                             date_to=date(2026, 11, 30))
            self.assertSilent(CODE, ctx, move)

    def test_supply_in_an_earlier_month(self):
        for ctx in self.countries():
            for day, vals, expected in (
                (DAY, {}, "info"),
                (DAY, {"delivery_date": SEP28}, None),
                (date(2026, 10, 16), {}, "warning"),
            ):
                move = self._invoice(ctx, day=day, taxable_supply_date=SEP28,
                                     **vals)
                self.assertEqual(self._severity(ctx, move), expected,
                                 (ctx["code"], day, vals))

    def test_delivery_date(self):
        for ctx in self.countries():
            for delivered, expected in ((SEP28, "warning"),
                                        (date(2026, 10, 9), "info")):
                move = self._invoice(ctx, delivery_date=delivered)
                self.assertEqual(self._severity(ctx, move), expected,
                                 (ctx["code"], delivered))

    def test_draft_without_a_date_is_judged_by_its_invoice_date(self):
        for ctx in self.countries():
            move = self._empty(ctx, self._invoice(
                ctx, post=False, delivery_date=SEP28))
            self.assertEqual(self._severity(ctx, move), "warning", ctx["code"])
            move = self._empty(ctx, self._invoice(ctx, post=False))
            self.assertIsNone(self._severity(ctx, move), ctx["code"])

    def test_missing_date_and_another_accounting_month(self):
        for ctx in self.countries():
            move = self._empty(ctx, self._invoice(ctx))
            self.assertIsNone(self._severity(ctx, move), ctx["code"])
            self.env.cr.execute(
                "UPDATE account_move SET date = '2026-11-02' WHERE id = %s",
                (move.id,))
            move.invalidate_recordset()
            self.assertEqual(self._severity(ctx, move), "warning", ctx["code"])

    def test_left_alone(self):
        for ctx in self.countries():
            bill = self._invoice(ctx, "in_invoice", ref="B1",
                                 taxable_supply_date=SEP28)
            self.assertIsNone(self._severity(ctx, bill), ctx["code"])
            refund = self._invoice(ctx, "out_refund", delivery_date=SEP28)
            self.assertIsNone(self._severity(ctx, refund), ctx["code"])

    def test_declared_period_answers_the_question(self):
        if "cssk_vat_deduction_date" not in self.env["account.move"]._fields:
            self.skipTest("l10n_cssk_core is not installed")
        for ctx in self.countries():
            move = self._invoice(ctx, taxable_supply_date=date(2026, 11, 3))
            move.cssk_vat_deduction_date = DAY
            self.assertIsNone(self._severity(ctx, move), ctx["code"])

    def test_correcting_the_date_resolves_the_finding(self):
        ctx = self.ctx["SK"]
        move = self._invoice(ctx, delivery_date=date(2026, 10, 9))
        run = self.engine.with_company(ctx["company"]).run_sweep
        period = (ctx["company"], date(2026, 10, 1), date(2026, 10, 31))
        run(*period, rules=self._rule(CODE))
        finding = self.env["cssk.guardrail.finding"].search([
            ("rule_id.code", "=", CODE), ("res_id", "=", move.id)])
        self.assertEqual(finding.state, "open")
        move.button_draft()
        move.taxable_supply_date = date(2026, 10, 9)
        move.action_post()
        run(*period, rules=self._rule(CODE))
        self.assertEqual(finding.state, "resolved")

    # --- the first days of a month -------------------------------------
    def test_first_days_of_the_month(self):
        for ctx in self.countries():
            self.assertEqual(
                ctx["company"].cssk_guardrails_supply_early_days, 5)
            for day, expected in ((5, "warning"), (6, None)):
                move = self._invoice(ctx, day=date(2026, 10, day))
                self.assertEqual(self._severity(ctx, move), expected,
                                 (ctx["code"], day))
            ctx["company"].cssk_guardrails_supply_early_days = 10
            self.assertEqual(self._severity(ctx, move), "warning", ctx["code"])
            ctx["company"].cssk_guardrails_supply_early_days = 0
            early = self._invoice(ctx, day=date(2026, 10, 1))
            self.assertIsNone(self._severity(ctx, early), ctx["code"])

    def test_first_days_when_the_date_was_considered(self):
        day = date(2026, 10, 3)
        for ctx in self.countries():
            for vals, expected in (
                ({"taxable_supply_date": date(2026, 10, 2)}, None),
                ({"delivery_date": day}, None),
                ({"taxable_supply_date": date(2026, 9, 30)}, "info"),
            ):
                move = self._invoice(ctx, day=day, **vals)
                self.assertEqual(self._severity(ctx, move), expected,
                                 (ctx["code"], vals))
            for move_type in ("out_refund", "in_invoice"):
                move = self._invoice(ctx, move_type, day=day, ref="B2")
                self.assertIsNone(self._severity(ctx, move), move_type)

    def test_first_days_czech_creation_day(self):
        """l10n_cz fills in the day of creation: nobody chose it."""
        for ctx, expected in ((self.ctx["CZ"], "warning"),
                              (self.ctx["SK"], None)):
            move = self._invoice(ctx, day=date(2026, 10, 4), post=False,
                                 taxable_supply_date=date(2026, 10, 2))
            move.flush_recordset()
            self.env.cr.execute(
                "UPDATE account_move SET create_date = '2026-10-02 09:00' "
                "WHERE id = %s", (move.id,))
            move.invalidate_recordset()
            self.assertEqual(self._severity(ctx, move), expected, ctx["code"])

    def test_first_days_draft_without_an_invoice_date(self):
        for ctx in self.countries():
            move = self._empty(ctx, self._invoice(
                ctx, day=False, post=False, date=DAY))
            with freeze_time("2026-11-03"):
                self.assertEqual(self._severity(ctx, move), "warning")
            with freeze_time("2026-11-20"):
                self.assertIsNone(self._severity(ctx, move), ctx["code"])

    def test_first_days_once_sent_is_information(self):
        for ctx in self.countries():
            move = self._invoice(ctx, day=date(2026, 10, 2))
            move.is_move_sent = True
            self.assertEqual(self._severity(ctx, move), "info", ctx["code"])

    def test_days_out_of_range(self):
        for days in (-1, 32):
            with self.assertRaises(CheckViolation), \
                    mute_logger("odoo.sql_db"), self.env.cr.savepoint():
                self.ctx["SK"]["company"].cssk_guardrails_supply_early_days = days
                self.env.flush_all()

    # --- on the document ------------------------------------------------
    def test_banner_dismissal_survives_posting(self):
        ctx = self.ctx["SK"]
        ctx["company"].cssk_guardrails_banner = True
        move = self._invoice(ctx, day=date(2026, 10, 2), post=False,
                             taxable_supply_date=False)
        self.assertIn(CODE, str(move.cssk_guardrail_banner))
        finding = self.env["cssk.guardrail.finding"].search([
            ("rule_id.code", "=", CODE), ("res_id", "=", move.id)])
        self.env["cssk.guardrail.dismiss"].create({
            "finding_ids": [(6, 0, finding.ids)],
            "reason": "supplied on the invoice date",
        }).action_dismiss()
        self.assertEqual(finding.state, "dismissed")
        move.action_post()
        move.invalidate_recordset()
        self.assertEqual(finding.state, "dismissed")
        self.assertNotIn(CODE, str(move.cssk_guardrail_banner))

    def test_stored_finding_follows_the_document(self):
        """Delivery date, sending and the declared VAT period change the
        verdict, so the stored finding must not wait for the next sweep."""
        for ctx in self.countries():
            ctx["company"].cssk_guardrails_banner = True
            for vals, expected in (
                ({"delivery_date": date(2026, 10, 2)}, ("resolved", "warning")),
                ({"is_move_sent": True}, ("open", "info")),
                ({"cssk_vat_deduction_date": date(2026, 10, 2)},
                 ("resolved", "warning")),
            ):
                if not vals.keys() <= self.env["account.move"]._fields.keys():
                    continue
                move = self._invoice(ctx, day=date(2026, 10, 2),
                                     taxable_supply_date=date(2026, 10, 2))
                finding = self.env["cssk.guardrail.finding"].search([
                    ("rule_id.code", "=", CODE), ("res_id", "=", move.id),
                    ("res_model", "=", "account.move")])
                self.assertEqual((finding.state, finding.severity),
                                 ("open", "warning"), (ctx["code"], vals))
                move.write(vals)
                self.assertEqual((finding.state, finding.severity), expected,
                                 (ctx["code"], vals))

    def test_metadata(self):
        rule = self._rule(CODE)
        self.assertTrue(rule.banner)
        self.assertEqual(rule._filing_keys(), {"vat_return", "control_statement"})
