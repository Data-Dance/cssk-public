# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64

from lxml import etree

from odoo import Command
from odoo.exceptions import UserError
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestUzpod(AccountTestInvoicingCommon):
    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        # These tests match English messages; pin the language so they also
        # pass in a database with Slovak or Czech loaded.
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.env.user.lang = "en_US"
        cls.company = cls.company_data["company"]
        cls.company.write({"vat": "SK2023456787", "city": "Bratislava",
                           # A real check digit: l10n_cssk_core validates IČO, and 12345678
                           # does not add up — the fixture predated the check.
                           "company_registry": "31333532"})
        cls.journal = cls.env["account.journal"].search(
            [("type", "=", "general"), ("company_id", "=", cls.company.id)], limit=1)

    def _acc(self, code):
        acc = self.env["account.account"].search(
            [("code", "=like", code + "%"), ("company_ids", "in", self.company.id)],
            limit=1)
        if not acc:
            acc = self.env["account.account"].create({
                "name": code, "code": code + "000", "account_type": "asset_current",
                "company_ids": [Command.set([self.company.id])]})
        return acc

    def test_uzpod_export_validates(self):
        # Dr 012 1000, Cr 072 300 (oprávky), Cr 411 700 (equity) — balanced,
        # no open P&L -> r004 net 700, r082 net 700, sheet reconciles.
        dev, opr, eq = self._acc("012"), self._acc("072"), self._acc("411")
        move = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.journal.id, "date": "2026-06-30",
            "line_ids": [
                Command.create({"account_id": dev.id, "debit": 1000.0}),
                Command.create({"account_id": opr.id, "credit": 300.0}),
                Command.create({"account_id": eq.id, "credit": 700.0}),
            ]})
        move.action_post()

        self.company.partner_id.nace_code = "62090"
        self.company.partner_id.write({
            "street": "Hlavná 1141/11", "street2": "3. poschodie"})
        uz = self.env["l10n.sk.uzpod"].create({
            "company_id": self.company.id,
            "date_from": "2026-01-01", "date_to": "2026-12-31"})
        uz.action_export_xml()
        self.assertEqual(uz.state, "exported")

        root = etree.fromstring(base64.b64decode(uz.xml_attachment_id.datas))
        self.assertEqual(root.tag, "dokument")
        suvaha = root.findall(".//ucPod1Suvaha/*")
        vzs = root.findall(".//ucPod2VykazZS/*")
        self.assertEqual(len(suvaha), 145)
        self.assertEqual(len(vzs), 61)

        def srow(n):
            return root.find(".//ucPod1Suvaha/r%03d" % n)
        # r004 = Aktivované náklady na vývoj (012) - /072, 091A/
        r4 = srow(4)
        self.assertEqual(r4.findtext("s1"), "1000")   # brutto
        self.assertEqual(r4.findtext("s2"), "300")    # korekcia
        self.assertEqual(r4.findtext("s3"), "700")    # netto
        # r001 SPOLU MAJETOK netto == r079 SPOLU VI A ZÁVÄZKY netto (reconciles)
        self.assertEqual(srow(1).findtext("s3"), "700")
        self.assertEqual(srow(79).findtext("s5"), "700")

        # header typUzavierky defaults: riadna + malá účtovná jednotka (the
        # mandatory veľkostná trieda must be one-hot, never 0/0)
        # SK NACE 62.09.0 from the company partner (it used to be 00.00.0)
        nace = root.find(".//hlavicka/skNace")
        # sídlo: the house number split off the street (it went out inside
        # ulica, with cislo always empty), never Street 2.
        self.assertEqual(
            root.findtext(".//uctJednotka/sidlo/ulica"), "Hlavná")
        self.assertEqual(
            root.findtext(".//uctJednotka/sidlo/cislo"), "1141/11")
        self.assertEqual(
            [nace.findtext(k) for k in ("k1", "k2", "k3")], ["62", "09", "0"])

        tu = root.find(".//hlavicka/typUzavierky")
        self.assertEqual(tu.findtext("riadna"), "1")
        self.assertEqual(tu.findtext("mimoriadna"), "0")
        self.assertEqual(tu.findtext("priebezna"), "0")
        self.assertEqual(tu.findtext("mala"), "1")
        self.assertEqual(tu.findtext("velka"), "0")

    def test_uzpod_size_class_velka(self):
        """size_class='velka' emits velka=1 / mala=0 and stays XSD-valid."""
        dev, opr, eq = self._acc("012"), self._acc("072"), self._acc("411")
        move = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.journal.id, "date": "2026-06-30",
            "line_ids": [
                Command.create({"account_id": dev.id, "debit": 1000.0}),
                Command.create({"account_id": opr.id, "credit": 300.0}),
                Command.create({"account_id": eq.id, "credit": 700.0}),
            ]})
        move.action_post()
        uz = self.env["l10n.sk.uzpod"].create({
            "company_id": self.company.id, "size_class": "velka",
            "date_from": "2026-01-01", "date_to": "2026-12-31"})
        uz.action_export_xml()  # XSD validation runs inside
        self.assertEqual(uz.state, "exported")
        root = etree.fromstring(base64.b64decode(uz.xml_attachment_id.datas))
        tu = root.find(".//hlavicka/typUzavierky")
        self.assertEqual(tu.findtext("velka"), "1")
        self.assertEqual(tu.findtext("mala"), "0")
        self.assertEqual(tu.findtext("riadna"), "1")

    def test_submit_lock_and_retention(self):
        """Submitting the UZPODv14 freezes the filed XML and locks re-export;
        reset keeps the filed copy."""
        dev, opr, eq = self._acc("012"), self._acc("072"), self._acc("411")
        move = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.journal.id, "date": "2026-06-30",
            "line_ids": [
                Command.create({"account_id": dev.id, "debit": 1000.0}),
                Command.create({"account_id": opr.id, "credit": 300.0}),
                Command.create({"account_id": eq.id, "credit": 700.0}),
            ]})
        move.action_post()
        uz = self.env["l10n.sk.uzpod"].create({
            "company_id": self.company.id,
            "date_from": "2026-01-01", "date_to": "2026-12-31"})
        uz.action_export_xml()
        filed = uz.xml_attachment_id
        self.assertTrue(filed)

        uz.submission_reference = "FS-UZ-2026-001"
        uz.action_submit()
        self.assertEqual(uz.state, "submitted")
        self.assertEqual(uz.submitted_attachment_id, filed)
        self.assertTrue(uz.submitted_date)
        with self.assertRaises(UserError):
            uz.action_export_xml()
        uz.action_reset_to_draft()
        self.assertEqual(uz.state, "draft")
        self.assertEqual(uz.submitted_attachment_id, filed)

    def test_opravna_zaverka_amendment(self):
        """Opravná účtovná závierka: submit a UZPODv14, raise an amendment — it
        links back, is flagged Opravná, keeps the filed copy, and re-exports a
        still-XSD-valid body (druh stays riadna) with the corrective marker in
        the filing metadata (filename), not the schema body (which has none)."""
        dev, opr, eq = self._acc("012"), self._acc("072"), self._acc("411")
        move = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.journal.id, "date": "2026-06-30",
            "line_ids": [
                Command.create({"account_id": dev.id, "debit": 1000.0}),
                Command.create({"account_id": opr.id, "credit": 300.0}),
                Command.create({"account_id": eq.id, "credit": 700.0}),
            ]})
        move.action_post()
        uz = self.env["l10n.sk.uzpod"].create({
            "company_id": self.company.id,
            "date_from": "2026-01-01", "date_to": "2026-12-31"})
        self.assertEqual(uz.submission_type, "radna")
        uz.action_export_xml()
        uz.submission_reference = "FS-UZ-2026-001"
        uz.action_submit()
        filed = uz.submitted_attachment_id

        action = uz.action_create_amendment()
        amend = self.env["l10n.sk.uzpod"].browse(action["res_id"])
        self.assertEqual(amend.original_return_id, uz)
        self.assertEqual(amend.submission_type, "opravna")
        self.assertEqual(amend.state, "draft")
        self.assertIn("opravná", amend.name)
        self.assertIn(amend, uz.amendment_ids)
        # original untouched: still submitted, filed copy preserved
        self.assertEqual(uz.state, "submitted")
        self.assertEqual(uz.submitted_attachment_id, filed)

        # amendment re-exports: action_export_xml validates against the XSD, so a
        # pass proves the body stays schema-valid. The corrective marker is in the
        # filename (submission-level); the body druh stays riadna with no
        # corrective element (the schema has none).
        amend.action_export_xml()
        self.assertEqual(amend.state, "exported")
        self.assertIn("-opravna", amend.xml_attachment_id.name)
        root = etree.fromstring(base64.b64decode(amend.xml_attachment_id.datas))
        tu = root.find(".//hlavicka/typUzavierky")
        self.assertEqual(tu.findtext("riadna"), "1")   # body druh stays riadna
        self.assertIsNone(tu.find("opravna"))          # no corrective body element

    def test_uzpod_kontroly(self):
        """The kontrolné pravidlá (content checks beyond the XSD) pass on valid
        data and catch a deliberately broken bilančná rovnosť."""
        dev, opr, eq = self._acc("012"), self._acc("072"), self._acc("411")
        move = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.journal.id, "date": "2026-06-30",
            "line_ids": [
                Command.create({"account_id": dev.id, "debit": 1000.0}),
                Command.create({"account_id": opr.id, "credit": 300.0}),
                Command.create({"account_id": eq.id, "credit": 700.0}),
            ]})
        move.action_post()
        uz = self.env["l10n.sk.uzpod"].create({
            "company_id": self.company.id,
            "date_from": "2026-01-01", "date_to": "2026-12-31"})

        xml_bytes = uz._build_xml()
        # Valid, reconciling sheet -> no violations (bilancia, netto, súčty).
        self.assertEqual(
            uz.check_kontroly(xml_bytes), [],
            "kontrolné pravidlá should pass on a reconciling výkaz")

        # Break AKTÍVA = PASÍVA (mutate r079 netto) -> BS_BALANCE must fire.
        root = etree.fromstring(xml_bytes)
        root.find(".//ucPod1Suvaha/r079/s5").text = "999"
        broken = uz.check_kontroly(etree.tostring(root, encoding="UTF-8"))
        self.assertIn("BS_BALANCE", [v["code"] for v in broken],
                      "kontroly must catch AKTÍVA != PASÍVA")

    # ------------------------------------------------------------------
    # One generator: l10n.sk.uzpod files what the Úč POD statement shows
    # ------------------------------------------------------------------
    def _post_sample(self):
        dev, opr, eq = self._acc("012"), self._acc("072"), self._acc("411")
        move = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.journal.id, "date": "2026-06-30",
            "line_ids": [
                Command.create({"account_id": dev.id, "debit": 1000.0}),
                Command.create({"account_id": opr.id, "credit": 300.0}),
                Command.create({"account_id": eq.id, "credit": 700.0}),
            ]})
        move.action_post()

    def _body(self, xml_bytes):
        root = etree.fromstring(xml_bytes)
        return etree.tostring(root.find("telo"))

    def test_uzpod_and_statement_file_one_document(self):
        """The filing record renders through the statement: same body, and
        the header carries the filing record's own choices."""
        self._post_sample()
        self.company.partner_id.nace_code = "62090"
        uz = self.env["l10n.sk.uzpod"].create({
            "company_id": self.company.id, "size_class": "velka",
            "statement_nature": "mimoriadna", "poznamky_attached": True,
            "date_from": "2026-01-01", "date_to": "2026-12-31"})
        filed = uz._build_xml()
        statement = uz._l10n_sk_statement()
        self.assertEqual(statement.version_id,
                         self.env.ref("l10n_sk_fs.uzpod_v14"))
        self.assertEqual(self._body(filed),
                         self._body(statement._render_xml()))
        h = etree.fromstring(filed).find("hlavicka")
        self.assertEqual([h.findtext("skNace/k%d" % i) for i in (1, 2, 3)],
                         ["62", "09", "0"])
        self.assertEqual(h.findtext("typUzavierky/velka"), "1")
        self.assertEqual(h.findtext("typUzavierky/mimoriadna"), "1")
        self.assertEqual(h.findtext("prilozeneSucasti/poznamky"), "1")
        # whole euros, totals carry brutto and korekcia
        r001 = etree.fromstring(filed).find(".//ucPod1Suvaha/r001")
        self.assertEqual([r001.findtext(s) for s in ("s1", "s2", "s3")],
                         ["1000", "300", "700"])

    def test_an_override_on_the_statement_is_filed(self):
        """What the accountant overrides on screen is what the filing record
        files — the builder used to recompute every row from the ledger."""
        self._post_sample()
        uz = self.env["l10n.sk.uzpod"].create({
            "company_id": self.company.id,
            "date_from": "2026-01-01", "date_to": "2026-12-31"})
        statement = uz._l10n_sk_statement()
        row = statement.line_ids.filtered(lambda line: line.code == "s004")
        self.assertAlmostEqual(row.current_value, 700.0, places=2)
        row.write({"is_overridden": True, "manual_value": 650.0})
        filed = etree.fromstring(uz._build_xml())
        self.assertEqual(filed.findtext(".//ucPod1Suvaha/r004/s3"), "650")

    def test_both_export_paths_take_the_dic_of_a_non_vat_payer(self):
        """Identification is the DIČ: a unit with no IČ DPH still files.

        The statement's export demanded ``company.vat`` and refused a non-VAT
        payer; ``l10n.sk.uzpod`` skipped the check altogether. Both now run
        the same preflight — DIČ or VAT — and both refuse a company with
        neither.
        """
        self._post_sample()
        has_dic = "income_tax_id" in self.company._fields
        self.company.vat = False
        if has_dic:
            self.company.income_tax_id = "2023456787"
            uz = self.env["l10n.sk.uzpod"].create({
                "company_id": self.company.id,
                "date_from": "2026-01-01", "date_to": "2026-12-31"})
            uz._l10n_sk_statement().action_export_xml()
            uz.action_export_xml()
            self.assertEqual(uz.state, "exported")
            root = etree.fromstring(
                base64.b64decode(uz.xml_attachment_id.datas))
            self.assertEqual(root.findtext(".//hlavicka/dic"), "2023456787")
            self.company.income_tax_id = False
        uz = self.env["l10n.sk.uzpod"].create({
            "company_id": self.company.id,
            "date_from": "2026-01-01", "date_to": "2026-12-31"})
        with self.assertRaisesRegex(UserError, "neither a Tax ID"):
            uz.action_export_xml()
        with self.assertRaisesRegex(UserError, "neither a Tax ID"):
            uz._l10n_sk_statement().action_export_xml()

    def test_statement_export_runs_the_kontroly(self):
        """The statement's own Export XML runs the UZPODv14 rules: a sheet
        that does not balance is refused, not filed."""
        self._post_sample()
        uz = self.env["l10n.sk.uzpod"].create({
            "company_id": self.company.id,
            "date_from": "2026-01-01", "date_to": "2026-12-31"})
        statement = uz._l10n_sk_statement()
        self.assertEqual(statement.check_kontroly(), [])
        row = statement.line_ids.filtered(lambda line: line.code == "s004")
        row.write({"is_overridden": True, "manual_value": 650.0})
        statement.action_compute_lines()
        self.assertIn("BS_BALANCE",
                      [v["code"] for v in statement.check_kontroly()])
        with self.assertRaises(UserError):
            statement.action_export_xml()

    def test_totals_are_the_sum_of_the_rounded_rows(self):
        """Whole euros, totals summed from the ROUNDED rows: two rows of 0.60
        file 1 and 1 under a total of 2 — rounding the total on its own would
        file 1 and fail the portal's sum check."""
        dev, sw, eq = self._acc("012"), self._acc("013"), self._acc("411")
        move = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.journal.id, "date": "2026-06-30",
            "line_ids": [
                Command.create({"account_id": dev.id, "debit": 0.6}),
                Command.create({"account_id": sw.id, "debit": 0.6}),
                Command.create({"account_id": eq.id, "credit": 1.2}),
            ]})
        move.action_post()
        uz = self.env["l10n.sk.uzpod"].create({
            "company_id": self.company.id,
            "date_from": "2026-01-01", "date_to": "2026-12-31"})
        root = etree.fromstring(uz._build_xml())
        s3 = {r: int(root.findtext(".//ucPod1Suvaha/%s/s3" % r))
              for r in ("r003", "r004", "r005")}
        self.assertEqual((s3["r004"], s3["r005"]), (1, 1))
        self.assertEqual(s3["r003"], 2)
        codes = [v["code"] for v in uz.check_kontroly(etree.tostring(root))]
        self.assertNotIn("BS_SUCET", codes)
        self.assertNotIn("BS_NETTO", codes)

    def test_an_export_warning_is_kept_on_the_record(self):
        """A non-blocking kontrola (BS_UNMAPPED) is kept on the record, where
        the form shows it as a banner, and returned as a notification."""
        from unittest.mock import patch

        dev, opr, eq = self._acc("012"), self._acc("072"), self._acc("411")
        self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.journal.id,
            "date": "2026-06-30",
            "line_ids": [
                Command.create({"account_id": dev.id, "debit": 1000.0}),
                Command.create({"account_id": opr.id, "credit": 300.0}),
                Command.create({"account_id": eq.id, "credit": 700.0}),
            ]}).action_post()
        self.company.partner_id.nace_code = "62090"
        uz = self.env["l10n.sk.uzpod"].create({
            "company_id": self.company.id,
            "date_from": "2026-01-01", "date_to": "2026-12-31"})
        warning = {"code": "BS_UNMAPPED", "severity": "warning",
                   "desc": "Účty nezachytené v žiadnom riadku výkazu",
                   "detail": "378 1500"}
        with patch.object(type(uz), "check_kontroly",
                          lambda self, xml=None: [warning]):
            action = uz.action_export_xml()
        self.assertEqual(uz.state, "exported")
        self.assertIn("378 1500", uz.cssk_export_warnings or "")
        self.assertEqual(action.get("tag"), "display_notification")
        # the next clean export clears it
        uz.state = "draft"
        with patch.object(type(uz), "check_kontroly",
                          lambda self, xml=None: []):
            self.assertTrue(uz.action_export_xml())
        self.assertFalse(uz.cssk_export_warnings)
