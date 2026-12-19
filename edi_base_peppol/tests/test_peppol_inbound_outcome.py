"""A received document ends as a bill or as an error, never as silence.

A customer found received invoices standing in *Received* with no bill, no
partner and no explanation. The cursor is not committed in a test, so the
commits of the poll are switched off here; what they are for (a worker dying
between them) is reproduced by the state such a death leaves behind.
"""

from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

MIXIN_LOGGER = "odoo.addons.account.models.account_document_import_mixin"
MESSAGE_LOGGER = "odoo.addons.edi_base_peppol.models.edi_message"
ENDPOINT = "2098765432"

UBL = """<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0</cbc:CustomizationID>
  <cbc:ID>FV-2026-78</cbc:ID>
  <cbc:IssueDate>2026-10-20</cbc:IssueDate>
  <cbc:InvoiceTypeCode>380</cbc:InvoiceTypeCode>
  <cbc:DocumentCurrencyCode>EUR</cbc:DocumentCurrencyCode>
  <cac:AccountingSupplierParty><cac:Party>
    <cbc:EndpointID schemeID="0245">%(endpoint)s</cbc:EndpointID>
    <cac:PartyLegalEntity>
      <cbc:RegistrationName>Unheard Of s.r.o.</cbc:RegistrationName>%(company_id)s
    </cac:PartyLegalEntity>
  </cac:Party></cac:AccountingSupplierParty>
  <cac:LegalMonetaryTotal>
    <cbc:TaxInclusiveAmount currencyID="EUR">100.00</cbc:TaxInclusiveAmount>
    <cbc:PayableAmount currencyID="EUR">100.00</cbc:PayableAmount>
  </cac:LegalMonetaryTotal>
  <cac:InvoiceLine>
    <cbc:ID>1</cbc:ID>
    <cbc:InvoicedQuantity unitCode="C62">1</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="EUR">100.00</cbc:LineExtensionAmount>
    <cac:Item><cbc:Name>Service</cbc:Name></cac:Item>
    <cac:Price><cbc:PriceAmount currencyID="EUR">100.00</cbc:PriceAmount></cac:Price>
  </cac:InvoiceLine>
</Invoice>"""
WITH_ID = UBL % {
    "endpoint": ENDPOINT,
    "company_id": "<cbc:CompanyID>98765432</cbc:CompanyID>",
}
WITHOUT_ID = UBL % {"endpoint": ENDPOINT, "company_id": ""}


