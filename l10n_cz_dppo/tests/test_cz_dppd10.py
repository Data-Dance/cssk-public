# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""DPPD10: the structure for periods of 2026, its single adjustment rows,
Příloha č. 1 tabulka A and the IV. oddíl of a dodatečné přiznání."""

import base64

from lxml import etree

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged

# The module, not the class: a TestCase imported by name into this module
# would be collected here a second time.
from . import test_cz_dppo


@tagged("post_install", "-at_install")
class TestCzDppd10(test_cz_dppo.TestCzDppo):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dppd10 = cls.env.ref("l10n_cz_dppo.cz_dppo_version_dppd10")
        cls.d10_type_b = cls.env.ref("l10n_cz_dppo.cz_dppd10_type_B")
        cls.d10_type_d = cls.env.ref("l10n_cz_dppo.cz_dppd10_type_D")

    def _post_profit(self, date, income, expense):
        self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.misc.id, "date": date,
            "line_ids": [
                Command.create({"account_id": self._acc("602%").id,
                                "credit": income}),
                Command.create({"account_id": self._acc("501%").id,
                                "debit": expense}),
                Command.create({"account_id": self._acc("221%").id,
                                "debit": income - expense}
                               if income >= expense else
                               {"account_id": self._acc("221%").id,
                                "credit": expense - income}),
            ],
        }).action_post()

    def _d10(self, type_=None, **vals):
        ret = self.env["cssk.income.tax.return"].create(dict({
            "company_id": self.company.id, "version_id": self.dppd10.id,
            "statement_type_id": (type_ or self.d10_type_b).id,
            "date_from": "2026-01-01", "date_to": "2026-12-31"}, **vals))
        ret.action_compute_lines()
        return ret

    def _set(self, ret, code, value):
        ret.line_ids.filtered(lambda l: l.code == code).write(
            {"is_overridden": True, "manual_value": value})

    def _export(self, ret):
        ret.action_export_xml()
        return etree.fromstring(base64.b64decode(ret.xml_attachment_id.datas))

    def _versions_for(self, date_from, date_to):
        return self.env["cssk.income.tax.version"].search([
            ("country_id.code", "=", "CZ"),
            ("valid_from", "<=", date_to),
            "|", ("valid_to", "=", False), ("valid_to", ">=", date_from)])

    # ------------------------------------------------------------------
    def test_the_period_picks_the_structure(self):
        """DPPDP9 is titled "za zdaňovací období roku 2021 … 2025", DPPD10
        "za zdaňovací období roku 2026 a pro části zdaňovacího období roku
        2027". A hospodářský rok begun in 2025 is offered both."""
        self.assertEqual(self._versions_for("2025-01-01", "2025-12-31"),
                         self.version)
        self.assertEqual(self._versions_for("2026-01-01", "2026-12-31"),
                         self.dppd10)
        self.assertEqual(self._versions_for("2027-01-01", "2027-06-30"),
                         self.dppd10)
        self.assertEqual(self._versions_for("2025-07-01", "2026-06-30"),
                         self.version | self.dppd10)

    def test_a_hospodarsky_rok_begun_in_2025_files_on_dppdp9(self):
        """Offered both, filed on the one for the year it began in."""
        vals = {"company_id": self.company.id,
                "date_from": "2025-07-01", "date_to": "2026-06-30"}
        ret = self.env["cssk.income.tax.return"].create(dict(
            vals, version_id=self.dppd10.id,
            statement_type_id=self.d10_type_b.id))
        ret.action_compute_lines()
        # Tokens, not wording: the suite also runs with cs_CZ / sk_SK loaded.
        with self.assertRaisesRegex(UserError, "DPPD10.*2025-07-01"):
            ret.action_export_xml()
        ret = self.env["cssk.income.tax.return"].create(dict(
            vals, version_id=self.version.id,
            statement_type_id=self.type_b.id))
        ret.action_compute_lines()
        ret.action_export_xml()
        self.assertEqual(ret.state, "exported")

    def test_a_2026_return_on_dppdp9_is_refused(self):
        """One created before DPPD10 was installed keeps DPPDP9, whose
        schema would validate it: the export refuses instead."""
        ret = self.env["cssk.income.tax.return"].create({
            "company_id": self.company.id, "version_id": self.version.id,
            "statement_type_id": self.type_b.id,
            "date_from": "2026-01-01", "date_to": "2026-12-31"})
        ret.action_compute_lines()
        with self.assertRaisesRegex(UserError, "DPPDP9.*2026-01-01"):
            ret.action_export_xml()

    def test_dppd10_files_its_own_root_and_document(self):
        self._post_profit("2026-06-30", 10000.0, 6000.0)
        ret = self._d10()
        self.assertEqual(self._v(ret, "r290"), 840.0)
        root = self._export(ret)
        d10 = root.find("DPPD10")
        self.assertIsNotNone(d10, "the root element is DPPD10")
        self.assertEqual(d10.get("verzePis"), "01.01.01")
        self.assertEqual(root.find(".//VetaD").get("dokument"), "D10")
        self.assertEqual(root.find(".//VetaO").get("kc_ii_340"), "840")

    def test_single_rows_and_tabulka_a(self):
        """Each adjustment row is filed on its own attribute, and ř. 40 is
        the total of tabulka A, row by row in whole crowns."""
        self._post_profit("2026-06-30", 100000.0, 60000.0)
        ret = self._d10()
        ret.write({"l10n_cz_table_a_ids": [
            Command.create({"name": "51 – Služby", "amount": 700.4}),
            Command.create({"name": "54 – Jiné provozní náklady",
                            "amount": 299.6}),
        ]})
        self._set(ret, "r20", 2000.0)
        self._set(ret, "r110", 500.0)
        self._set(ret, "r162", 1500.0)
        ret.action_compute_lines()
        self.assertEqual(self._v(ret, "r40"), 1000.0)
        self.assertEqual(self._v(ret, "r70"), 3000.0)
        self.assertEqual(self._v(ret, "r170"), 2000.0)
        self.assertEqual(self._v(ret, "r200"), 41000.0)
        root = self._export(ret)
        veta_o = root.find(".//VetaO")
        self.assertEqual(
            {a: veta_o.get(a) for a in (
                "kc_ii30_20", "kc_ii50_40", "kc_ii80_70", "kc_ii120_110",
                "kc_ii182_162", "kc_ii190_170", "kc_ii200_200")},
            {"kc_ii30_20": "2000", "kc_ii50_40": "1000",
             "kc_ii80_70": "3000", "kc_ii120_110": "500",
             "kc_ii182_162": "1500", "kc_ii190_170": "2000",
             "kc_ii200_200": "41000"})
        rows = root.findall(".//VetaU")
        self.assertEqual(
            [(r.get("naz_uc_skup"), r.get("kc_1a")) for r in rows],
            [("51 – Služby", "700"), ("54 – Jiné provozní náklady", "300")])
        self.assertEqual(root.find(".//VetaE").get("kc_dpp_a12"), "1000")

    def test_row_40_must_equal_tabulka_a(self):
        self._post_profit("2026-06-30", 10000.0, 6000.0)
        ret = self._d10()
        self._set(ret, "r40", 800.0)
        ret.action_compute_lines()
        with self.assertRaisesRegex(UserError, "800.*0"):
            ret.action_export_xml()

    def test_a_typed_subtotal_must_hold_its_rows(self):
        ret = self._d10()
        self._set(ret, "r30", 1000.0)
        self._set(ret, "r70", 5000.0)
        ret.action_compute_lines()
        with self.assertRaisesRegex(UserError, "5000.00.*1000.00"):
            ret.action_export_xml()

    def test_tabulka_a_has_twelve_rows(self):
        ret = self._d10()
        with self.assertRaises(ValidationError):
            ret.write({"l10n_cz_table_a_ids": [
                Command.create({"name": "5%02d" % n, "amount": 1.0})
                for n in range(13)]})

    def test_tabulka_a_is_refused_on_dppdp9(self):
        """DPPDP9 as shipped files ř. 40 only inside ř. 70."""
        ret = self._return()
        ret.write({"l10n_cz_table_a_ids": [
            Command.create({"name": "51 – Služby", "amount": 100.0})]})
        with self.assertRaisesRegex(UserError, "ř. 40.*ř. 70"):
            ret.action_export_xml()

    # --- IV. oddíl ----------------------------------------------------
    def _filed(self):
        """An ordinary 2026 return, exported: tax 840."""
        self._post_profit("2026-06-30", 10000.0, 6000.0)
        ret = self._d10()
        ret.action_export_xml()
        return ret

    def test_part_iv_on_a_dodatecne_priznani(self):
        filed = self._filed()
        self.assertEqual(self._v(filed, "r340"), 840.0)
        self.assertIsNone(
            etree.fromstring(base64.b64decode(filed.xml_attachment_id.datas))
            .find(".//VetaD").get("kc_dppiv1"),
            "an ordinary return has no IV. oddíl")
        # A further 5 000 of income found later: base 9 000, tax 1 890.
        self._post_profit("2026-09-30", 5000.0, 0.0)
        amended = self._d10(type_=self.d10_type_d,
                            l10n_cz_discovery_date="2027-03-01")
        self.assertEqual(amended.l10n_cz_last_known_tax, 840.0,
                         "proposed from the exported return")
        veta_d = self._export(amended).find(".//VetaD")
        self.assertEqual(
            {k: veta_d.get(k) for k in (
                "kc_dppiv1", "kc_dppiv2", "kc_dppiv3", "kc_dppiv4",
                "kc_dppiv5", "kc_dppiv6")},
            {"kc_dppiv1": "1890", "kc_dppiv2": "840", "kc_dppiv3": "1050",
             "kc_dppiv4": None, "kc_dppiv5": None, "kc_dppiv6": None})

    def test_part_iv_from_tax_to_loss(self):
        """A tax that turns into a loss fills both differences: ř. 3 the tax
        going away (minus), ř. 6 the loss arriving (plus)."""
        self._filed()
        # Costs of 7 000 found later: a loss of 3 000.
        self._post_profit("2026-09-30", 0.0, 7000.0)
        amended = self._d10(type_=self.d10_type_d,
                            l10n_cz_discovery_date="2027-03-01")
        self.assertEqual(self._v(amended, "r220"), -3000.0)
        veta_d = self._export(amended).find(".//VetaD")
        self.assertEqual(
            {k: veta_d.get(k) for k in (
                "kc_dppiv1", "kc_dppiv2", "kc_dppiv3", "kc_dppiv4",
                "kc_dppiv5", "kc_dppiv6")},
            {"kc_dppiv1": None, "kc_dppiv2": "840", "kc_dppiv3": "-840",
             "kc_dppiv4": "3000", "kc_dppiv5": None, "kc_dppiv6": "3000"})

    def test_a_typed_last_known_tax_is_kept(self):
        """The office may have assessed something else than was filed: what
        the accountant types is not replaced by the proposal."""
        self._filed()
        amended = self._d10(type_=self.d10_type_d,
                            l10n_cz_discovery_date="2027-03-01",
                            l10n_cz_last_known_tax=900.0)
        amended.action_compute_lines()
        self.assertEqual(amended.l10n_cz_last_known_tax, 900.0)

    def test_a_cleared_proposal_stays_cleared(self):
        """Proposed once; a zero set afterwards is the accountant's answer."""
        self._filed()
        amended = self._d10(type_=self.d10_type_d,
                            l10n_cz_discovery_date="2027-03-01")
        self.assertEqual(amended.l10n_cz_last_known_tax, 840.0)
        amended.l10n_cz_last_known_tax = 0.0
        amended.action_compute_lines()
        self.assertEqual(amended.l10n_cz_last_known_tax, 0.0)
