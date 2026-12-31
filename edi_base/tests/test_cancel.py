"""A generated message that must not go out can be withdrawn, for good."""

from unittest.mock import patch

from odoo.exceptions import UserError

from .test_dispatch import DispatchCase


class TestCancel(DispatchCase):

    def _message(self, **vals):
        return self.env["edi.message"].create({
            "name": "INVOIC_1.xml", "provider": "t_queue", "direction": "out",
            "state": "ready", **vals})

    def test_a_cancelled_message_is_out_of_every_send_path(self):
        message = self._message()
        message.action_cancel()
        self.assertEqual(message.state, "cancelled")
        message.action_send()
        self.assertEqual(message.state, "cancelled")
        with self.assertRaises(UserError):
            message.action_queue_send_selected()

    def test_what_was_transmitted_cannot_be_cancelled(self):
        for vals in (
            {"state": "sent"},
            {"state": "done"},
            {"state": "error", "provider_interchange_id": "X1"},
            {"state": "received", "direction": "in"},
        ):
            with self.assertRaises(UserError, msg=str(vals)):
                self._message(**vals).action_cancel()

    def test_a_send_that_never_got_through_can_be_cancelled(self):
        message = self._message(state="error", error_message="eXite 500")
        message.action_cancel()
        self.assertEqual(message.state, "cancelled")
        self.assertEqual(message.error_message, "eXite 500", "kept as the record")

    def test_superseding_touches_only_what_waits_for_a_person(self):
        waiting = self._message() | self._message(state="draft")
        queued = self._message(state="queued")
        failed = self._message(state="error")
        cancelled = (waiting | queued | failed)._edi_supersede_unsent("newer one")
        self.assertEqual(cancelled, waiting)
        self.assertEqual(set(waiting.mapped("state")), {"cancelled"})
        self.assertEqual((queued.state, failed.state), ("queued", "error"))


class TestClaimForSend(DispatchCase):
    """The send path locks the row and looks again before it sends."""

    def _send_cron(self):
        sent = []

        def fake_send(self_, message):
            sent.append(message)
            return True

        with patch("odoo.addons.edi_base.models.edi_connector_mixin"
                   ".EdiConnectorMixin._send_message", fake_send, create=True):
            self.Message._cron_send_queued()
        return sent

    def test_a_document_that_refuses_it_is_cancelled_not_sent(self):
        message = self._message("t_cron")
        with patch.object(type(self.Message), "_edi_send_blocked_reason",
                          lambda self_: "the invoice is a draft again"):
            self.assertFalse(self._send_cron())
        self.assertEqual(message.state, "cancelled")
        self.assertIn("the invoice is a draft again", message.message_ids[0].body)

    def test_what_may_still_go(self):
        """``queued``; ``error`` short of the provider, where a job runner
        parks a temporary failure before retrying it; and ``ready``, handed to
        a connector directly."""
        for vals, expected in (
            ({"state": "queued"}, True),
            ({"state": "ready"}, True),
            ({"state": "error"}, True),
            ({"state": "error", "provider_interchange_id": "X1"}, False),
            ({"state": "cancelled"}, False),
            ({"state": "sent"}, False),
            ({"state": "done"}, False),
        ):
            message = self._message("t_queue")
            message.write(vals)
            self.assertIs(message._edi_claim_for_send(), expected, str(vals))
