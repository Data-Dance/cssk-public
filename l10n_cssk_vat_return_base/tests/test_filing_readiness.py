# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import base64

from lxml import etree

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import UserError
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestVatReturnReadiness(AccountTestInvoicingCommon):
    """The readiness panel and the export read the same checks: a blocking
    item is exactly what the export refuses, an advisory one never refuses.
    """

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.env.user.lang = "en_US"
        cls.company = cls.company_data["company"]
        cls.company.vat = "SK2023456787"
        cls.company.l10n_cssk_tax_authority_id = cls.env[
            "cssk.tax.authority"].sudo().create({
                "name": "Daňový úrad Ready", "code": "SK-READY",
                "country_id": cls.env.ref("base.sk").id,
                "submission_code": "Daňový úrad Ready",
            })
        template = cls.env["ir.ui.view"].create({
            "name": "cssk readiness test template", "type": "qweb",
            "arch": "<t t-name='cssk_readiness_template'><DPH/></t>"})
        schema = (
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b'<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">'
            b'<xs:element name="DPH"/></xs:schema>')
        tag_name = cls.tax_sale_a.invoice_repartition_line_ids.tag_ids[:1].name
        cls.form_tag = (tag_name or "").lstrip("+-")
        cls.version = cls.env["cssk.vat.return.version"].create({
            "name": "READY", "country_id": cls.env.ref("base.sk").id,
            "valid_from": "2025-01-01",
            "xml_template_ref_id": template.id,
            "xml_root_element": "DPH",
            "xml_schema_filename": "ready.xsd",
            "xml_schema_data": base64.b64encode(schema),
            "statement_type_ids": [
                (0, 0, {"code": "R", "name": "Riadny", "fa_xml_value": "R"})],
            "line_def_ids": [(0, 0, {
                "code": "r01", "name": "base", "sequence": 1, "kind": "tags",
                "tag_formula": cls.form_tag})],
        })

    def _return(self):
        ret = self.env["cssk.vat.return"].create({
            "company_id": self.company.id, "version_id": self.version.id,
            "date_from": "2026-06-01", "date_to": "2026-06-30",
            "period_type": "month",
            "statement_type_id": self.version.statement_type_ids[0].id,
        })
        ret.action_compute_lines()
        return ret

    def _keys(self, ret, blocking=None):
        return {i["key"] for i in ret._cssk_readiness_issues()
                if blocking is None or i["blocking"] == blocking}

    def _invoice(self, tax, move_type="out_invoice"):
        move = self.env["account.move"].create({
            "move_type": move_type, "partner_id": self.partner_a.id,
            "invoice_date": "2026-06-10", "date": "2026-06-10",
            "taxable_supply_date": "2026-06-10",
            "invoice_line_ids": [(0, 0, {
                "name": "x", "quantity": 1, "price_unit": 100.0,
                "tax_ids": [(6, 0, tax.ids)]})],
        })
        move.action_post()
        return move

    # ------------------------------------------------------------------
    def test_a_ready_company_shows_no_blocking_item_and_exports(self):
        ret = self._return()
        self.assertFalse(self._keys(ret, blocking=True))
        ret.action_export_xml()
        self.assertEqual(ret.state, "exported")

    def test_a_missing_vat_number_blocks_and_the_export_says_the_same(self):
        self.company.vat = False
        ret = self._return()
        items = [i for i in ret._cssk_readiness_issues() if i["blocking"]]
        self.assertIn("company_vat", {i["key"] for i in items})
        item = next(i for i in items if i["key"] == "company_vat")
        self.assertEqual((item["model"], item["res_id"]),
                         ("res.company", self.company.id))
        self.assertTrue(ret.cssk_readiness_blocking)
        self.assertIn("/odoo/res.company/%d" % self.company.id,
                      ret.cssk_readiness_html)
        with self.assertRaises(UserError) as caught:
            ret.action_export_xml()
        self.assertIn(item["message"], str(caught.exception))

    def test_the_panel_never_says_ready_when_the_export_refuses(self):
        """Every combination of the company's identification: the export
        refuses exactly when a blocking item stands."""
        authority = self.company.l10n_cssk_tax_authority_id
        for vat in ("SK2023456787", False, "12345678"):
            for office in (authority, False):
                with self.subTest(vat=vat, office=bool(office)):
                    # Through SQL: base_vat refuses a registry number in
                    # the Tax ID on save, but data imported or entered
                    # before it was installed carries one (the case the SK
                    # check exists for).
                    self.env.cr.execute(
                        "UPDATE res_partner SET vat = %s WHERE id = %s",
                        [vat or None, self.company.partner_id.id])
                    self.env.invalidate_all()
                    self.company.l10n_cssk_tax_authority_id = office
                    ret = self._return()
                    blocking = self._keys(ret, blocking=True)
                    try:
                        ret.action_export_xml()
                        refused = False
                    except UserError:
                        refused = True
                    self.assertEqual(refused, bool(blocking), blocking)
                    ret.unlink()

    def test_an_untagged_tax_used_in_the_period_is_named_not_blocking(self):
        untagged = self.tax_sale_a.copy({"name": "Legacy untagged 23"})
        (untagged.invoice_repartition_line_ids
         | untagged.refund_repartition_line_ids).tag_ids = False
        self._invoice(untagged)
        self._invoice(self.tax_sale_a)
        ret = self._return()
        items = [i for i in ret._cssk_readiness_issues()
                 if i["key"] == "vat_tax_untagged"]
        self.assertEqual([(i["model"], i["res_id"]) for i in items],
                         [("account.tax", untagged.id)])
        self.assertFalse(items[0]["blocking"])
        ret.action_export_xml()
        self.assertEqual(ret.state, "exported")

    def test_an_untagged_zero_rate_purchase_is_outside_the_scope(self):
        """A flight or a foreign toll is booked with an untagged 0 % purchase
        tax: on no row by design, so not named. Tagged elsewhere, or not at
        0 %, it still is."""
        out_of_scope = self.tax_purchase_a.copy(
            {"name": "0% out of scope", "amount": 0.0})
        reps = (out_of_scope.invoice_repartition_line_ids
                | out_of_scope.refund_repartition_line_ids)
        reps.tag_ids = False
        untagged_rated = self.tax_purchase_a.copy({"name": "Untagged 23 in"})
        (untagged_rated.invoice_repartition_line_ids
         | untagged_rated.refund_repartition_line_ids).tag_ids = False
        self._invoice(out_of_scope, "in_invoice")
        self._invoice(untagged_rated, "in_invoice")
        ret = self._return()
        named = [i["res_id"] for i in ret._cssk_readiness_issues()
                 if i["key"] == "vat_tax_untagged"]
        self.assertEqual(named, [untagged_rated.id])

    def test_a_historical_filing_shows_no_panel(self):
        self.company.vat = False
        ret = self._return()
        ret.write({"legacy": True})
        self.assertFalse(ret.cssk_readiness_count)

    def test_the_form_carries_the_panel(self):
        arch = self.env["cssk.vat.return"].get_views(
            [(False, "form")])["views"]["form"]["arch"]
        panel = etree.fromstring(arch).find(
            ".//div[@name='cssk_readiness_panel']")
        self.assertIsNotNone(panel)
        self.assertEqual(panel.get("invisible"), "not cssk_readiness_count")

    def test_settings_show_one_line_per_form(self):
        self.company.vat = False
        settings = self.env["res.config.settings"].with_company(
            self.company).create({})
        html = str(settings.l10n_cssk_readiness_summary)
        self.assertIn("VAT return", html)
        self.assertIn("block the export", html)
