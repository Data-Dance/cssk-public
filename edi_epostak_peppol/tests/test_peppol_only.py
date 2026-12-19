"""ePošťák delivers Peppol documents only; anything else is reported."""

from odoo.tests import TransactionCase


class TestEpostakPeppolOnly(TransactionCase):

    def test_unrecognised_document_is_an_error(self):
        msg = self.env["edi.message"].create({
            "name": "doc.xml",
            "provider": "epostak",
            "direction": "in",
            "state": "received",
            "message_xml": "<StandardBusinessDocument/>",
        })
        self.assertEqual(msg.state, "error")
        self.assertIn("StandardBusinessDocument", msg.error_message)
