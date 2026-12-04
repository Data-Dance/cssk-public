# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import tagged

from odoo.addons.l10n_cssk_guardrails.tests.common import D1, D2, GuardrailsCase


@tagged("post_install", "-at_install")
class TestEcReadinessGuardrails(GuardrailsCase):
    """The statutory checks on the EC sales list's readiness panel."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.engine = cls.env["cssk.guardrail.engine"]
        for code, services in (("SK", "2"), ("CZ", "3")):
            ctx = cls.ctx[code]
            ctx["eu_goods"].cssk_ec_summary_code = "0"
            ctx["eu_services"].cssk_ec_summary_code = services
            ctx["zero_uncoded"] = cls._tax(ctx, "0% EU uncoded", 0.0, "sale",
                                           "consu")

    def _statement(self, ctx, **vals):
        return self.env["cssk.ec.summary.statement"].new(dict({
            "company_id": ctx["company"].id, "date_from": D1, "date_to": D2,
            "period_type": "month"}, **vals))

    def _items(self, statement):
        return {i["key"]: i for i in statement._cssk_readiness_issues()
                if i["key"].startswith("guardrail_")}

    def test_findings_of_the_period_are_listed(self):
        for ctx in self.countries():
            left_out = self._move(ctx, self.partners["de_business"],
                                  [(ctx["goods"], ctx["zero_uncoded"])])
            no_vat_id = self._move(ctx, self.partners["de_consumer"],
                                   [(ctx["goods"], ctx["eu_goods"])])
            self._move(ctx, self.partners["gr_badprefix"],
                       [(ctx["goods"], ctx["eu_goods"])])
            items = self._items(self._statement(ctx))
            self.assertEqual(items["guardrail_ec_not_in_statement"]["res_id"],
                             left_out.id, ctx["code"])
            self.assertIn(no_vat_id.display_name,
                          items["guardrail_sale_eu_goods_no_vat_id"]["message"])
            self.assertEqual(items["guardrail_partner_vat_prefix"]["res_id"],
                             self.partners["gr_badprefix"].id, ctx["code"])
            self.assertTrue(all(not i["blocking"] for i in items.values()))
            # Not this form's business: a missing self-assessment.
            self.assertNotIn("guardrail_purchase_eu_no_self_assessment",
                             items)

    def test_a_clean_period_lists_nothing(self):
        for ctx in self.countries():
            self._move(ctx, ctx["home_business"],
                       [(ctx["service"], ctx["vat"])])
            self.assertFalse(self._items(self._statement(ctx)), ctx["code"])

    def test_a_supplier_only_partner_is_not_listed(self):
        """The statement lists customers; a wrong VAT prefix on a partner
        the period only bought from does not concern it."""
        ctx = self.ctx["SK"]
        self._move(ctx, self.partners["gr_badprefix"],
                   [(ctx["service"], ctx["vat_purchase"])],
                   move_type="in_invoice")
        self.assertNotIn("guardrail_partner_vat_prefix",
                         self._items(self._statement(ctx)))

    def test_dismissal_and_switch_are_respected(self):
        ctx = self.ctx["SK"]
        move = self._move(ctx, self.partners["de_business"],
                          [(ctx["goods"], ctx["zero_uncoded"])])
        rule = self._rule("EC_NOT_IN_STATEMENT")
        key = "guardrail_ec_not_in_statement"
        self.assertIn(key, self._items(self._statement(ctx)))
        rule.with_company(ctx["company"]).enabled = False
        self.assertNotIn(key, self._items(self._statement(ctx)))
        rule.with_company(ctx["company"]).enabled = True
        self.engine.with_company(ctx["company"]).run_sweep(
            ctx["company"], D1, D2, rule)
        self.env["cssk.guardrail.finding"].search([
            ("rule_id", "=", rule.id), ("res_id", "=", move.id),
            ("res_model", "=", "account.move")])._dismiss(
                "Domestic exemption, rightly not listed.")
        self.assertNotIn(key, self._items(self._statement(ctx)))

    def test_the_panel_blocks_nothing_new(self):
        ctx = self.ctx["CZ"]
        self._move(ctx, self.partners["de_business"],
                   [(ctx["goods"], ctx["zero_uncoded"])])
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
                   [(ctx["goods"], ctx["zero_uncoded"])])
        self.assertFalse(self._items(self._statement(ctx, state="submitted")))
        self.assertTrue(self._items(self._statement(ctx, state="draft")))

    def test_message_in_slovak(self):
        self.env["res.lang"]._activate_lang("sk_SK")
        ctx = self.ctx["SK"]
        for _i in range(2):
            self._move(ctx, self.partners["de_business"],
                       [(ctx["goods"], ctx["zero_uncoded"])])
        item = self._items(self._statement(ctx).with_context(
            lang="sk_SK"))["guardrail_ec_not_in_statement"]
        self.assertIn("Zákonná kontrola", item["message"])
        self.assertIn("doklady v tomto období: 2", item["message"])
