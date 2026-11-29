"""A generated message that must not go out can be withdrawn, for good."""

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
