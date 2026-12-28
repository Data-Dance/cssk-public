# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The statutory footprint of a draft: a preview, shown where the company
allows it."""

from unittest.mock import patch

from lxml import etree

from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestFootprintDrafts(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # The titles are matched in English; pin the language so the tests
        # also pass in a database with Slovak or Czech loaded.
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))

    def setUp(self):
        super().setUp()
        self.calls = []

    def _fake_footprint(self, line):
        """One row naming a filing model, and a note of the context the
        contributor was asked under."""
        self.calls.append(line.env.context.get("cssk_footprint_preview"))
        return [{"form": "Test return", "code": "01", "name": "Row 01",
                 "res_model": "account.move"}]

    def _footprint(self, move):
        Line = type(self.env["account.move.line"])
        test = self
        with patch.object(Line, "_cssk_statutory_footprint",
                          lambda line: test._fake_footprint(line)), \
                patch.object(type(move), "_cssk_footprint_filings",
                             lambda m, res_model: m):
            action = move.action_cssk_statutory_footprint()
        return action, self.env[action["res_model"]].browse(action["res_id"])

    def test_the_flag_is_on_by_default(self):
        self.assertTrue(self.env.company.cssk_footprint_on_drafts)
        self.assertTrue(self.env["res.config.settings"].create(
            {}).cssk_footprint_on_drafts)

    def test_a_draft_is_a_preview_without_a_filing(self):
        move = self.init_invoice("out_invoice", amounts=[100.0])
        action, wizard = self._footprint(move)
        self.assertTrue(wizard.is_preview)
        self.assertIn("preview", action["name"])
        self.assertEqual(wizard.line_ids.mapped("code"), ["01"])
        self.assertFalse(wizard.line_ids.filing_res_model)
        self.assertFalse(wizard.line_ids.filing_name)
        self.assertTrue(self.calls)
        self.assertTrue(all(self.calls))

    def test_a_draft_keeps_a_filing_its_contributor_names(self):
        """A document reset to draft can still be on a declaration made
        before; a contributor that names it keeps the link."""
        move = self.init_invoice("out_invoice", amounts=[100.0])
        Line = type(self.env["account.move.line"])
        with patch.object(Line, "_cssk_statutory_footprint", lambda line: [
                {"form": "Declaration", "code": "2026-11", "name": "",
                 "res_model": "account.move", "res_id": move.id}]):
            action = move.action_cssk_statutory_footprint()
        row = self.env[action["res_model"]].browse(action["res_id"]).line_ids
        self.assertEqual((row.filing_res_model, row.filing_res_id),
                         ("account.move", move.id))

    def test_a_posted_document_is_no_preview_and_resolves_its_filing(self):
        move = self.init_invoice("out_invoice", amounts=[100.0], post=True)
        action, wizard = self._footprint(move)
        self.assertFalse(wizard.is_preview)
        self.assertNotIn("preview", action["name"])
        self.assertEqual(wizard.line_ids.filing_res_model, "account.move")
        self.assertEqual(wizard.line_ids.filing_res_id, move.id)
        self.assertFalse(any(self.calls))
        self.assertEqual(set(self.calls), {None})  # the key is not even set

    def test_the_flag_off_refuses_a_draft_but_not_a_posted_document(self):
        self.env.company.cssk_footprint_on_drafts = False
        draft = self.init_invoice("in_invoice", amounts=[100.0])
        with self.assertRaises(UserError):
            draft.action_cssk_statutory_footprint()
        posted = self.init_invoice("in_invoice", amounts=[100.0], post=True)
        self.assertFalse(self._footprint(posted)[1].is_preview)

    def test_a_cancelled_document_has_none(self):
        move = self.init_invoice("out_invoice", amounts=[100.0])
        move.button_cancel()
        with self.assertRaises(UserError):
            move.action_cssk_statutory_footprint()

    def test_the_button_follows_the_flag(self):
        arch = etree.fromstring(self.env["account.move"].get_view(
            self.env.ref("account.view_move_form").id, "form")["arch"])
        button, = arch.xpath(
            "//button[@name='action_cssk_statutory_footprint']")
        self.assertEqual(
            button.get("invisible"),
            "not (state == 'posted' or state == 'draft' and "
            "cssk_footprint_on_drafts)")
        self.assertTrue(arch.xpath("//field[@name='cssk_footprint_on_drafts']"))
