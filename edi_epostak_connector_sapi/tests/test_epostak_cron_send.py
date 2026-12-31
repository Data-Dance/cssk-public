"""A cron run sends each queued document on its own (cssk-public#6).

The connector's failure bookkeeping was written for a job: it rolls the cursor
back and records the outcome on a second one. Under the cron that cursor is
the run's own, so one failure undid every document already sent and parked a
retryable failure in ``error``. HTTP is faked at the session; nothing leaves.

A test cursor cannot show the damage itself: its rollback and its "separate"
cursor both stay inside the test's own transaction. So the invariant is pinned
where it lives — under the cron the connector never takes the out-of-job path
that rolls back — and the outcome is checked as the cron records it.
"""

import json
from unittest.mock import patch

import requests

from odoo.tests import tagged
from odoo.tests.common import TransactionCase

US = "2020999999"
CUSTOMER = "2021888888"

UBL = (
    '<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" '
    'xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" '
    'xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">'
    '<cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0</cbc:CustomizationID>'
    '<cbc:ProfileID>urn:fdc:peppol.eu:2017:poacc:billing:01:1.0</cbc:ProfileID>'
    '<cbc:ID>{doc_id}</cbc:ID><cbc:IssueDate>2026-10-20</cbc:IssueDate>'
    '<cac:AccountingSupplierParty><cac:Party><cbc:EndpointID schemeID="0245">' + US + '</cbc:EndpointID></cac:Party></cac:AccountingSupplierParty>'
    '<cac:AccountingCustomerParty><cac:Party><cbc:EndpointID schemeID="0245">' + CUSTOMER + '</cbc:EndpointID></cac:Party></cac:AccountingCustomerParty>'
    '</Invoice>'
)


def _response(status, body):
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(body).encode()
    response.encoding = "utf-8"
    return response


ACCEPTED = (202, {"providerDocumentId": "P"})
UNAVAILABLE = (503, {"error": {"code": "UNAVAILABLE", "message": "try later",
                               "retryable": True}})
REJECTED = (422, {"error": {"code": "SAPI-DOC-001", "message": "malformed",
                            "retryable": False}})


