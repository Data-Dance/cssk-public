# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The printout of a kontrolní hlášení, from the exported XML."""

from odoo.tests import tagged

from .test_cz_kh import TestCzKh


@tagged("post_install", "-at_install")
class TestCzKhEpoPrint(TestCzKh):

    def test_rows_print_as_a_table_and_c_as_fields(self):
        self._sale(15000.0)   # A.4 row
        self._sale(5000.0)    # A.5 aggregate
        st = self._statement()
        st.action_export_xml()
        data = st._l10n_cz_epo_print_data()
        self.assertEqual(data["root"], "DPHKH1")
        sections = {s["tag"]: s for s in data["sections"]}
        self.assertEqual(sections["VetaA4"]["kind"], "table")
        self.assertIn("DIČ odběratele", sections["VetaA4"]["columns"])
        self.assertIn("46342958", sections["VetaA4"]["rows"][0])
        self.assertEqual(sections["VetaA5"]["kind"], "fields")
        self.assertEqual(sections["VetaC"]["kind"], "fields")
        html, _type = self.env["ir.actions.report"]._render_qweb_html(
            "l10n_cz_kh.action_report_l10n_cz_epo_print_dphkh1", st.ids)
        self.assertIn("A.4. Uskutečněná plnění", html.decode())
