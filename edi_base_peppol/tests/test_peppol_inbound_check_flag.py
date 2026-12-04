"""An inbound Peppol bill announces how it arrived.

``account_invoice_incoming_check`` is not a dependency: the intake passes a
context key that module reads. Without it there is nothing to assert, so the
test skips rather than passing on nothing.
"""

from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

UBL = """<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0</cbc:CustomizationID>
  <cbc:ID>FV-2026-77</cbc:ID>
  <cbc:IssueDate>2026-10-20</cbc:IssueDate>
  <cbc:DueDate>2026-11-19</cbc:DueDate>
  <cbc:InvoiceTypeCode>380</cbc:InvoiceTypeCode>
  <cbc:DocumentCurrencyCode>EUR</cbc:DocumentCurrencyCode>
  <cac:LegalMonetaryTotal>
    <cbc:TaxInclusiveAmount currencyID="EUR">123.00</cbc:TaxInclusiveAmount>
    <cbc:PayableAmount currencyID="EUR">123.00</cbc:PayableAmount>
  </cac:LegalMonetaryTotal>
</Invoice>"""


@tagged("post_install", "-at_install")
class TestPeppolInboundCheckFlag(AccountTestInvoicingCommon):

    def test_inbound_bill_is_flagged_to_check(self):
        Move = self.env["account.move"]
        if "incoming_to_check" not in Move._fields:
            self.skipTest("account_invoice_incoming_check is not installed")
        attachment = self.env["ir.attachment"].create(
            {"name": "fv.xml", "raw": UBL.encode(), "mimetype": "application/xml"}
        )
        message = self.env["edi.message"].new(
            {"attachment_id": attachment.id, "company_id": self.env.company.id}
        )
        bill = message._peppol_create_vendor_bill()
        self.assertTrue(bill.incoming_to_check)
        self.assertEqual(bill.incoming_channel, "peppol")
        self.assertEqual(bill.incoming_document_total, 123.0)
        self.assertEqual(str(bill.incoming_document_due_date), "2026-11-19")
