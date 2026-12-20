# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The printout of a souhrnné hlášení, from the exported XML."""

from odoo import fields
from odoo.tests import tagged

from .test_cz_ec_sales import TestCzEcSales


@tagged("post_install", "-at_install")
class TestCzEcSalesEpoPrint(TestCzEcSales):

    def test_the_lines_print_as_a_table(self):
        self.init_invoice(
            "out_invoice", partner=self.partner_eu,
            invoice_date=fields.Date.context_today(self.env.user),
            amounts=[1000.0], taxes=self.tax_ic, post=True)
        st = self._statement()
        st.action_compute_lines()
        st.action_export_xml()
        data = st._l10n_cz_epo_print_data()
        self.assertEqual(data["root"], "DPHSHV")
        rows = next(s for s in data["sections"] if s["tag"] == "VetaR")
        self.assertEqual(rows["kind"], "table")
        self.assertIn("DIČ pořizovatele", rows["columns"])
        html, _type = self.env["ir.actions.report"]._render_qweb_html(
            "l10n_cz_ec_sales.action_report_l10n_cz_epo_print_dphshv",
            st.ids)
        self.assertIn("Souhrnné hlášení (DPHSHV)", html.decode())
