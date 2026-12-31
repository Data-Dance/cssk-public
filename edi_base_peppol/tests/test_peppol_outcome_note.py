"""How an e-invoice ended, said on the invoice and shown in its badge.

The status poll writes the outcome onto the EDI message only, while the
invoice keeps the *Sent* Odoo sets once the document is issued. A change into
*Done* or *Error* is therefore noted on the invoice once, and the Peppol
Status badge takes its colour from the untranslated state.
"""

from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestPeppolOutcomeNote(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Message = cls.env["edi.message"].sudo()
        # A made-up provider, registered the way a transport module does it,
        # as in test_peppol_withdraw: the test needs no real transport.
        cls.Message.PROVIDER_CONNECTOR_MAP["t_peppol"] = "edi.connector.mixin"
        cls.Message.PROVIDER_DISPATCH_MAP["t_peppol"] = "cron"
        cls.addClassCleanup(cls.Message.PROVIDER_CONNECTOR_MAP.pop, "t_peppol", None)
        cls.addClassCleanup(cls.Message.PROVIDER_DISPATCH_MAP.pop, "t_peppol", None)

    def _invoice(self, move_type="out_invoice"):
        return self.init_invoice(move_type, products=self.product_a, post=True)

    def _message(self, move, state="sent", direction="out", **vals):
        return self.Message.create({
            "name": "%s.xml" % move.name, "provider": "t_peppol",
            "direction": direction, "doc_family": "peppol", "state": state,
            "peppol_move_id": move.id, "company_id": move.company_id.id,
            **vals})

    def _notes(self, move, message):
        marker = 'data-oe-id="%d"' % message.id
        return move.message_ids.filtered(lambda m: marker in (m.body or ""))

    def test_a_failure_is_noted_with_its_reason(self):
        move = self._invoice()
        message = self._message(move)
        message.write({
            "state": "error",
            "error_message": "ePošťák status: recipient_not_found "
                             "[PEPPOL_RECIPIENT_NOT_REGISTERED] <not on Peppol>",
        })
        notes = self._notes(move, message)
        self.assertEqual(len(notes), 1)
        self.assertIn("PEPPOL_RECIPIENT_NOT_REGISTERED", notes.body)
        # The reason is remote text: escaped, never markup.
        self.assertIn("&lt;not on Peppol&gt;", notes.body)
        self.assertNotIn("<not on Peppol>", notes.body)

    def test_the_same_state_again_is_not_a_new_outcome(self):
        move = self._invoice()
        message = self._message(move)
        message.write({"state": "error", "error_message": "first"})
        message.write({"state": "error", "error_message": "second"})
        message.write({"error_message": "third"})
        self.assertEqual(len(self._notes(move, message)), 1)

    def test_a_delivery_is_noted(self):
        move = self._invoice("out_refund")
        message = self._message(move)
        message.write({"state": "done"})
        self.assertEqual(len(self._notes(move, message)), 1)

    def test_intermediate_states_and_withdrawal_say_nothing_new(self):
        move = self._invoice()
        message = self._message(move, state="ready")
        message.write({"state": "queued"})
        message.write({"state": "sent"})
        message.write({"state": "cancelled"})
        self.assertFalse(self._notes(move, message))

    def test_no_note_without_a_customer_invoice(self):
        """An inbound document or an invoice response about a vendor bill
        has no customer invoice to tell."""
        bill = self.init_invoice("in_invoice", products=self.product_a, post=True)
        inbound = self._message(bill, state="received", direction="in")
        inbound.write({"state": "done"})
        response = self._message(bill)
        response.write({"state": "error", "error_message": "x"})
        self.assertFalse(self._notes(bill, inbound) | self._notes(bill, response))

    def test_badge_state_is_untranslated(self):
        move = self._invoice()
        self.assertFalse(move.peppol_status_state)
        message = self._message(move)
        move.invalidate_recordset(["peppol_status", "peppol_status_state"])
        self.assertEqual(move.peppol_status_state, "sent")
        message.write({"state": "error"})
        move.invalidate_recordset(["peppol_status", "peppol_status_state"])
        self.assertEqual(move.peppol_status_state, "error")
        self.assertTrue(move.peppol_status)
        # The label follows the language; the state the decoration reads
        # does not.
        sk = move.with_context(lang="sk_SK")
        self.assertEqual(sk.peppol_status_state, "error")
