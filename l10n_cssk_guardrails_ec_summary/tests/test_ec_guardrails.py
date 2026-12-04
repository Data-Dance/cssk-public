# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import tagged

from odoo.addons.l10n_cssk_guardrails.tests.common import D1, D2, GuardrailsCase


@tagged("post_install", "-at_install")
class TestEcGuardrails(GuardrailsCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for code, services in (("SK", "2"), ("CZ", "3")):
            ctx = cls.ctx[code]
            ctx["eu_goods"].cssk_ec_summary_code = "0"
            ctx["eu_services"].cssk_ec_summary_code = services
            ctx["zero_uncoded"] = cls._tax(ctx, "0% EU uncoded", 0.0, "sale",
                                           "consu")

    def _statement(self, ctx):
        return self.env["cssk.ec.summary.statement"].new({
            "company_id": ctx["company"].id, "date_from": D1, "date_to": D2})

    # EC_NOT_IN_STATEMENT ----------------------------------------------
    def test_not_in_statement_fires_with_reason(self):
        # The reason's wording IS what is checked here, so read it in the
        # source language whatever the database's interface language is.
        self.engine = self.engine.with_context(lang="en_US")
        for ctx in self.countries():
            uncoded = self._move(ctx, self.partners["de_business"],
                                 [(ctx["goods"], ctx["zero_uncoded"])])
            vat = self._move(ctx, self.partners["de_business"],
                             [(ctx["service"], ctx["vat"])])
            notax = self._move(ctx, self.partners["de_business"],
                               [(ctx["service"], None)])
            for move, why in ((uncoded, "no EC sales list code"),
                              (vat, "VAT charged"), (notax, "no tax")):
                fired = self._fired_on("EC_NOT_IN_STATEMENT", ctx, move)
                self.assertTrue(fired, "%s %s" % (ctx["code"], why))
                self.assertIn(why, fired[0]["detail"])
            # And the statement form counts them.
            self.assertGreaterEqual(
                self._statement(ctx).cssk_guardrail_issue_count, 3)

    def test_not_in_statement_silent(self):
        for ctx in self.countries():
            coded = self._move(ctx, self.partners["de_business"],
                               [(ctx["goods"], ctx["eu_goods"])])
            consumer = self._move(ctx, self.partners["de_consumer"],
                                  [(ctx["service"], ctx["vat"])])
            stays = self._move(ctx, self.partners["de_business"],
                               [(ctx["goods"], ctx["vat"])],
                               partner_shipping_id=ctx["home_address"].id)
            domestic = self._move(ctx, ctx["home_business"],
                                  [(ctx["service"], ctx["vat"])])
            for move in (coded, consumer, stays, domestic):
                self.assertSilent("EC_NOT_IN_STATEMENT", ctx, move)

    # EC_ROW_WRONG -----------------------------------------------------
    def test_row_wrong_fires(self):
        for ctx in self.countries():
            novat = self._move(ctx, self.partners["de_consumer"],
                               [(ctx["goods"], ctx["eu_goods"])])
            home = self._move(ctx, ctx["home_business"],
                              [(ctx["goods"], ctx["eu_goods"])])
            nocountry = self._move(ctx, self.partners["pl_nocountry"],
                                   [(ctx["service"], ctx["eu_services"])])
            for move in (novat, home, nocountry):
                self.assertFires("EC_ROW_WRONG", ctx, move)

    def test_row_wrong_silent(self):
        for ctx in self.countries():
            right = self._move(ctx, self.partners["de_business"],
                               [(ctx["service"], ctx["eu_services"])])
            self.assertSilent("EC_ROW_WRONG", ctx, right)

    def test_button_runs_and_opens_findings(self):
        ctx = self.ctx["SK"]
        move = self._move(ctx, self.partners["de_business"],
                          [(ctx["goods"], ctx["zero_uncoded"])])
        action = self._statement(ctx).action_cssk_guardrail_issues()
        findings = self.env["cssk.guardrail.finding"].search(action["domain"])
        self.assertIn(move.id, findings.mapped("res_id"))
        self.assertEqual(set(findings.mapped("rule_code")) - {
            "EC_NOT_IN_STATEMENT", "EC_ROW_WRONG"}, set())

    # TAX_NO_TAGS, the supplies a return carries on no row ---------------
    def test_untagged_eu_service_is_expected_on_the_slovak_return_only(self):
        """A Slovak 0 % EU service is on no row of the DPH return, only on
        the súhrnný výkaz (code 2), so an untagged one is not a fault. A 0 %
        EU goods tax is (r13 / r14). The Czech return reports EU services
        on ř. 21, so there an untagged services tax still fires."""
        sk_installed = self.env["ir.module.module"].search_count(
            [("name", "=", "l10n_sk_ec_sales"), ("state", "=", "installed")])
        for ctx, code, silent in ((self.ctx["SK"], "2", bool(sk_installed)),
                                  (self.ctx["CZ"], "3", False)):
            services = self._tax(ctx, "0% EU S untagged", 0.0, "sale",
                                 "service", invoice_tags=False,
                                 refund_tags=False,
                                 cssk_ec_summary_code=code)
            goods = self._tax(ctx, "0% EU G untagged", 0.0, "sale", "consu",
                              invoice_tags=False, refund_tags=False,
                              cssk_ec_summary_code="0")
            self._move(ctx, self.partners["de_business"],
                       [(ctx["service"], services), (ctx["goods"], goods)])
            if silent:
                self.assertSilent("TAX_NO_TAGS", ctx, services)
            else:
                self.assertFires("TAX_NO_TAGS", ctx, services)
            self.assertFires("TAX_NO_TAGS", ctx, goods)
            self.assertEqual(services._cssk_on_no_vat_return_row(), silent,
                             ctx["code"])
