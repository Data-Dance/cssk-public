# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import tagged

from odoo.addons.l10n_cssk_guardrails.tests.common import D1, D2, GuardrailsCase


@tagged("post_install", "-at_install")
class TestKvKhGuardrails(GuardrailsCase):
    """The statutory checks on the control statement's readiness panel
    (SK KV DPH, CZ KH)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.engine = cls.env["cssk.guardrail.engine"]

    def _statement(self, ctx, **vals):
        return self.env["cssk.control.statement"].new(dict({
            "company_id": ctx["company"].id, "date_from": D1, "date_to": D2,
            "period_type": "month"}, **vals))

    def _items(self, statement):
        return {i["key"]: i for i in statement._cssk_readiness_issues()
                if i["key"].startswith("guardrail_")}

    def test_findings_of_the_period_are_listed(self):
        for ctx in self.countries():
            eu_vat = self._move(ctx, self.partners["de_business"],
                                [(ctx["service"], ctx["vat"])])
            no_rc = self._move(ctx, self.partners["at_supplier"],
                               [(ctx["service"], None)],
                               move_type="in_invoice")
            self._move(ctx, self.partners["gr_badprefix"],
                       [(ctx["service"], ctx["vat"])],
                       move_type="in_invoice")
            items = self._items(self._statement(ctx))
            self.assertEqual(
                items["guardrail_sale_domestic_vat_eu"]["res_id"], eu_vat.id,
                ctx["code"])
            self.assertEqual(
                items["guardrail_purchase_eu_no_self_assessment"]["res_id"],
                no_rc.id, ctx["code"])
            self.assertEqual(
                items["guardrail_partner_vat_prefix"]["res_id"],
                self.partners["gr_badprefix"].id, ctx["code"])
            self.assertTrue(all(not i["blocking"] for i in items.values()))
            # The control statement does not select by tags.
            self.assertNotIn("guardrail_tax_no_tags", items)

    def test_a_clean_period_lists_nothing(self):
        for ctx in self.countries():
            self._move(ctx, ctx["home_business"],
                       [(ctx["service"], ctx["vat"])])
            self._move(ctx, ctx["home_business"],
                       [(ctx["service"], ctx["vat_purchase"])],
                       move_type="in_invoice")
            self.assertFalse(self._items(self._statement(ctx)), ctx["code"])

    def test_dismissal_and_switch_are_respected(self):
        ctx = self.ctx["CZ"]
        move = self._move(ctx, self.partners["at_supplier"],
                          [(ctx["service"], None)], move_type="in_invoice")
        rule = self._rule("PURCHASE_EU_NO_SELF_ASSESSMENT")
        key = "guardrail_purchase_eu_no_self_assessment"
        self.assertIn(key, self._items(self._statement(ctx)))
        rule.with_company(ctx["company"]).enabled = False
        self.assertNotIn(key, self._items(self._statement(ctx)))
        rule.with_company(ctx["company"]).enabled = True
        self.engine.with_company(ctx["company"]).run_sweep(
            ctx["company"], D1, D2, rule)
        self.env["cssk.guardrail.finding"].search([
            ("rule_id", "=", rule.id), ("res_id", "=", move.id),
            ("res_model", "=", "account.move")])._dismiss(
                "Hotel abroad, the supplier's own VAT.")
        self.assertNotIn(key, self._items(self._statement(ctx)))

    def test_the_panel_blocks_nothing_new(self):
        ctx = self.ctx["SK"]
        self._move(ctx, self.partners["de_business"],
                   [(ctx["service"], ctx["vat"])])
        statement = self._statement(ctx)
        with_checks = statement._cssk_readiness_issues()
        without = statement.with_context(
            cssk_readiness_no_guardrails=True)._cssk_readiness_issues()
        self.assertTrue(any(i["key"].startswith("guardrail_")
                            for i in with_checks))
        self.assertEqual(
            {i["key"] for i in with_checks if i["blocking"]},
            {i["key"] for i in without if i["blocking"]})
        self.assertEqual(statement.cssk_readiness_blocking,
                         any(i["blocking"] for i in without))

    def test_not_on_a_submitted_statement(self):
        ctx = self.ctx["SK"]
        self._move(ctx, self.partners["de_business"],
                   [(ctx["service"], ctx["vat"])])
        self.assertFalse(self._items(self._statement(ctx, state="submitted")))
        self.assertTrue(self._items(self._statement(ctx, state="preview")))

    def test_open_findings_of_the_period(self):
        ctx = self.ctx["SK"]
        moves = [self._move(ctx, self.partners["de_business"],
                            [(ctx["service"], ctx["vat"])])
                 for _i in range(2)]
        item = self._items(self._statement(ctx))[
            "guardrail_sale_domestic_vat_eu"]
        self.assertEqual(item["guardrail_count"], 2)
        # An unsaved statement has no URL to give; the method still works.
        self.assertFalse(item["url"])
        action = self._statement(ctx)._cssk_guardrail_open_findings()
        findings = self.env["cssk.guardrail.finding"].search(
            action["domain"])
        self.assertEqual(set(findings.filtered(
            lambda f: f.rule_id.code == "SALE_DOMESTIC_VAT_EU"
        ).mapped("res_id")), {m.id for m in moves})
        self.assertTrue(self.env.ref(
            "l10n_cssk_guardrails_kv_kh."
            "action_cssk_control_statement_guardrail_findings"))

    def test_message_in_czech(self):
        self.env["res.lang"]._activate_lang("cs_CZ")
        ctx = self.ctx["CZ"]
        self._move(ctx, self.partners["at_supplier"],
                   [(ctx["service"], None)], move_type="in_invoice")
        self._move(ctx, self.partners["at_supplier"],
                   [(ctx["service"], None)], move_type="in_invoice")
        item = self._items(self._statement(ctx).with_context(
            lang="cs_CZ"))["guardrail_purchase_eu_no_self_assessment"]
        self.assertIn("Zákonná kontrola", item["message"])
        self.assertIn("doklady v tomto období: 2", item["message"])
