# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from datetime import date

from odoo.exceptions import UserError
from odoo.tests import Form, tagged

from .common import D1, D2, GuardrailsCase


@tagged("post_install", "-at_install")
class TestFindings(GuardrailsCase):
    """Findings as records: sweep, dismissal, re-opening, resolution, the
    per-company switch, the kontroly shape and the banner."""

    def _sweep(self, ctx, codes=None, date_from=D1, date_to=D2):
        rules = self.Rule.search([("code", "in", codes)]) if codes else None
        company = ctx["company"]
        self.engine.with_company(company).run_sweep(company, date_from, date_to,
                                                    rules)
        return self.env["cssk.guardrail.finding"].search(
            [("company_id", "=", company.id)])

    def _finding(self, ctx, code, record):
        return self.env["cssk.guardrail.finding"].search([
            ("company_id", "=", ctx["company"].id), ("rule_code", "=", code),
            ("res_model", "=", record._name), ("res_id", "=", record.id)])

    def test_lifecycle(self):
        for ctx in self.countries():
            partner = self._partner("Prefix lifecycle %s" % ctx["code"], "AT",
                                    "HU12892312")
            self._move(ctx, partner, [(ctx["service"], ctx["eu_services"])])
            self._sweep(ctx, ["PARTNER_VAT_PREFIX"])
            finding = self._finding(ctx, "PARTNER_VAT_PREFIX", partner)
            self.assertEqual(finding.state, "open", ctx["code"])

            with self.assertRaises(UserError):
                finding._dismiss("  ")
            wizard = Form(self.env["cssk.guardrail.dismiss"].with_context(
                default_finding_ids=finding.ids))
            wizard.reason = "Hungarian branch, AT seat: confirmed by the customer."
            wizard.save().action_dismiss()
            self.assertEqual(finding.state, "dismissed")
            self.assertEqual(finding.dismissed_by, self.env.user)

            # Same data: stays dismissed.
            self._sweep(ctx, ["PARTNER_VAT_PREFIX"])
            self.assertEqual(finding.state, "dismissed")

            # Changed data: re-opens, and says why.
            self._set_vat(partner, "HU10597190")
            self._sweep(ctx, ["PARTNER_VAT_PREFIX"])
            self.assertEqual(finding.state, "open")
            # The reopen note carries the earlier reason (test data, so the
            # check holds in any interface language).
            self.assertIn("Hungarian branch, AT seat",
                          finding.message_ids[0].body)

            # Fixed: resolved. Broken again: open again, same record.
            partner.country_id = self._country("HU")
            self._sweep(ctx, ["PARTNER_VAT_PREFIX"])
            self.assertEqual(finding.state, "resolved")
            partner.country_id = self._country("AT")
            self._sweep(ctx, ["PARTNER_VAT_PREFIX"])
            self.assertEqual(finding.state, "open")
            self.assertEqual(len(self._finding(ctx, "PARTNER_VAT_PREFIX",
                                               partner)), 1)

    def test_outside_period_is_not_resolved(self):
        """A finding not seen in another period is asked about directly: it
        stays when it is still true, rather than looking fixed."""
        for ctx in self.countries():
            move = self._move(ctx, self.partners["de_business"],
                              [(ctx["service"], ctx["vat"])])
            self._sweep(ctx, ["SALE_DOMESTIC_VAT_EU"])
            finding = self._finding(ctx, "SALE_DOMESTIC_VAT_EU", move)
            self.assertEqual(finding.state, "open")
            self._sweep(ctx, ["SALE_DOMESTIC_VAT_EU"],
                        date_from=date(2026, 11, 1), date_to=date(2026, 11, 30))
            self.assertEqual(finding.state, "open", ctx["code"])
            # Fixed on the document: resolved by the next sweep, any period.
            move.button_draft()
            move.invoice_line_ids.tax_ids = ctx["eu_services"]
            move.action_post()
            self._sweep(ctx, ["SALE_DOMESTIC_VAT_EU"],
                        date_from=date(2026, 11, 1), date_to=date(2026, 11, 30))
            self.assertEqual(finding.state, "resolved", ctx["code"])

    def test_company_switch(self):
        sk, cz = self.ctx["SK"], self.ctx["CZ"]
        rule = self._rule("SALE_DOMESTIC_VAT_EU")
        for ctx in (sk, cz):
            self._move(ctx, self.partners["de_business"],
                       [(ctx["service"], ctx["vat"])])
        rule.with_company(sk["company"]).enabled = False
        self.assertIn(sk["company"], rule.disabled_company_ids)
        self.assertFalse(self._sweep(sk, ["SALE_DOMESTIC_VAT_EU"]))
        self.assertTrue(self._sweep(cz, ["SALE_DOMESTIC_VAT_EU"]))
        rule.with_company(sk["company"]).enabled = True
        self.assertTrue(self._sweep(sk, ["SALE_DOMESTIC_VAT_EU"]))

    def test_rule_not_applicable_outside_its_countries(self):
        rule = self._rule("SALE_DOMESTIC_VAT_EU")
        de = self._create_company(name="DE GmbH",
                                  country_id=self._country("DE").id)
        de.account_fiscal_country_id = self._country("DE")
        self.assertFalse(rule._enabled_for(de))
        self.assertTrue(rule._enabled_for(self.ctx["SK"]["company"]))

    def test_kontroly_shape(self):
        for ctx in self.countries():
            self._move(ctx, self.partners["de_business"],
                       [(ctx["service"], ctx["vat"])])
            out = self.engine.check_kontroly(["SALE_DOMESTIC_VAT_EU"],
                                             ctx["company"], D1, D2)
            self.assertTrue(out)
            self.assertEqual(set(out[0]), {"code", "severity", "desc", "detail"})
            self.assertEqual(out[0]["code"], "SALE_DOMESTIC_VAT_EU")

    def test_banner_off_by_default_then_on(self):
        rule = self._rule("SALE_DOMESTIC_VAT_EU")
        for ctx in self.countries():
            self.assertFalse(ctx["company"].cssk_guardrails_banner)
            move = self._move(ctx, self.partners["de_business"],
                              [(ctx["service"], ctx["vat"])])
            move.invalidate_recordset(["cssk_guardrail_banner"])
            self.assertFalse(move.cssk_guardrail_banner)
            ctx["company"].cssk_guardrails_banner = True
            rule.banner = True
            move.invalidate_recordset(["cssk_guardrail_banner"])
            # Matched on the partner's VAT ID in the detail, not on wording,
            # so the check holds in any interface language.
            self.assertIn(self.partners["de_business"].vat,
                          move.cssk_guardrail_banner)
            # Dismissed unchanged: the banner no longer shows it.
            self._sweep(ctx, ["SALE_DOMESTIC_VAT_EU"])
            self._finding(ctx, "SALE_DOMESTIC_VAT_EU", move)._dismiss(
                "Admission to a conference held here: place of supply here.")
            move.invalidate_recordset(["cssk_guardrail_banner"])
            self.assertFalse(move.cssk_guardrail_banner)
            rule.banner = False

    def test_every_rule_has_an_implementation_and_metadata(self):
        for rule in self.Rule.search([]):
            self.assertTrue(hasattr(self.engine, rule._method_name()), rule.code)
            self.assertTrue(rule.scope and rule.level and rule.name, rule.code)
            self.assertTrue(rule.guide_anchor, rule.code)
            if rule.banner:
                # Phase 2: only rules measured on real data qualify, and
                # only per-record warnings (test_banner.BANNER_RULES).
                self.assertEqual(rule.level, "warn", rule.code)
