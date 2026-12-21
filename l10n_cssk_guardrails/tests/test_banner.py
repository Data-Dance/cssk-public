# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Phase 2: the document banner, its re-evaluation on save and post, and
dismissal from the banner. Assertions match rule codes and data, never the
English text, so the suite passes with sk_SK or cs_CZ loaded."""

from unittest.mock import patch

from lxml import html

from odoo.exceptions import ValidationError
from odoo.tests import Form, tagged

from .common import GuardrailsCase

#: The rules qualified for the banner, by the measurement in
#: data/cssk_guardrail_rule_data.xml. A rule joins this set deliberately.
BANNER_RULES = {"PARTNER_VIES", "SALE_DOMESTIC_VAT_EU", "PARTNER_VAT_PREFIX",
                "PARTNER_EU_NO_COUNTRY", "INVOICE_NO_RECEIVABLE", "LINE_NO_TAX",
                "LINE_TAX_OVERRIDDEN", "BILL_VAT_FROM_NON_PAYER",
                "BILL_NON_PAYER_FPOS_VAT_PAYER",
                "SUPPLY_DATE_MISMATCH", "BILL_SUPPLY_OTHER_MONTH"}
#: Rules of bridge modules qualified for the banner, when installed.
BRIDGE_BANNER_RULES = {"BILL_QTY_NOT_RECEIVED", "BILL_PRICE_NOT_PO"}


@tagged("post_install", "-at_install")
class TestBanner(GuardrailsCase):

    def _on(self, *ctxs):
        for ctx in ctxs:
            ctx["company"].cssk_guardrails_banner = True

    def _banner_codes(self, move):
        move.invalidate_recordset(["cssk_guardrail_banner"])
        if not move.cssk_guardrail_banner:
            return set()
        tree = html.fromstring(str(move.cssk_guardrail_banner))
        return {li.get("data-cssk-rule") for li in tree.iter("li")
                if li.get("data-cssk-rule")}

    def _banner_steps(self, move, code):
        """The "What to check" heading and steps under one rule's item."""
        move.invalidate_recordset(["cssk_guardrail_banner"])
        tree = html.fromstring(str(move.cssk_guardrail_banner))
        item = tree.xpath("//li[@data-cssk-rule='%s']" % code)[0]
        heading = item.xpath(".//div[@data-cssk-steps]")
        steps = [li.text_content() for li in item.xpath("./ul/li")]
        return (heading[0].text_content() if heading else None), steps

    def _findings(self, ctx, record, code=None):
        domain = [("company_id", "=", ctx["company"].id),
                  ("res_model", "=", record._name), ("res_id", "=", record.id)]
        if code:
            domain.append(("rule_code", "=", code))
        return self.env["cssk.guardrail.finding"].search(domain)

    def _domestic_vat_to_eu(self, ctx, post=True):
        return self._move(ctx, self.partners["de_business"],
                          [(ctx["service"], ctx["vat"])], post=post)

    # ------------------------------------------------------------------
    def test_qualified_rules(self):
        qualified = set(self.Rule.search([("banner", "=", True)]).mapped("code"))
        self.assertEqual(qualified - BRIDGE_BANNER_RULES, BANNER_RULES)
        for rule in self.Rule.search([("banner", "=", True)]):
            self.assertEqual(rule.level, "warn", rule.code)
            self.assertIn(rule.scope, ("document", "partner"), rule.code)

    def test_off_by_default_nothing_happens(self):
        """Installing or updating changes nothing: the company switch is
        off, and with it no finding is written on save or post."""
        for ctx in self.countries():
            self.assertFalse(ctx["company"].cssk_guardrails_banner)
            move = self._domestic_vat_to_eu(ctx)
            self.assertFalse(self._findings(ctx, move), ctx["code"])
            self.assertFalse(self._banner_codes(move), ctx["code"])
        new = self._create_company(name="Guardrails fresh")
        self.assertFalse(new.cssk_guardrails_banner)

    def test_refresh_on_save_and_post(self):
        for ctx in self.countries():
            self._on(ctx)
            move = self._domestic_vat_to_eu(ctx, post=False)
            finding = self._findings(ctx, move, "SALE_DOMESTIC_VAT_EU")
            self.assertEqual(finding.state, "open", ctx["code"])
            self.assertIn("SALE_DOMESTIC_VAT_EU", self._banner_codes(move))
            move.action_post()
            self.assertEqual(finding.state, "open")
            # Corrected and posted again: resolved, gone from the banner.
            move.button_draft()
            move.write({"invoice_line_ids": [
                (1, line.id, {"tax_ids": [(6, 0, ctx["eu_services"].ids)]})
                for line in move.invoice_line_ids]})
            move.action_post()
            self.assertEqual(finding.state, "resolved", ctx["code"])
            self.assertNotIn("SALE_DOMESTIC_VAT_EU", self._banner_codes(move))
            # Broken again: the same finding re-opens.
            move.button_draft()
            move.write({"invoice_line_ids": [
                (1, line.id, {"tax_ids": [(6, 0, ctx["vat"].ids)]})
                for line in move.invoice_line_ids]})
            self.assertEqual(finding.state, "open", ctx["code"])
            self.assertEqual(
                len(self._findings(ctx, move, "SALE_DOMESTIC_VAT_EU")), 1)

    def test_refresh_touches_only_this_document(self):
        for ctx in self.countries():
            self._on(ctx)
            first = self._domestic_vat_to_eu(ctx)
            second = self._domestic_vat_to_eu(ctx)
            f1 = self._findings(ctx, first, "SALE_DOMESTIC_VAT_EU")
            f2 = self._findings(ctx, second, "SALE_DOMESTIC_VAT_EU")
            self.assertEqual((f1.state, f2.state), ("open", "open"))
            second.button_draft()
            second.write({"invoice_line_ids": [
                (1, line.id, {"tax_ids": [(6, 0, ctx["eu_services"].ids)]})
                for line in second.invoice_line_ids]})
            self.assertEqual((f1.state, f2.state), ("open", "resolved"),
                             ctx["code"])

    def test_dismiss_from_banner(self):
        for ctx in self.countries():
            self._on(ctx)
            move = self._domestic_vat_to_eu(ctx)
            action = move.action_cssk_guardrail_dismiss()
            self.assertEqual(action["res_model"], "cssk.guardrail.dismiss")
            finding = self._findings(ctx, move, "SALE_DOMESTIC_VAT_EU")
            self.assertIn(finding.id, action["context"]["default_finding_ids"])
            wizard = Form(self.env["cssk.guardrail.dismiss"].with_context(
                action["context"]))
            wizard.reason = "Admission to a conference held here."
            wizard.save().action_dismiss()
            self.assertEqual(finding.state, "dismissed", ctx["code"])
            self.assertEqual(finding.dismissed_by, self.env.user)
            self.assertNotIn("SALE_DOMESTIC_VAT_EU", self._banner_codes(move))

            # Reset and posted again unchanged: stays dismissed.
            move.button_draft()
            move.action_post()
            self.assertEqual(finding.state, "dismissed", ctx["code"])

            # The document changes: re-opens, back on the banner.
            move.button_draft()
            move.write({"invoice_line_ids": [
                (1, line.id, {"price_unit": 250.0})
                for line in move.invoice_line_ids]})
            self.assertEqual(finding.state, "open", ctx["code"])
            self.assertIn("SALE_DOMESTIC_VAT_EU", self._banner_codes(move))

    def test_dismiss_when_switched_on_after_saving(self):
        """A document saved while the banner was off has no finding yet;
        the banner's dismiss button creates it first."""
        for ctx in self.countries():
            move = self._domestic_vat_to_eu(ctx)
            self.assertFalse(self._findings(ctx, move))
            self._on(ctx)
            self.assertIn("SALE_DOMESTIC_VAT_EU", self._banner_codes(move))
            action = move.action_cssk_guardrail_dismiss()
            finding = self._findings(ctx, move, "SALE_DOMESTIC_VAT_EU")
            self.assertEqual(finding.state, "open", ctx["code"])
            self.assertEqual(action["context"]["default_finding_ids"],
                             finding.ids)

    def test_partner_rule_on_banner(self):
        for ctx in self.countries():
            self._on(ctx)
            partner = self._partner("Banner prefix %s" % ctx["code"], "AT",
                                    "HU12892312")
            move = self._move(ctx, partner,
                              [(ctx["service"], ctx["eu_services"])])
            self.assertIn("PARTNER_VAT_PREFIX", self._banner_codes(move))
            finding = self._findings(ctx, partner, "PARTNER_VAT_PREFIX")
            self.assertEqual(finding.state, "open", ctx["code"])
            # Dismissed for the partner: off every invoice of the partner.
            finding._dismiss("Hungarian branch, Austrian seat.")
            other = self._move(ctx, partner,
                               [(ctx["service"], ctx["eu_services"])])
            self.assertNotIn("PARTNER_VAT_PREFIX", self._banner_codes(other))
            self.assertEqual(finding.state, "dismissed", ctx["code"])

    def test_info_stays_off_the_banner(self):
        """No VIES check in the database: an info finding, kept as a
        finding, but not a warning on every invoice of the partner."""
        engine = self.engine
        for ctx in self.countries():
            partner = self.partners["de_business"]
            if engine._vies_evidence(partner, ctx["company"], None)["result"] != "off":
                self.skipTest("a VIES check runs in this database")
            self._on(ctx)
            move = self._move(ctx, partner, [(ctx["service"], ctx["eu_services"])])
            finding = self._findings(ctx, partner, "PARTNER_VIES")
            self.assertEqual((finding.state, finding.severity),
                             ("open", "info"), ctx["code"])
            self.assertNotIn("PARTNER_VIES", self._banner_codes(move))
            action = move.action_cssk_guardrail_dismiss()
            self.assertNotIn(finding.id,
                             (action.get("context") or {}).get(
                                 "default_finding_ids", []))

    def test_unqualified_rule_not_on_banner(self):
        for ctx in self.countries():
            self._on(ctx)
            bill = self._move(ctx, self.partners["at_supplier"],
                              [(ctx["service"], None)], move_type="in_invoice")
            self.assertFires("PURCHASE_EU_NO_SELF_ASSESSMENT", ctx, bill)
            self.assertNotIn("PURCHASE_EU_NO_SELF_ASSESSMENT",
                             self._banner_codes(bill))
            self.assertFalse(self._findings(
                ctx, bill, "PURCHASE_EU_NO_SELF_ASSESSMENT"))

    def test_company_takes_rule_off_banner(self):
        sk, cz = self.ctx["SK"], self.ctx["CZ"]
        self._on(sk, cz)
        rule = self._rule("SALE_DOMESTIC_VAT_EU")
        rule.with_company(sk["company"]).banner_enabled = False
        self.assertIn(sk["company"], rule.banner_disabled_company_ids)
        self.assertFalse(rule.with_company(sk["company"]).banner_enabled)
        self.assertTrue(rule.with_company(cz["company"]).banner_enabled)
        self.assertNotIn("SALE_DOMESTIC_VAT_EU",
                         self._banner_codes(self._domestic_vat_to_eu(sk)))
        self.assertIn("SALE_DOMESTIC_VAT_EU",
                      self._banner_codes(self._domestic_vat_to_eu(cz)))
        # A rule switched off altogether is off the banner too.
        rule.with_company(cz["company"]).enabled = False
        self.assertFalse(rule.with_company(cz["company"]).banner_enabled)
        # An unqualified rule cannot be put on the banner.
        purchase = self._rule("PURCHASE_EU_NO_SELF_ASSESSMENT")
        with self.assertRaises(ValidationError):
            purchase.with_company(sk["company"]).banner_enabled = True

    def test_deleted_draft_resolves_its_finding(self):
        for ctx in self.countries():
            self._on(ctx)
            move = self._domestic_vat_to_eu(ctx, post=False)
            finding = self._findings(ctx, move, "SALE_DOMESTIC_VAT_EU")
            self.assertEqual(finding.state, "open")
            move.unlink()
            self.assertEqual(finding.state, "resolved", ctx["code"])

    def test_failing_rule_does_not_block_saving(self):
        ctx = self.ctx["SK"]
        self._on(ctx)
        Engine = self.env.registry["cssk.guardrail.engine"]
        with patch.object(Engine, "_rule_sale_domestic_vat_eu",
                          side_effect=RuntimeError("boom")), \
                self.assertLogs("odoo.addons.l10n_cssk_guardrails.models."
                                "account_move", level="ERROR"):
            move = self._domestic_vat_to_eu(ctx)
            self.assertEqual(move.state, "posted")
            self.assertFalse(self._banner_codes(move))

    # ------------------------------------------------------------------
    # What to check
    # ------------------------------------------------------------------
    def test_banner_shows_what_to_check(self):
        """Every banner item lists its rule's steps, in the user's language,
        under a "What to check" heading; the intro no longer asks to correct
        the document itself."""
        langs = ["en_US"] + [code for code, _n in self.env["res.lang"].get_installed()
                             if code in ("sk_SK", "cs_CZ")]
        headings = {"en_US": "What to check:", "sk_SK": "Čo skontrolovať:",
                    "cs_CZ": "Co zkontrolovat:"}
        rule = self._rule("SALE_DOMESTIC_VAT_EU")
        for ctx in self.countries():
            self._on(ctx)
            move = self._domestic_vat_to_eu(ctx, post=False)
            for lang in langs:
                lmove = move.with_context(lang=lang)
                heading, steps = self._banner_steps(lmove, "SALE_DOMESTIC_VAT_EU")
                expected = rule.with_context(lang=lang)._fix_steps()
                self.assertEqual(len(expected), 5, lang)
                self.assertEqual(steps, expected, (ctx["code"], lang))
                self.assertEqual(heading, headings[lang], (ctx["code"], lang))
            if "sk_SK" in langs:
                banner = str(move.with_context(
                    lang="sk_SK").cssk_guardrail_banner)
                self.assertIn("Daň ani účet na riadku neprepisujte ručne", banner)
                sk_steps = rule.with_context(lang="sk_SK")._fix_steps()
                self.assertTrue(sk_steps[0].startswith("Kontakt:"), sk_steps)
                self.assertIn("Obnoviť návrh", sk_steps[-1])

    def test_every_rule_has_steps(self):
        """No rule ships without guidance, one clean step per line."""
        for rule in self.Rule.with_context(lang="en_US").search([]):
            steps = rule._fix_steps()
            self.assertTrue(steps, rule.code)
            for step in steps:
                self.assertEqual(step, step.strip(), rule.code)

    def test_banner_escapes_steps(self):
        """The banner field is not sanitized: rule text is escaped."""
        ctx = self.ctx["SK"]
        self._on(ctx)
        rule = self._rule("SALE_DOMESTIC_VAT_EU")
        rule.with_context(lang="en_US").fix_hint = (
            "<script>alert(1)</script>\n<b onmouseover='x'>bold</b>")
        move = self._domestic_vat_to_eu(ctx, post=False)
        banner = str(move.with_context(lang="en_US").cssk_guardrail_banner)
        self.assertNotIn("<script>", banner)
        self.assertNotIn("<b onmouseover", banner)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", banner)
        _heading, steps = self._banner_steps(
            move.with_context(lang="en_US"), "SALE_DOMESTIC_VAT_EU")
        self.assertEqual(steps, ["<script>alert(1)</script>",
                                 "<b onmouseover='x'>bold</b>"])

    def test_banner_without_steps(self):
        """A rule with no guidance shows its finding without the heading."""
        ctx = self.ctx["SK"]
        self._on(ctx)
        self._rule("SALE_DOMESTIC_VAT_EU").with_context(
            lang="en_US").fix_hint = False
        move = self._domestic_vat_to_eu(ctx, post=False)
        heading, steps = self._banner_steps(move, "SALE_DOMESTIC_VAT_EU")
        self.assertIsNone(heading)
        self.assertEqual(steps, [])
