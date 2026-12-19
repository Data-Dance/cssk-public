# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The printout of a DPHDP3 is read from the filed XML, not from the lines."""

import hashlib

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged

from .test_cz_vat_return import TestCzVatReturn


@tagged("post_install", "-at_install")
class TestCzEpoPrint(TestCzVatReturn):

    def _html(self, record):
        html, _type = self.env["ir.actions.report"]._render_qweb_html(
            "l10n_cz_vat_return.action_report_l10n_cz_epo_print_dphdp3",
            record.ids)
        return html.decode()

    def _filed_return(self):
        inv = self.env["account.move"].create({
            "move_type": "out_invoice", "partner_id": self.partner_a.id,
            "invoice_date": "2025-06-15", "date": "2025-06-15",
            "taxable_supply_date": "2025-06-15",
            "invoice_line_ids": [Command.create({
                "name": "x", "quantity": 1, "price_unit": 1000.0,
                "tax_ids": [Command.set(self.tax21.ids)]})],
        })
        inv.action_post()
        ret = self._return()
        ret.action_export_xml()
        return ret

    def test_nothing_to_print_before_an_export(self):
        ret = self._return().with_context(lang="en_US")
        with self.assertRaisesRegex(UserError, "Export it first"):
            ret._l10n_cz_epo_print_data()

    def test_an_exported_return_prints_as_not_filed(self):
        ret = self._filed_return()
        html = self._html(ret)
        self.assertIn("Neodesláno", html)
        self.assertIn("I. Zdanitelná plnění", html)
        self.assertIn("Údaje o podání", html)
        caption = ret.version_id.line_def_ids.filtered(
            lambda l: l.code == "dan23").name
        self.assertIn(caption, html)
        self.assertIn(hashlib.sha256(ret.xml_attachment_id.raw).hexdigest(),
                      html)

    def test_the_filed_xml_is_printed_not_the_lines(self):
        ret = self._filed_return()
        ret.action_submit()
        filed = ret.submitted_attachment_id
        data = ret._l10n_cz_epo_print_data()
        self.assertTrue(data["filed"])
        self.assertEqual(data["root"], "DPHDP3")
        self.assertEqual(data["sha256"], hashlib.sha256(filed.raw).hexdigest())
        veta1 = next(s for s in data["sections"] if s["tag"] == "Veta1")
        self.assertIn("210", [value for _label, value in veta1["rows"]])
        self.assertNotIn("Neodesláno", self._html(ret))

    def test_an_uncaptioned_attribute_still_prints(self):
        ret = self._filed_return()
        ret.version_id.line_def_ids.filtered(
            lambda l: l.code == "dan23").name = False
        veta1 = next(s for s in ret._l10n_cz_epo_print_data()["sections"]
                     if s["tag"] == "Veta1")
        self.assertIn("dan23", [label for label, _value in veta1["rows"]])

    def test_the_print_action_is_for_czech_companies(self):
        action = self.env.ref(
            "l10n_cz_vat_return.action_report_l10n_cz_epo_print_dphdp3")
        self.assertIn("'CZ'", action.domain)
        self.assertEqual(action.binding_model_id.model, "cssk.vat.return")
