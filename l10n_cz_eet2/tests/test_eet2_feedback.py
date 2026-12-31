# -*- coding: utf-8 -*-
"""Findings of a customer's 17.0 test on Odoo.sh (December 2026)."""
import base64
from unittest.mock import patch

import requests

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests.common import TransactionCase, new_test_user

from ..lib import eet2_client
from .test_eet2_client import _throwaway_p12, gateway_accepts


class _OldCryptographyCert:
    """An ``x509.Certificate`` as ``cryptography`` < 42 shows it: no
    ``not_valid_*_utc``. Odoo pins 3.4.8 for Python < 3.12."""

    def __init__(self, cert):
        self._cert = cert

    def __getattr__(self, name):
        if name in ("not_valid_before_utc", "not_valid_after_utc"):
            raise AttributeError(name)
        return getattr(self._cert, name)


class TestEet2Feedback(TransactionCase):
    _PATCH = "odoo.addons.l10n_cz_eet2.lib.eet2_client.send"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.company = cls.env.company
        p12, _pw = _throwaway_p12(b"pw")
        cls.cert = cls.env["l10n.cz.eet2.certificate"].create({
            "name": "feedback", "company_id": cls.company.id,
            "environment": "playground",
            "p12_file": base64.b64encode(p12), "password": "pw",
        })
        cls.company.write({
            "l10n_cz_eet2_enabled": True,
            "l10n_cz_eet2_environment": "playground",
            "l10n_cz_eet2_eic_popl": "CZ00000019",
            "l10n_cz_eet2_id_jednotky": 303,
            "l10n_cz_eet2_certificate_id": cls.cert.id,
        })
        cls.Tx = cls.env["l10n.cz.eet2.transaction"]

    def test_certificate_dates_without_the_utc_attributes(self):
        """cryptography 3.4.8 has only the naive-UTC not_valid_before/after."""
        real = eet2_client.Certificate
        expected = (self.cert.valid_from, self.cert.valid_to)
        self.cert.write({"valid_from": False, "valid_to": False})

        def old_certificate(*args, **kw):
            loaded = real(*args, **kw)
            loaded.cert = _OldCryptographyCert(loaded.cert)
            return loaded

        with patch.object(eet2_client, "Certificate", side_effect=old_certificate):
            self.cert._load_metadata()
        self.assertEqual((self.cert.valid_from, self.cert.valid_to), expected)
        self.assertTrue(self.cert.valid_to)

    def test_verification_is_not_retried(self):
        """A verification-mode message records no sale: one try, then error."""
        with patch(self._PATCH, side_effect=requests.ConnectionError("reset by peer")):
            tx = self.cert._send_verification()
        self.assertEqual(tx.state, "error")
        self.assertFalse(tx.next_attempt)
        self.assertFalse(tx.is_overdue)
        self.assertIn("reset by peer", tx.chyba_text)
        tx.action_requeue()
        self.assertEqual(tx.state, "error", "a test is repeated by testing again")
        with patch(self._PATCH, side_effect=gateway_accepts()) as send:
            self.Tx._cron_send_pending()
        sent = [c.args[0] for c in send.call_args_list]
        self.assertFalse([x for x in sent if tx.uuid_zpravy.encode() in x])

    def test_verification_temporary_error_is_not_retried(self):
        answer = eet2_client.SendResult(
            eet2_client.Odpoved(chyba_kod=-1, chyba_text="Docasna technicka chyba"), b"")
        with patch(self._PATCH, return_value=answer):
            tx = self.cert._send_verification()
        self.assertEqual(tx.state, "error")
        self.assertFalse(tx.next_attempt)

    def test_a_sale_is_still_retried(self):
        tx = self.Tx.create_from_values(
            self.company, id_pokl="P1", porad_cis="1",
            dat_trzby=fields.Datetime.now(), celk_trzba=10.0)
        with patch(self._PATCH, side_effect=requests.ConnectionError("reset")):
            tx._send()
        self.assertEqual(tx.state, "retry")
        self.assertTrue(tx.next_attempt)

    def test_verification_needs_a_unit_id(self):
        self.company.l10n_cz_eet2_id_jednotky = 0
        with patch(self._PATCH) as send, self.assertRaises(UserError):
            self.cert._send_verification()
        self.assertFalse(send.called)

    def test_certificate_secrets_are_the_managers_alone(self):
        """Every invoicing user holds the EET 2.0 user group and reads the
        certificate model; the key and its password must not come with it."""
        clerk = new_test_user(
            self.env, login="eet2_clerk", groups="account.group_account_invoice")
        self.assertTrue(clerk.has_group("l10n_cz_eet2.group_eet2_user"))
        self.assertFalse(clerk.has_group("l10n_cz_eet2.group_eet2_manager"))
        cert = self.cert.with_user(clerk)
        self.assertEqual(cert.read(["name"])[0]["name"], "feedback")
        for field in ("p12_file", "password"):
            with self.assertRaises(AccessError):
                cert.read([field])
        self.assertNotIn("p12_file", cert.read()[0])
        self.assertNotIn("password", cert.read()[0])
        manager = new_test_user(
            self.env, login="eet2_manager", groups="l10n_cz_eet2.group_eet2_manager")
        self.assertEqual(
            self.cert.with_user(manager).read(["password"])[0]["password"], "pw")

    def test_a_user_without_the_secrets_still_sends(self):
        """Signing reads the key as superuser: the sale of a user who may not
        read it is sent all the same."""
        clerk = new_test_user(
            self.env, login="eet2_sender", groups="account.group_account_invoice")
        self.assertTrue(self.cert.with_user(clerk)._get_cert().cert)
