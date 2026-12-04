# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""What a filing's readiness panel gets from the statutory checks
(``cssk_guardrail_filing.py``): the rules naming the filing, live, minus
dismissals, switched-off and out-of-validity rules, one advisory item per
rule. The filings themselves are tested in their bridges."""

from datetime import date
from unittest.mock import patch

from odoo.tests import tagged

from .common import D1, D2, GuardrailsCase

URL = "/odoo/some.filing/7/action-some.action"


@tagged("post_install", "-at_install")
class TestFilingReadiness(GuardrailsCase):

    def _items(self, ctx, key="vat_return", **kw):
        kw.setdefault("findings_url", URL)
        return {i["key"]: i for i in self.engine.with_context(
            lang="en_US").filing_readiness_items(
                key, ctx["company"], D1, D2, **kw)}

    def _domestic_vat_to_eu(self, ctx, count=1):
        return [self._move(ctx, self.partners["de_business"],
                           [(ctx["service"], ctx["vat"])])
                for _i in range(count)]

    def test_rules_follow_filing_keys(self):
        ctx = self.ctx["SK"]
        codes = {key: set(self.engine._filing_rules(
            key, ctx["company"], D1, D2).mapped("code"))
            for key in ("vat_return", "control_statement", "ec_summary")}
        self.assertLessEqual({"SALE_DOMESTIC_VAT_EU", "TAX_NO_TAGS",
                              "PURCHASE_EU_NO_SELF_ASSESSMENT"},
                             codes["vat_return"])
        self.assertNotIn("PARTNER_VIES", codes["vat_return"])
        self.assertNotIn("TAX_NO_TAGS", codes["control_statement"])
        self.assertIn("PARTNER_VIES", codes["ec_summary"])
        self.assertFalse(self.engine._filing_rules(
            "no_such_filing", ctx["company"], D1, D2))

    def test_one_item_per_rule_with_count(self):
        for ctx in self.countries():
            moves = self._domestic_vat_to_eu(ctx, 2)
            item = self._items(ctx)["guardrail_sale_domestic_vat_eu"]
            self.assertFalse(item["blocking"], ctx["code"])
            self.assertEqual(item["guardrail_count"], 2, ctx["code"])
            self.assertEqual(item["url"], URL)
            self.assertFalse(item["model"])
            for move in moves:
                self.assertIn(move.name, item["message"])
            self.assertIn("2 document(s)", item["message"])
            # Not listed on a filing the rule does not concern.
            self.assertNotIn("guardrail_sale_domestic_vat_eu",
                             self._items(ctx, "ec_summary"))

    def test_a_single_record_opens_the_record(self):
        ctx = self.ctx["SK"]
        move = self._domestic_vat_to_eu(ctx)[0]
        item = self._items(ctx)["guardrail_sale_domestic_vat_eu"]
        self.assertEqual((item["model"], item["res_id"]),
                         ("account.move", move.id))
        self.assertFalse(item["url"])
        self.assertIn(move.name, item["message"])

    def test_dismissed_finding_is_left_out(self):
        ctx = self.ctx["SK"]
        move = self._domestic_vat_to_eu(ctx)[0]
        rule = self._rule("SALE_DOMESTIC_VAT_EU")
        self.engine.with_company(ctx["company"]).run_sweep(
            ctx["company"], D1, D2, rule)
        finding = self.env["cssk.guardrail.finding"].search([
            ("rule_id", "=", rule.id), ("res_model", "=", "account.move"),
            ("res_id", "=", move.id)])
        finding._dismiss("Customer registered here, confirmed by phone.")
        self.assertNotIn("guardrail_sale_domestic_vat_eu", self._items(ctx))

    def test_rule_switched_off_for_the_company_is_left_out(self):
        sk, cz = self.ctx["SK"], self.ctx["CZ"]
        self._domestic_vat_to_eu(sk)
        self._domestic_vat_to_eu(cz)
        self._rule("SALE_DOMESTIC_VAT_EU").with_company(
            sk["company"]).enabled = False
        self.assertNotIn("guardrail_sale_domestic_vat_eu", self._items(sk))
        # Only for that company.
        self.assertIn("guardrail_sale_domestic_vat_eu", self._items(cz))

    def test_rule_not_valid_in_the_period_is_left_out(self):
        ctx = self.ctx["SK"]
        self._domestic_vat_to_eu(ctx)
        self._rule("SALE_DOMESTIC_VAT_EU").date_to = date(2025, 12, 31)
        self.assertNotIn("guardrail_sale_domestic_vat_eu", self._items(ctx))

    def test_record_the_filing_names_itself_is_not_repeated(self):
        ctx = self.ctx["SK"]
        move = self._domestic_vat_to_eu(ctx)[0]
        self.assertNotIn("guardrail_sale_domestic_vat_eu", self._items(
            ctx, known={("account.move", move.id)}))

    def test_partner_results_narrowed_to_the_given_partners(self):
        ctx = self.ctx["SK"]
        gr = self.partners["gr_badprefix"]
        self._move(ctx, gr, [(ctx["goods"], ctx["vat"])])
        self.assertIn("guardrail_partner_vat_prefix",
                      self._items(ctx, "ec_summary"))
        self.assertNotIn("guardrail_partner_vat_prefix", self._items(
            ctx, "ec_summary", partners=self.env["res.partner"]))

    def test_a_failing_rule_is_skipped_not_raised(self):
        ctx = self.ctx["SK"]
        self._domestic_vat_to_eu(ctx)
        Engine = self.env.registry["cssk.guardrail.engine"]
        with patch.object(Engine, "_rule_tax_no_tags",
                          side_effect=RuntimeError("boom"), create=True), \
                self.assertLogs("odoo.addons.l10n_cssk_guardrails.models."
                                "cssk_guardrail_filing", "ERROR"):
            items = self._items(ctx)
        self.assertIn("guardrail_sale_domestic_vat_eu", items)
        self.assertNotIn("guardrail_tax_no_tags", items)

    def test_open_findings_shows_what_the_panel_counts(self):
        ctx = self.ctx["SK"]
        moves = self._domestic_vat_to_eu(ctx, 2)
        # A finding of another period stays out of the list.
        other = self._move(ctx, self.partners["de_business"],
                           [(ctx["service"], ctx["vat"])],
                           day=date(2026, 9, 15))
        action = self.engine.open_filing_findings(
            "vat_return", ctx["company"], D1, D2)
        findings = self.env["cssk.guardrail.finding"].search(
            action["domain"])
        rule = self._rule("SALE_DOMESTIC_VAT_EU")
        mine = findings.filtered(lambda f: f.rule_id == rule)
        self.assertEqual(set(mine.mapped("res_id")), {m.id for m in moves})
        self.assertNotIn(other.id, mine.mapped("res_id"))
        self.assertTrue(all(f.state == "open" for f in findings))

    def test_item_carries_first_step(self):
        """The panel stays one line per rule: the first "What to check" step
        and how many more the finding shows."""
        ctx = self.ctx["SK"]
        self._domestic_vat_to_eu(ctx)
        item = self._items(ctx)["guardrail_sale_domestic_vat_eu"]
        steps = self._rule("SALE_DOMESTIC_VAT_EU").with_context(
            lang="en_US")._fix_steps()
        self.assertTrue(item["message"].endswith(
            " What to check: %s (and %d more on the finding)" % (
                steps[0], len(steps) - 1)), item["message"])
        self.assertNotIn(steps[1], item["message"])
