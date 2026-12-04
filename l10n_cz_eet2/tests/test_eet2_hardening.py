# -*- coding: utf-8 -*-
"""The send path as a sequence that survives a lost transaction: one sender
per message, the attempt counted before the request leaves, the answer checked
against what was sent, a short retry cadence, and certificate warnings."""
import base64
import datetime
from datetime import timedelta
from unittest.mock import patch

import requests
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

from odoo import fields
from odoo.tests.common import TransactionCase

from ..lib import eet2_client
from .test_eet2_client import _throwaway_p12, gateway_accepts

POK = "b3a09b52-7c87-4014-a496-4c7a53cf9125-ff"


def _result(**kw):
    return eet2_client.SendResult(eet2_client.Odpoved(**kw), b"<r/>", "xgtid")


def _p12_with_policy(oid, cn="CZ00000019", password=b"pw"):
    """A throwaway certificate carrying one certificatePolicies identifier."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COUNTRY_NAME, "CZ"),
                      x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    start = datetime.datetime(2026, 7, 1, tzinfo=datetime.timezone.utc)
    cert = (x509.CertificateBuilder()
            .subject_name(name).issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(start)
            .not_valid_after(start + datetime.timedelta(days=366))
            .add_extension(x509.CertificatePolicies([
                x509.PolicyInformation(x509.ObjectIdentifier(oid), None)]),
                critical=False)
            .sign(key, hashes.SHA256()))
    return base64.b64encode(pkcs12.serialize_key_and_certificates(
        b"eet", key, cert, None, serialization.BestAvailableEncryption(password)))


class TestEet2Hardening(TransactionCase):
    _PATCH = "odoo.addons.l10n_cz_eet2.lib.eet2_client.send"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Warning texts are matched below: keep them in the source language.
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.company = cls.env.company
        p12, _pw = _throwaway_p12(b"pw")
        cls.cert = cls.env["l10n.cz.eet2.certificate"].create({
            "name": "test", "company_id": cls.company.id,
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
        # The tests count what the scheduled job sends: messages a database
        # already has queued must not be among them.
        cls.Tx.search([("state", "in", ("to_send", "sending", "retry", "error"))]).write(
            {"next_attempt": fields.Datetime.now() + timedelta(days=30)})

    def _new_tx(self, **kw):
        vals = dict(id_pokl="P1", porad_cis="1",
                    dat_trzby=fields.Datetime.now(), celk_trzba=100.0)
        vals.update(kw)
        return self.Tx.create_from_values(self.company, **vals)

    # --- one sender, counted before it leaves ---------------------------
    def test_attempt_is_recorded_before_the_request_leaves(self):
        """What the gateway may already have must be on record when the
        request goes out: counted, parked for the scheduled job, with its XML."""
        tx = self._new_tx()
        seen = {}

        def gateway(envelope, **kw):
            seen.update(count=tx.attempt_count, state=tx.state,
                        next_attempt=tx.next_attempt, xml=tx.request_xml,
                        uuid=tx.uuid_zpravy)
            return _result(pok=POK, test=True, uuid_zpravy=tx.uuid_zpravy)

        before = fields.Datetime.now()
        with patch(self._PATCH, side_effect=gateway):
            self.assertEqual(tx._send(), "sent")
        self.assertEqual(seen["count"], 1)
        self.assertEqual(seen["state"], "sending")
        self.assertGreater(seen["next_attempt"], before + timedelta(seconds=30))
        self.assertIn(seen["uuid"], seen["xml"])
        self.assertEqual(tx.state, "accepted")
        self.assertEqual(tx.attempt_count, 1)
        self.assertTrue(tx.prvni_zaslani)

    def test_a_lost_answer_makes_the_next_try_a_repeat(self):
        """The state the pre-send commit leaves behind when the worker dies
        after the gateway answered: the scheduled job resends as a repeat."""
        tx = self._new_tx()
        tx._enqueue()
        # what ``_send`` commits before the request, and nothing after it
        tx.write({"attempt_count": 1, "state": "sending",
                  "next_attempt": fields.Datetime.now() + timedelta(seconds=60)})
        with patch(self._PATCH, side_effect=gateway_accepts()) as send:
            self.assertEqual(tx._send(), "busy", "on the wire: nobody else sends it")
            self.Tx._cron_send_pending()
            self.assertFalse(send.called)
            tx.next_attempt = fields.Datetime.now() - timedelta(seconds=1)
            self.Tx._cron_send_pending()
        self.assertEqual(tx.state, "accepted")
        self.assertIn(b'prvni_zaslani="false"', send.call_args.args[0])

    def test_final_states_are_never_sent_again(self):
        tx = self._new_tx()
        with patch(self._PATCH, side_effect=gateway_accepts()) as send:
            tx._send()
            self.assertEqual(tx._send(), "skipped")
            tx.action_send()
            self.assertEqual(send.call_count, 1, "an accepted sale is not resent")
        rejected = self._new_tx(porad_cis="2")
        with patch(self._PATCH, return_value=_result(chyba_kod=4, chyba_text="sig")) as send:
            rejected._send()
            self.assertEqual(rejected._send(), "skipped")
            self.assertEqual(send.call_count, 1, "a rejected one goes through Requeue")
            rejected.action_requeue()
            self.assertEqual(rejected._send(), "sent")
            self.assertIn(b'prvni_zaslani="false"', send.call_args.args[0])

    def test_enqueue_wakes_the_scheduled_job(self):
        cron = self.env.ref("l10n_cz_eet2.ir_cron_eet2_send_pending")
        Trigger = self.env["ir.cron.trigger"].sudo()
        before = Trigger.search_count([("cron_id", "=", cron.id)])
        tx = self._new_tx()
        tx._enqueue(delay=15)
        self.assertEqual(tx.state, "to_send")
        self.assertGreater(tx.next_attempt, fields.Datetime.now() + timedelta(seconds=10))
        self.assertEqual(Trigger.search_count([("cron_id", "=", cron.id)]), before + 1)
        # not yet due: the job leaves it alone
        with patch(self._PATCH, side_effect=gateway_accepts()) as send:
            self.Tx._cron_send_pending()
        self.assertFalse(send.called)

    # --- the answer -----------------------------------------------------
    def test_answer_to_another_message_is_not_taken(self):
        tx = self._new_tx()
        other = "11111111-2222-4333-8444-555555555555"
        with patch(self._PATCH, return_value=_result(pok=POK, test=True, uuid_zpravy=other)):
            self.assertEqual(tx._send(), "sent")
        self.assertEqual(tx.state, "retry", "the sale is still owed")
        self.assertFalse(tx.pok)
        self.assertIn(other, tx.chyba_text)
        self.assertTrue(tx.response_xml)

    def test_confirmation_must_name_its_message(self):
        """Interface description 3.4.2: a confirmation carries uuid_zpravy; an
        error message (3.5.2) need not."""
        tx = self._new_tx()
        with patch(self._PATCH, return_value=_result(pok=POK, test=True)):
            tx._send()
        self.assertEqual(tx.state, "retry")
        self.assertFalse(tx.pok)
        rejected = self._new_tx(porad_cis="2")
        with patch(self._PATCH, return_value=_result(chyba_kod=4, chyba_text="sig")):
            rejected._send()
        self.assertEqual(rejected.state, "rejected", "an error without the echo is still an error")

    def test_timestamps_do_not_depend_on_who_sends(self):
        """The cashier sends first and the scheduled job repeats: the Data
        block has to be the same text for both."""
        self.company.partner_id.tz = "Europe/Prague"
        tx = self._new_tx(dat_trzby=fields.Datetime.to_datetime("2027-01-08 20:19:40"))
        cashier = tx.with_context(tz="Asia/Tokyo")._prepare_trzba()
        job = tx.with_context(tz=False)._prepare_trzba()
        self.assertEqual(cashier.dat_trzby, "2027-01-08T21:19:40+01:00")
        self.assertEqual(job.dat_trzby, cashier.dat_trzby)
        self.company.partner_id.tz = False
        self.assertEqual(tx._prepare_trzba().dat_trzby, "2027-01-08T21:19:40+01:00")

    def test_echoed_uuid_matches_whatever_the_case(self):
        tx = self._new_tx()

        def gateway(envelope, **kw):
            return _result(pok=POK, test=True, uuid_zpravy=tx.uuid_zpravy.upper())

        with patch(self._PATCH, side_effect=gateway):
            tx._send()
        self.assertEqual(tx.state, "accepted")
        self.assertEqual(tx.pok, POK)

    def test_test_flag_on_a_production_message_is_not_an_acceptance(self):
        tx = self._new_tx(environment="production")
        with patch(self._PATCH, side_effect=gateway_accepts()):
            tx._send()
        self.assertEqual(tx.state, "retry")
        self.assertFalse(tx.pok)
        self.assertIn("non-production", tx.chyba_text)
        playground = self._new_tx(porad_cis="2")
        with patch(self._PATCH, side_effect=gateway_accepts()):
            playground._send()
        self.assertEqual(playground.state, "accepted")

    # --- cadence ---------------------------------------------------------
    def test_backoff_is_short_and_capped_at_five_minutes(self):
        tx = self._new_tx()
        expected = {1: 30, 2: 60, 3: 120, 4: 240, 5: 300, 6: 300, 500: 300}
        for attempts, seconds in expected.items():
            tx.attempt_count = attempts
            self.assertEqual(tx._backoff_delay(), timedelta(seconds=seconds), attempts)
        late = self._new_tx(porad_cis="2",
                            dat_trzby=fields.Datetime.now() - timedelta(hours=60))
        late.attempt_count = 40
        self.assertEqual(late._backoff_delay(), timedelta(seconds=300),
                        "the cadence does not slow down after the 48 h line")

    def test_unreachable_gateway_is_probed_with_one_message(self):
        first, second, third = (self._new_tx(porad_cis=str(n)) for n in (1, 2, 3))
        (first + second + third)._enqueue()
        with patch(self._PATCH, side_effect=requests.ConnectionError("down")) as send:
            self.Tx._cron_send_pending()
            self.assertEqual(send.call_count, 1, "one probe, not the whole queue")
        states = (first + second + third).mapped("state")
        self.assertEqual(sorted(states), ["retry", "to_send", "to_send"])
        with patch(self._PATCH, side_effect=gateway_accepts()) as send:
            self.Tx._cron_send_pending()
            self.assertEqual(send.call_count, 2, "the untried ones go at once")

    def test_other_transport_failures_do_not_hold_the_queue(self):
        first, second = (self._new_tx(porad_cis=str(n)) for n in (1, 2))
        (first + second)._enqueue()
        with patch(self._PATCH, side_effect=ValueError("garbled answer")) as send:
            self.Tx._cron_send_pending()
            self.assertEqual(send.call_count, 2)

    # --- certificate warnings ---------------------------------------------
    def test_policy_environment_is_read_from_the_certificate(self):
        Cert = self.env["l10n.cz.eet2.certificate"]
        playground = Cert.create({
            "name": "pg", "company_id": self.company.id, "environment": "playground",
            "p12_file": _p12_with_policy("1.2.203.19122063.10.2.102.0.1"),
            "password": "pw"})
        self.assertEqual(playground.policy_environment, "playground")
        self.assertFalse(playground.config_warning)
        playground.environment = "production"
        self.assertIn("issued for", playground.config_warning)
        unknown = Cert.create({
            "name": "x", "company_id": self.company.id, "environment": "production",
            "p12_file": _p12_with_policy("1.3.6.1.4.1.99999.1"), "password": "pw"})
        self.assertFalse(unknown.policy_environment)
        self.assertFalse(unknown.config_warning, "an unknown policy warns about nothing")
        self.assertFalse(self.cert.policy_environment, "no policy extension at all")

    def test_selected_certificate_warns_about_taxpayer_and_environment(self):
        self.assertFalse(self.cert.config_warning)
        self.company.l10n_cz_eet2_eic_popl = "CZ12345678"
        self.assertIn("CZ12345678", self.cert.config_warning)
        self.assertIn("CZ00000019", self.cert.config_warning)
        self.company.l10n_cz_eet2_eic_popl = "CZ00000019"
        self.company.l10n_cz_eet2_environment = "production"
        self.assertIn("The company sends to", self.cert.config_warning)
        settings = self.env["res.config.settings"].create({})
        self.assertEqual(settings.l10n_cz_eet2_certificate_warning,
                        self.cert.config_warning)
        # a certificate the company does not use is not judged against it
        spare = self.cert.copy({"name": "spare"})
        self.assertFalse(spare.config_warning)
