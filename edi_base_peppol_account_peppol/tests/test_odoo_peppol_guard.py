"""Odoo's own Peppol registration, for a company that e-invoices through an
EDI provider."""

from contextlib import ExitStack
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests import Form
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestOdooPeppolGuard(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        sk = cls.env.ref("base.sk")
        cls.company = cls.env["res.company"].create({
            "name": "guard_sk", "country_id": sk.id,
            "peppol_send_enabled": True})
        cls.env = cls.env(context=dict(
            cls.env.context, allowed_company_ids=[cls.company.id]))
        cls.company = cls.company.with_env(cls.env)

    def setUp(self):
        super().setUp()
        # One transport, named, whatever the test database has installed.
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(
            type(self.env["account.move"]), "_peppol_transports",
            lambda self: ["guardtest"]))
        stack.enter_context(patch.object(
            type(self.env["edi.message"]), "_selection_provider",
            lambda self: [("guardtest", "Guard Transport")]))

    def _refused(self):
        return self.assertRaisesRegex(UserError, "Guard Transport")

    def test_the_settings_button_answers_with_a_notification(self):
        settings = self.env["res.config.settings"].create({})
        self.assertIn("Guard Transport", settings.peppol_edi_guard_message)
        action = settings.action_open_peppol_form()
        self.assertEqual(action["tag"], "display_notification")
        self.assertIn("Guard Transport", action["params"]["message"])
        self.assertIn("context", action, "callers add to the action's context")

    def test_with_the_switch_off_odoo_registration_opens(self):
        self.company.peppol_send_enabled = False
        settings = self.env["res.config.settings"].create({})
        self.assertFalse(settings.peppol_edi_guard_message)
        action = settings.action_open_peppol_form()
        self.assertEqual(action.get("res_model"), "peppol.registration")

    def test_the_note_follows_an_unsaved_toggle_of_the_switch(self):
        with Form(self.env["res.config.settings"]) as settings:
            self.assertTrue(settings.peppol_edi_guard_message)
            settings.peppol_send_enabled = False
            self.assertFalse(settings.peppol_edi_guard_message)
            settings.peppol_send_enabled = True
            self.assertTrue(settings.peppol_edi_guard_message)
            settings.peppol_send_enabled = True  # leave it as it was

    def test_a_wizard_without_a_company_guards_the_current_one(self):
        wizard = self.env["peppol.registration"].new({})
        wizard.company_id = False
        with self._refused():
            wizard.button_register_peppol_participant()

    def test_without_a_transport_odoo_registration_opens(self):
        with patch.object(type(self.env["account.move"]), "_peppol_transports",
                          lambda self: []):
            self.assertFalse(self.company._peppol_edi_guard_message())
            action = self.env["peppol.registration"]._action_open_peppol_form()
        self.assertEqual(action.get("res_model"), "peppol.registration")

    def test_every_way_of_registering_is_refused(self):
        with self._refused():
            self.env["account_edi_proxy_client.user"]._register_proxy_user(
                self.company, "peppol", "test")
        with self._refused():
            self.env["peppol.registration"]._create_connection(
                "0245:2020000004", "uuid", self.company)
        wizard = self.env["peppol.registration"].new({"company_id": self.company.id})
        with self._refused():
            wizard.button_register_peppol_participant()
        user = self.env["account_edi_proxy_client.user"].new({
            "company_id": self.company.id, "proxy_type": "peppol"})
        with self._refused():
            user._peppol_register_sender_as_receiver()

    def test_the_send_dialog_prompt_does_not_open_the_wizard(self):
        moves = self.env["account.move"].new({
            "move_type": "out_invoice", "company_id": self.company.id})
        action = self.env["account.move.send"].action_what_is_peppol_activate(moves)
        self.assertEqual(action["tag"], "display_notification")

    def test_the_send_dialog_drops_odoo_activation_prompts(self):
        moves = self.env["account.move"].new({
            "move_type": "out_invoice", "company_id": self.company.id})
        prompts = {
            "account_peppol_what_is_peppol": {"message": "x"},
            "account_peppol_partner_want_peppol": {"message": "y"},
            "kept": {"message": "z"},
        }
        alerts = self._alerts_through_bridge(moves, prompts)
        self.assertEqual(set(alerts), {"kept"})
        self.company.peppol_send_enabled = False
        self.assertEqual(set(self._alerts_through_bridge(moves, prompts)), set(prompts))

    def _alerts_through_bridge(self, moves, prompts):
        """The bridge's _get_alerts over a parent that returns ``prompts``:
        core's alerts depend on the country and the partner's Peppol state."""
        from odoo.addons.edi_base_peppol_account_peppol.models import (
            account_move_send as bridge)
        Send = self.env.registry["account.move.send"]
        above = Send.__mro__[Send.__mro__.index(bridge.AccountMoveSend) + 1]
        with patch.object(above, "_get_alerts", lambda self, m, d: dict(prompts),
                          create=True):
            return bridge.AccountMoveSend._get_alerts(
                self.env["account.move.send"], moves, {})