@tagged("post_install", "-at_install")
class TestPeppolInboundOutcome(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids += cls.env.ref("edi_base.group_edi_manager")
        cls.Message = cls.env["edi.message"]
        cls.Message.PROVIDER_CONNECTOR_MAP["t_poll"] = "edi.connector.mixin"
        cls.addClassCleanup(
            cls.Message.PROVIDER_CONNECTOR_MAP.pop, "t_poll", None)

    def setUp(self):
        super().setUp()
        self.startPatcher(patch.object(self.env.cr, "commit", lambda: None))
        self.startPatcher(patch.object(self.env.cr, "rollback", lambda: None))
        self.startPatcher(patch.object(
            type(self.Message), "_peppol_only_providers",
            lambda self_: ["t_poll"]))

    def _poll(self, *documents):
        """Poll ``documents``; return the messages it added."""
        packages = [
            {"name": "d%d.xml" % n, "raw_id": "R%d" % n, "xml_content": xml}
            for n, xml in enumerate(documents, start=1)
        ]
        before = self.Message.search([])
        with patch.object(type(self.env["edi.connector.mixin"]), "_poll_inbound",
                          lambda self_: {"messages": packages, "has_more": False}), \
                patch.object(type(self.Message), "_dispatch_ack",
                             lambda self_, conn, raw_id: None):
            self.Message._poll_provider("t_poll")
        return self.Message.search([]) - before

    def _interrupted(self, xml=WITH_ID, minutes=60, **vals):
        """A message as a worker killed during its import leaves it."""
        with patch.object(type(self.Message), "_lookup_related_records",
                          lambda self_: None):
            msg = self._poll(xml)
        self.assertEqual(msg.state, "received")
        msg.write(vals)
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE edi_message SET write_date = %s WHERE id = %s",
            (fields.Datetime.now() - timedelta(minutes=minutes), msg.id))
        self.env.invalidate_all()
        return msg

    def _refuse_contacts(self):
        def refuse(self_, vals_list):
            raise ValidationError("contact refused by a constraint")
        return patch.object(type(self.env["res.partner"]), "create", refuse)

    # -- the supplier ---------------------------------------------------

    def test_message_takes_the_supplier_found_by_the_import(self):
        msg = self._poll(WITH_ID)
        self.assertEqual(msg.state, "done")
        self.assertEqual(msg.partner_id.name, "Unheard Of s.r.o.")
        self.assertEqual(msg.partner_id, msg.peppol_move_id.partner_id)
        self.assertFalse(msg.blocking_level)

    def test_bill_without_supplier_is_created_and_flagged(self):
        # Odoo before 2026-11-13 created no contact for a supplier without a
        # tax or company number; later it needs a document naming nobody.
        # Switched off so that the test says the same on both.
        with patch.object(type(self.env["account.edi.xml.ubl_bis3"]),
                          "_import_ubl_create_missing_customer",
                          lambda self_, collected_values: None):
            msg = self._poll(WITHOUT_ID)
        bill = msg.peppol_move_id
        self.assertEqual(msg.state, "done")
        self.assertEqual(bill.amount_untaxed, 100.0)
        self.assertFalse(bill.partner_id)
        self.assertEqual(msg.blocking_level, "warning")
        self.assertIn("Unheard Of s.r.o.", msg.error_message)
        self.assertIn(ENDPOINT, msg.error_message)
        self.assertEqual(len(bill.activity_ids), 1)

        bill.partner_id = self.partner_a
        self.assertEqual(msg.partner_id, self.partner_a)
        self.assertFalse(msg.blocking_level)
        self.assertFalse(msg.error_message)

    # -- a payload that is not Peppol -----------------------------------

    def test_unreadable_payload_is_an_error(self):
        for xml, expected in (
            ("<Envelope><Invoice/></Envelope>", "Envelope"),
            ("PD94bWwgdmVyc2lvbj0iMS4wIj8+", "not readable XML"),
        ):
            with self.subTest(xml=xml):
                msg = self._poll(xml)
                self.assertEqual(msg.state, "error")
                self.assertIn(expected, msg.error_message)
                msg.action_reprocess()
                self.assertEqual(msg.state, "error", "Reprocess says so again")

    def test_other_providers_keep_unhandled_messages(self):
        with patch.object(type(self.Message), "_peppol_only_providers",
                          lambda self_: []):
            msg = self._poll("<Envelope/>")
        self.assertEqual(msg.state, "received")

    # -- an import that fails -------------------------------------------

    def test_failed_import_is_an_error_and_reprocess_fills_the_same_bill(self):
        with self._refuse_contacts(), mute_logger(MIXIN_LOGGER, MESSAGE_LOGGER):
            msg = self._poll(WITH_ID)
        bill = msg.peppol_move_id
        self.assertEqual(msg.state, "error")
        self.assertIn("contact refused by a constraint", msg.error_message)
        self.assertTrue(bill)
        self.assertFalse(bill.invoice_line_ids)
        self.assertNotEqual(msg.attachment_id.res_model, "account.move",
                            "deleting the empty bill must keep the payload")

        msg.action_reprocess()
        self.assertEqual(msg.state, "done")
        self.assertEqual(msg.peppol_move_id, bill)
        self.assertEqual(bill.amount_untaxed, 100.0)
        self.assertEqual(msg.attachment_id.res_id, bill.id)

    def test_deleted_empty_bill_is_replaced(self):
        with self._refuse_contacts(), mute_logger(MIXIN_LOGGER, MESSAGE_LOGGER):
            msg = self._poll(WITH_ID)
        msg.peppol_move_id.unlink()
        msg.action_reprocess()
        self.assertEqual(msg.state, "done")
        self.assertEqual(msg.peppol_move_id.amount_untaxed, 100.0)

    def test_bill_filled_in_by_hand_is_not_imported_over(self):
        bill = self.init_invoice("in_invoice", partner=self.partner_a, amounts=[7])
        msg = self._interrupted(state="error", peppol_move_id=bill.id)
        msg.action_reprocess()
        self.assertEqual(msg.state, "done")
        self.assertEqual(bill.amount_untaxed, 7.0)
        self.assertEqual(msg.partner_id, self.partner_a)

    # -- an import that was interrupted ---------------------------------

    def test_interrupted_import_is_resumed_by_the_next_poll(self):
        msg = self._interrupted()
        self.assertFalse(self._poll(), "nothing new, and no second message")
        self.assertEqual(msg.state, "done")
        self.assertEqual(msg.peppol_move_id.amount_untaxed, 100.0)

    def test_interrupted_import_resumes_into_its_empty_bill(self):
        bill = self.env["account.move"].create({"move_type": "in_invoice"})
        msg = self._interrupted(peppol_move_id=bill.id)
        self._poll()
        self.assertEqual(msg.peppol_move_id, bill)
        self.assertEqual(bill.amount_untaxed, 100.0)

    def test_import_possibly_still_running_is_left_alone(self):
        msg = self._interrupted(minutes=5)
        self._poll()
        self.assertEqual(msg.state, "received")
        self.assertFalse(msg.peppol_move_id)

    def test_import_interrupted_every_time_is_reported(self):
        msg = self._interrupted(peppol_retry_count=3)
        self._poll()
        self.assertEqual(msg.state, "error")
        self.assertFalse(msg.peppol_move_id)
        msg.action_reprocess()
        self.assertEqual(msg.state, "done")
        self.assertEqual(msg.peppol_retry_count, 0)
