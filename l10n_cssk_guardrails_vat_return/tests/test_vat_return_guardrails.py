# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import base64

from odoo.tests import tagged

from odoo.addons.l10n_cssk_guardrails.tests.common import D1, D2, GuardrailsCase


@tagged("post_install", "-at_install")
class TestVatReturnGuardrails(GuardrailsCase):
    """The statutory checks on the VAT return's readiness panel."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.engine = cls.env["cssk.guardrail.engine"]

    def _return(self, ctx, **vals):
        return self.env["cssk.vat.return"].new(dict({
            "company_id": ctx["company"].id, "date_from": D1, "date_to": D2,
            "period_type": "month"}, **vals))

    def _items(self, ret):
        return {i["key"]: i for i in ret._cssk_readiness_issues()
                if i["key"].startswith("guardrail_")}

    def _saved_return(self, ctx):
        """A stored return, for the link: a minimal form version of its own
        so the test does not lean on a country module."""
        template = self.env["ir.ui.view"].create({
            "name": "guardrails vat test template", "type": "qweb",
            "arch": "<t t-name='guardrails_vat_test'><DPH/></t>"})
        schema = (b'<?xml version="1.0" encoding="UTF-8"?>'
                  b'<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">'
                  b'<xs:element name="DPH"/></xs:schema>')
        version = self.env["cssk.vat.return.version"].create({
            "name": "GUARD", "country_id": ctx["country"].id,
            "valid_from": "2025-01-01",
            "xml_template_ref_id": template.id, "xml_root_element": "DPH",
            "xml_schema_filename": "guard.xsd",
            "xml_schema_data": base64.b64encode(schema),
            "statement_type_ids": [(0, 0, {
                "code": "R", "name": "Regular", "fa_xml_value": "R"})],
        })
        return self.env["cssk.vat.return"].create({
            "company_id": ctx["company"].id, "version_id": version.id,
            "date_from": D1, "date_to": D2, "period_type": "month",
            "statement_type_id": version.statement_type_ids[0].id})

    # ------------------------------------------------------------------
    def test_findings_of_the_period_are_listed(self):
        for ctx in self.countries():
            eu_vat = self._move(ctx, self.partners["de_business"],
                                [(ctx["service"], ctx["vat"])])
            no_rc = self._move(ctx, self.partners["at_supplier"],
                               [(ctx["service"], None)],
                               move_type="in_invoice")
            items = self._items(self._return(ctx))
            self.assertEqual(
                (items["guardrail_sale_domestic_vat_eu"]["model"],
                 items["guardrail_sale_domestic_vat_eu"]["res_id"]),
                ("account.move", eu_vat.id), ctx["code"])
            self.assertEqual(
                items["guardrail_purchase_eu_no_self_assessment"]["res_id"],
                no_rc.id, ctx["code"])
            self.assertTrue(all(not i["blocking"] for i in items.values()))
            # A rule that concerns the EC sales list only stays off it.
            self.assertNotIn("guardrail_partner_vies", items)

    def test_a_clean_period_lists_nothing(self):
        for ctx in self.countries():
            self._move(ctx, ctx["home_business"],
                       [(ctx["service"], ctx["vat"])])
            self.assertFalse(self._items(self._return(ctx)), ctx["code"])

    def test_dismissal_and_switch_are_respected(self):
        ctx = self.ctx["SK"]
        move = self._move(ctx, self.partners["de_business"],
                          [(ctx["service"], ctx["vat"])])
        rule = self._rule("SALE_DOMESTIC_VAT_EU")
        self.assertIn("guardrail_sale_domestic_vat_eu",
                      self._items(self._return(ctx)))
        rule.with_company(ctx["company"]).enabled = False
        self.assertNotIn("guardrail_sale_domestic_vat_eu",
                         self._items(self._return(ctx)))
        rule.with_company(ctx["company"]).enabled = True
        self.engine.with_company(ctx["company"]).run_sweep(
            ctx["company"], D1, D2, rule)
        self.env["cssk.guardrail.finding"].search([
            ("rule_id", "=", rule.id), ("res_id", "=", move.id),
            ("res_model", "=", "account.move")])._dismiss(
                "Registered for VAT here, confirmed.")
        self.assertNotIn("guardrail_sale_domestic_vat_eu",
                         self._items(self._return(ctx)))

    def test_the_panel_blocks_nothing_new(self):
        """The export's blocking items are exactly the ones it had without
        the statutory checks, and it still raises only on those."""
        ctx = self.ctx["SK"]
        self._move(ctx, self.partners["de_business"],
                   [(ctx["service"], ctx["vat"])])
        ret = self._return(ctx)
        with_checks = ret._cssk_readiness_issues()
        without = ret.with_context(
            cssk_readiness_no_guardrails=True)._cssk_readiness_issues()
        self.assertTrue(any(i["key"].startswith("guardrail_")
                            for i in with_checks))
        self.assertEqual(
            {i["key"] for i in with_checks if i["blocking"]},
            {i["key"] for i in without if i["blocking"]})
        self.assertEqual(ret.cssk_readiness_blocking,
                         any(i["blocking"] for i in without))
        if not any(i["blocking"] for i in without):
            self.assertTrue(ret._cssk_raise_readiness())

    def test_not_on_a_submitted_return(self):
        ctx = self.ctx["SK"]
        self._move(ctx, self.partners["de_business"],
                   [(ctx["service"], ctx["vat"])])
        for state in ("submitted", "cancelled"):
            self.assertFalse(self._items(self._return(ctx, state=state)),
                             state)
        self.assertTrue(self._items(self._return(ctx, state="exported")))

    def test_the_filing_own_tax_item_is_not_repeated(self):
        """Where the return's own check names an untagged tax, TAX_NO_TAGS
        does not name it again."""
        ctx = self.ctx["SK"]
        self._move(ctx, ctx["home_business"],
                   [(ctx["service"], ctx["untagged_sale"])])
        issues = self._return(ctx)._cssk_readiness_issues()
        own = {i["res_id"] for i in issues if i["key"] == "vat_tax_untagged"}
        tags = [i for i in issues if i["key"] == "guardrail_tax_no_tags"]
        if ctx["untagged_sale"].id in own:
            self.assertFalse(tags)
        else:
            self.assertTrue(tags)
            self.assertEqual(tags[0]["res_id"], ctx["untagged_sale"].id)

    def test_link_opens_the_period_findings(self):
        ctx = self.ctx["SK"]
        moves = [self._move(ctx, self.partners["de_business"],
                            [(ctx["service"], ctx["vat"])])
                 for _i in range(2)]
        ret = self._saved_return(ctx)
        item = self._items(ret)["guardrail_sale_domestic_vat_eu"]
        action_xmlid = ("l10n_cssk_guardrails_vat_return."
                        "action_cssk_vat_return_guardrail_findings")
        self.assertEqual(item["url"], "/odoo/cssk.vat.return/%s/action-%s"
                         % (ret.id, action_xmlid))
        self.assertIn("/odoo/cssk.vat.return/%s/action-" % ret.id,
                      ret.cssk_readiness_html)
        action = self.env.ref(action_xmlid).with_context(
            active_id=ret.id).run()
        findings = self.env["cssk.guardrail.finding"].search(
            action["domain"])
        self.assertEqual(
            set(findings.filtered(
                lambda f: f.rule_id.code == "SALE_DOMESTIC_VAT_EU"
            ).mapped("res_id")), {m.id for m in moves})
        # Opened without a return (a stale or hand-typed URL): nothing.
        self.assertFalse(self.env.ref(action_xmlid).run())

    def test_message_in_slovak(self):
        self.env["res.lang"]._activate_lang("sk_SK")
        ctx = self.ctx["SK"]
        for _i in range(2):
            self._move(ctx, self.partners["de_business"],
                       [(ctx["service"], ctx["vat"])])
        item = self._items(self._return(ctx).with_context(
            lang="sk_SK"))["guardrail_sale_domestic_vat_eu"]
        self.assertIn("Zákonná kontrola", item["message"])
        self.assertIn("doklady v tomto období: 2", item["message"])
