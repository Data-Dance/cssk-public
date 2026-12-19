"""Taking back an invoice whose e-invoice is queued or already out.

Peppol has no recall. So an invoice reset to draft or cancelled while its
e-invoice still waits takes the e-invoice with it, and one whose e-invoice the
access point has taken stays posted — a credit note corrects it. The send path
checks once more at the moment of sending, after locking the row.
"""

from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestPeppolWithdraw(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Message = cls.env["edi.message"].sudo()
        # A made-up cron-dispatched provider, registered the way a transport
        # module does it, so that the test does not depend on which real
        # transports happen to be installed.
        cls.Message.PROVIDER_CONNECTOR_MAP["t_peppol"] = "edi.connector.mixin"
        cls.Message.PROVIDER_DISPATCH_MAP["t_peppol"] = "cron"
        cls.addClassCleanup(cls.Message.PROVIDER_CONNECTOR_MAP.pop, "t_peppol", None)
        cls.addClassCleanup(cls.Message.PROVIDER_DISPATCH_MAP.pop, "t_peppol", None)

    def _invoice(self, move_type="out_invoice"):
        return self.init_invoice(move_type, products=self.product_a, post=True)

    def _message(self, move, state, **vals):
        return self.Message.create({
            "name": "%s.xml" % move.name, "provider": "t_peppol",
            "direction": "out", "doc_family": "peppol", "state": state,
            "peppol_move_id": move.id, "company_id": move.company_id.id,
            **vals})

    def _run_send_cron(self):
        sent = []

        def fake_send(self_, message):
            sent.append(message)
            message.write({"state": "sent", "provider_interchange_id": "P1"})
            return True

        with patch("odoo.addons.edi_base.models.edi_connector_mixin"
                   ".EdiConnectorMixin._send_message", fake_send, create=True):
            self.Message._cron_send_queued()
        return sent

    # -- what has not left is withdrawn ---------------------------------
    def test_reset_withdraws_a_queued_e_invoice(self):
        move = self._invoice()
        message = self._message(move, "queued")
        move.button_draft()
        self.assertEqual(move.state, "draft")
        self.assertEqual(message.state, "cancelled")
        self.assertFalse(self._run_send_cron(), "the cron sends nothing")
        # Said on the invoice, with a link to the message (any language).
        self.assertIn('data-oe-id="%d"' % message.id, move.message_ids[0].body)

    def test_cancel_withdraws_it_too(self):
        move = self._invoice("out_refund")
        message = self._message(move, "ready")
        move.button_cancel()
        self.assertEqual(move.state, "cancel")
        self.assertEqual(message.state, "cancelled")

    def test_a_failed_send_awaiting_a_retry_is_withdrawn_too(self):
        """An ``error`` short of the provider may still be retried by a job
        (GRiT); it is withdrawn, its error kept as the record."""
        move = self._invoice()
        message = self._message(move, "error", error_message="HTTP 500")
        move.button_draft()
        self.assertEqual(message.state, "cancelled")
        self.assertEqual(message.error_message, "HTTP 500")

    # -- what has left keeps the invoice posted -------------------------
    def test_what_the_access_point_took_cannot_be_taken_back(self):
        for state, vals in (("sent", {"provider_interchange_id": "P1"}),
                            ("done", {"provider_interchange_id": "P1"})):
            move = self._invoice()
            self._message(move, state, **vals)
            with self.assertRaises(UserError, msg=state) as caught:
                move.button_draft()
            self.assertIn(move.name, str(caught.exception))
            with self.assertRaises(UserError, msg=state):
                move.button_cancel()
            self.assertEqual(move.state, "posted", state)

    def test_a_sandbox_transmission_holds_nothing_back(self):
        move = self._invoice()
        message = self._message(move, "done", provider_interchange_id="P1")
        message.is_test_mode = True
        move.button_draft()
        self.assertEqual(move.state, "draft")
        self.assertEqual(message.state, "done")

    def test_a_sandbox_document_under_way_does_not_block_the_next_send(self):
        """Reset, edited and posted again, the invoice may go at once, not
        only after the sandbox has reported the first copy delivered."""
        move = self._invoice()
        message = self._message(move, "sent", provider_interchange_id="P1")
        message.is_test_mode = True
        self.assertEqual(move._peppol_outbound_taken(), message)
        move.button_draft()
        self.assertEqual(move.state, "draft")
        self.assertEqual(message.state, "cancelled")
        self.assertEqual(message.provider_interchange_id, "P1")
        move.action_post()
        self.assertFalse(move._peppol_outbound_taken())

    # -- the buttons say the same ---------------------------------------
    def test_the_reset_button_is_there_only_where_the_reset_works(self):
        for state, test_mode, shown in (
                ("ready", False, True), ("queued", False, True),
                ("error", False, True), ("cancelled", False, True),
                ("sent", False, False), ("done", False, False),
                ("sent", True, True), ("done", True, True)):
            move = self._invoice()
            message = self._message(move, state)
            message.is_test_mode = test_mode
            self.assertEqual(move.show_reset_to_draft_button, shown,
                             (state, test_mode))

    def test_the_reset_button_goes_when_the_access_point_takes_it(self):
        move = self._invoice()
        message = self._message(move, "queued")
        self.assertTrue(move.show_reset_to_draft_button)
        message.state = "sent"
        self.assertFalse(move.show_reset_to_draft_button)

    def test_send_is_the_only_button_that_sends(self):
        arch = self.env["account.move"].get_view(
            self.env.ref("account.view_move_form").id, "form")["arch"]
        self.assertNotIn("action_peppol_send", arch)
        self.assertIn("action_invoice_sent", arch)

    def test_a_transmission_that_failed_can_be_corrected(self):
        """Taken by the provider and then failed: nothing goes out again on
        its own, so the message is left as it is."""
        move = self._invoice()
        message = self._message(move, "error", provider_interchange_id="P1",
                                error_message="delivery_failed")
        move.button_draft()
        self.assertEqual(move.state, "draft")
        self.assertEqual(message.state, "error")

    def test_an_invoice_response_on_a_vendor_bill_is_not_touched(self):
        bill = self.init_invoice("in_invoice", products=self.product_a, post=True)
        response = self._message(bill, "queued")
        bill.button_draft()
        self.assertEqual(response.state, "queued")

    # -- the send path looks again --------------------------------------
    def test_the_cron_withdraws_what_lost_its_posted_invoice(self):
        """However the invoice left ``posted`` without passing through the
        reset (a direct write, an import), the send refuses it."""
        move = self._invoice()
        message = self._message(move, "queued")
        move.with_context(skip_readonly_check=True).write({"state": "draft"})
        self.assertFalse(self._run_send_cron())
        self.assertEqual(message.state, "cancelled")
        self.assertIn(move.name, message.message_ids[0].body, "the reason names it")

    def test_the_cron_still_sends_a_posted_invoice(self):
        move = self._invoice()
        message = self._message(move, "queued")
        self.assertEqual(self._run_send_cron(), [message])
        self.assertEqual(message.state, "sent")

    def test_after_the_reset_posting_again_sends_the_new_version(self):
        """Posting again does not revive the withdrawn copy: nothing from
        before the edit is waiting to go out (with auto-send off, the next
        send generates the file afresh)."""
        move = self._invoice()
        message = self._message(move, "queued")
        move.button_draft()
        move.action_post()
        self.assertEqual(message.state, "cancelled")
        self.assertFalse(
            move.peppol_message_ids.filtered(lambda m: m.state == "queued"),
            "nothing stale is waiting to go out")
