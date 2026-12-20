# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Účetní závěrka as one PDF: what it refuses, what it prints."""

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged

from ..models.l10n_cz_fs_filing import _scaled
from .test_cz_fs import TestCzFs


@tagged("post_install", "-at_install")
class TestCzFsFiling(TestCzFs):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company.write({
            "street": "Diabasová 1141/11", "zip": "155 00",
            "city": "Praha 13", "company_registry": "25663585",
            "trade_registry": "C 12345 vedená u Městského soudu v Praze"})
        # 2 345 678 more on the bank against equity, so that thousands show.
        equity = cls._acc(cls, "411%")
        bank = cls._acc(cls, "221%")
        cls.env["account.move"].create({
            "move_type": "entry", "journal_id": cls.misc.id,
            "date": "2025-03-31", "line_ids": [
                Command.create({"account_id": bank.id, "debit": 2345678.0}),
                Command.create({"account_id": equity.id,
                                "credit": 2345678.0}),
            ]}).action_post()

    def _filing(self, **vals):
        bs = self._statement(self.env.ref(
            "l10n_cz_fs.rozvaha_full_version_2025"))
        pl = self._statement(self.env.ref(
            "l10n_cz_fs.vysledovka_full_version_2025"))
        return self.env["l10n.cz.fs.filing"].create(dict({
            "company_id": self.company.id,
            "date_from": "2025-01-01", "date_to": "2025-12-31",
            "balance_sheet_id": bs.id, "profit_loss_id": pl.id,
            "legal_form": "společnost s ručením omezeným",
            "business": "Velkoobchod a maloobchod",
            "compiled_on": "2026-03-20", "signatory": "Jana Nováková",
            "signatory_position": "jednatelka",
            "average_employees": 4.5,
            "note_valuation": "Zásoby se oceňují pořizovacími cenami.",
        }, **vals))

    def test_rounding_is_half_away_from_zero(self):
        self.assertEqual(_scaled(2500.0, 1000), 3)
        self.assertEqual(_scaled(-2500.0, 1000), -3)
        self.assertEqual(_scaled(1499.99, 1000), 1)
        self.assertEqual(_scaled(1500000.0, 1000000), 2)

    def test_the_heading_is_proposed_from_the_company(self):
        filing = self.env["l10n.cz.fs.filing"].create({
            "company_id": self.company.id,
            "date_from": "2025-01-01", "date_to": "2025-12-31"})
        self.assertEqual(filing.register_entry,
                         "C 12345 vedená u Městského soudu v Praze")
        self.assertIn("31.12.2025", filing.name)
        self.assertEqual(
            self._filing().register_entry,
            "C 12345 vedená u Městského soudu v Praze",
            "proposed also when other heading fields are given")
        filing.register_entry = "B 1 vedená u Krajského soudu v Brně"
        filing.note_other = "x"
        self.assertEqual(filing.register_entry,
                         "B 1 vedená u Krajského soudu v Brně",
                         "what was typed stays")

    def test_rozvaha_is_two_tables_in_thousands(self):
        filing = self._filing()
        assets, liabilities = filing._rows(filing.balance_sheet_id)
        self.assertEqual(assets["title"], "AKTIVA")
        self.assertEqual(assets["columns"],
                         ["Brutto", "Korekce", "Netto",
                          "Minulé období netto"])
        self.assertEqual(liabilities["title"], "PASIVA")
        self.assertEqual(len(liabilities["columns"]), 2)
        self.assertEqual(assets["rows"][0]["name"], "AKTIVA CELKEM")
        # bank 2 000 + 2 345 678 = 2 347 678 -> 2 348 thousand
        self.assertEqual(assets["rows"][0]["values"], [2348, 0, 2348, 0])
        self.assertEqual(liabilities["rows"][0]["values"][0], 2348)
        self.assertFalse(filing._balance_difference())
        names = [row["name"] for row in assets["rows"]]
        self.assertFalse([n for n in names if n.startswith("PASIVA")])
        self.assertEqual(filing._units_label(), "v celých tisících CZK")

    def test_other_statements_are_one_table(self):
        filing = self._filing()
        (table,) = filing._rows(filing.profit_loss_id)
        self.assertFalse(table["title"])
        self.assertEqual(table["columns"], ["Běžné období", "Minulé období"])
        self.assertEqual(len(table["rows"]),
                         len(filing.profit_loss_id.line_ids))

    def test_the_pdf_is_made_and_kept(self):
        filing = self._filing()
        action = filing.action_print_pdf()
        attachment = filing.pdf_attachment_id
        self.assertTrue(attachment)
        self.assertEqual(attachment.mimetype, "application/pdf")
        self.assertEqual(attachment.name, "ucetni_zaverka_25663585_20251231.pdf")
        self.assertIn(str(attachment.id), action["url"])
        first = attachment.id
        filing.action_print_pdf()
        self.assertNotEqual(filing.pdf_attachment_id.id, first)
        self.assertFalse(self.env["ir.attachment"].browse(first).exists(),
                         "the earlier PDF is replaced, not kept beside")

    def test_the_html_carries_what_the_law_lists(self):
        filing = self._filing(in_liquidation=True)
        html = self.env["ir.actions.report"]._render_qweb_html(
            "l10n_cz_fs.report_l10n_cz_fs_filing", filing.ids)[0].decode()
        for expected in (
                "Účetní závěrka", "Rozvaha", "Výkaz zisku a ztráty",
                "Příloha v účetní závěrce", "25663585",
                "C 12345 vedená u Městského soudu v Praze",
                "společnost s ručením omezeným", "v likvidaci",
                "Velkoobchod a maloobchod", "Diabasová 1141/11",
                "v celých tisících CZK", "AKTIVA CELKEM", "2 348",
                "Zásoby se oceňují pořizovacími cenami.",
                "Oceňování majetku a závazků", "4,5",
                "Podpisový záznam", "Jana Nováková", "jednatelka"):
            self.assertIn(expected, html)
        self.assertGreaterEqual(html.count("v celých tisících CZK"), 4,
                                "the units head every part (§ 4 odst. 9)")
        self.assertNotIn("Přehled o peněžních tocích", html)
        self.assertNotIn("Události po rozvahovém dni", html,
                         "a note nobody wrote is not printed as a heading")

    def test_what_is_refused(self):
        filing = self._filing()
        cases = (
            ({"profit_loss_id": False}, "one whole"),
            ({"legal_form": False}, "Právní forma"),
            ({"business": "  "}, "Předmět podnikání"),
            ({"signatory": False}, "Podpisový záznam"),
            ({"compiled_on": "2025-12-30"}, "before the rozvahový den"),
            ({"units": "million"}, "10 000 000 000"),
            ({"date_to": "2025-11-30"}, "is for"),
        )
        original = filing.read(
            ["profit_loss_id", "legal_form", "business", "signatory",
             "compiled_on", "units", "date_to"], load=False)[0]
        for vals, message in cases:
            with self.subTest(vals=vals):
                filing.write(vals)
                with self.assertRaisesRegex(UserError, message):
                    filing.action_print_pdf()
                filing.write({key: original[key] for key in vals})

    def test_a_statement_not_computed_is_refused(self):
        filing = self._filing()
        draft = self.env["cssk.fs.statement"].create({
            "company_id": self.company.id,
            "version_id": self.env.ref(
                "l10n_cz_fs.rozvaha_full_version_2025").id,
            "date_from": "2025-01-01", "date_to": "2025-12-31"})
        filing.balance_sheet_id = draft
        with self.assertRaisesRegex(UserError, "not computed"):
            filing.action_print_pdf()

    def test_a_rozvaha_that_does_not_balance_is_not_printed(self):
        filing = self._filing()
        line = filing.balance_sheet_id.line_ids.filtered(
            lambda l: l.code == "PASIVA")
        line.current_value += 5000.0
        self.assertEqual(filing._balance_difference(), -5)
        with self.assertRaisesRegex(UserError, "differ"):
            filing.action_print_pdf()