# post_install: ePošťák registers itself for cron dispatch in _register_hook,
# which runs after the at-install tests.
@tagged("post_install", "-at_install")
class TestEpostakCronSend(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        icp = cls.env["ir.config_parameter"].sudo()
        icp.set_param("epostak.mode", "sandbox")
        cls.env.company.sudo().write({
            "epostak_sandbox_client_id": "c1",
            "epostak_sandbox_client_secret": "fake",
        })
        cls.env.company.partner_id.write(
            {"peppol_eas": "0245", "peppol_endpoint": US})

    def _queued(self, count):
        messages = self.env["edi.message"]
        for n in range(1, count + 1):
            message = self.env["edi.message"].create({
                "name": "DOC%d.xml" % n, "direction": "out",
                "provider": "epostak", "doc_family": "peppol",
                "state": "queued", "company_id": self.env.company.id,
            })
            message._store_xml(UBL.format(doc_id="DOC%d" % n))
            messages |= message
        return messages

    def _send(self, answers, call):
        """Run ``call`` against faked HTTP ``answers``; return the messages
        whose failure was written outside the transaction (the job path)."""
        answers = list(answers)
        stamped = []

        def send(session, request, **kwargs):
            if request.url.split("?")[0].endswith("/auth/token"):
                return _response(200, {"access_token": "t", "expires_in": 900})
            return _response(*answers.pop(0))

        def write_outside_job(message, vals, rollback_first=True):
            stamped.append(message.name)
            return True

        with patch("requests.sessions.Session.send", send), \
                patch.object(type(self.env["edi.message"]), "_write_outside_job",
                             write_outside_job):
            call()
        self.assertFalse(answers, "every document was attempted")
        return stamped

    def _run_cron(self, *answers):
        stamped = self._send(answers, self.env["edi.message"]._cron_send_queued)
        self.assertFalse(
            stamped, "under the cron, the job-path stamp rolls back the run itself")

    def test_a_transient_failure_neither_undoes_nor_blocks_the_rest(self):
        first, second, third = self._queued(3)
        self._run_cron(ACCEPTED, UNAVAILABLE, ACCEPTED)
        self.assertEqual(first.state, "sent", "accepted, so it must not go out again")
        self.assertEqual(second.state, "queued", "a 503 is tried again next run")
        self.assertEqual(second.blocking_level, "warning")
        self.assertIn("503", second.error_message)
        self.assertEqual(third.state, "sent")

    def test_a_permanent_failure_is_parked_alone(self):
        first, second, third = self._queued(3)
        self._run_cron(ACCEPTED, REJECTED, ACCEPTED)
        self.assertEqual(
            (first.state, second.state, third.state), ("sent", "error", "sent"))
        self.assertIn("malformed", second.error_message)

    def test_a_job_still_records_its_failure_outside_the_transaction(self):
        """The job path is unchanged: its runner rolls the cursor back around
        the raise, so the failure must be written where that cannot reach."""
        from odoo.addons.edi_base.exceptions import RetryableJobError

        (message,) = self._queued(1)
        connector = self.env["epostak.connector"]

        def call():
            with self.assertRaises(RetryableJobError):
                connector._send_message(message)

        self.assertEqual(self._send([UNAVAILABLE], call), ["DOC1.xml"])



@tagged("post_install", "-at_install")
class TestEpostakResend(TestEpostakCronSend):
    """A resend must be the same request, or the provider refuses it for ever.

    SAPI compares a replayed Idempotency-Key against the whole request body.
    The key is derived from the payload, but the body also carried a
    ``creationDateTime`` taken at each attempt, so a send retried a second
    later was a different request under the same key: 409 SAPI-PROC-002,
    "Idempotency-Key already used with a different request payload".
    """

    def _capture(self, answers):
        """Send the queued message once per answer; return each request."""
        answers = list(answers)
        seen = []

        def send(session, request, **kwargs):
            if request.url.split("?")[0].endswith("/auth/token"):
                return _response(200, {"access_token": "t", "expires_in": 900})
            seen.append((request.headers.get("Idempotency-Key"), request.body))
            return _response(*answers.pop(0))

        return send, seen

    def test_a_resend_is_byte_identical_under_the_same_key(self):
        import time

        (message,) = self._queued(1)
        send, seen = self._capture([UNAVAILABLE, ACCEPTED])
        with patch("requests.sessions.Session.send", send), \
                patch.object(type(self.env["edi.message"]), "_write_outside_job",
                             lambda *args, **kwargs: True):
            self.env["edi.message"]._cron_send_queued()
            self.assertEqual(message.state, "queued", "a 503 is tried again")
            # A clock that has moved on is what the old timestamp could not survive.
            time.sleep(1.1)
            # The cron backs a failed message off; the job path sends it now.
            self.env["epostak.connector"]._send_message(message)
        self.assertEqual(message.state, "sent")
        (first_key, first_body), (second_key, second_body) = seen
        self.assertEqual(first_key, second_key)
        self.assertEqual(first_body, second_body,
                         "the same key must come with the same request")

    def test_a_key_used_with_another_payload_is_permanent(self):
        """Even when the body calls it retryable: the same request can only
        get the same answer, and looping on it hides the message's state."""
        from odoo.addons.edi_base.exceptions import FailedJobError

        (message,) = self._queued(1)
        connector = self.env["epostak.connector"]
        conflict = (409, {"error": {
            "code": "SAPI-PROC-002",
            "message": "Idempotency-Key already used with a different request payload",
            "retryable": True}})

        def call():
            with self.assertRaises(FailedJobError):
                connector._send_message(message)

        self.assertEqual(self._send([conflict], call), ["DOC1.xml"])
