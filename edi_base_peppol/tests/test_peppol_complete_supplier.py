"""A received e-invoice completes the supplier's contact, never overwrites it.

Odoo's import recognised a supplier entered by hand before its first
e-invoice (by its bank account) and copied nothing but the VAT number onto
it: address, IČO and Peppol address stayed empty although the document
stated them.
"""

from unittest.mock import patch

from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

UBL = """<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0</cbc:CustomizationID>
  <cbc:ID>%(number)s</cbc:ID>
  <cbc:IssueDate>2026-12-20</cbc:IssueDate>
  <cbc:InvoiceTypeCode>380</cbc:InvoiceTypeCode>
  <cbc:DocumentCurrencyCode>EUR</cbc:DocumentCurrencyCode>
  <cac:AccountingSupplierParty><cac:Party>
    <cbc:EndpointID schemeID="0245">2098765432</cbc:EndpointID>
    <cac:PartyName><cbc:Name>Dodávateľ Test</cbc:Name></cac:PartyName>
    <cac:PostalAddress>
      <cbc:StreetName>Hlavná 1</cbc:StreetName>
      <cbc:CityName>Nitra</cbc:CityName>
      <cbc:PostalZone>949 01</cbc:PostalZone>
      <cac:Country><cbc:IdentificationCode>SK</cbc:IdentificationCode></cac:Country>
    </cac:PostalAddress>
    <cac:PartyLegalEntity>
      <cbc:RegistrationName>Dodávateľ Test</cbc:RegistrationName>
      <cbc:CompanyID schemeID="0158">12345678</cbc:CompanyID>
    </cac:PartyLegalEntity>
    <cac:Contact><cbc:ElectronicMail>%(email)s</cbc:ElectronicMail></cac:Contact>
  </cac:Party></cac:AccountingSupplierParty>
  <cac:LegalMonetaryTotal>
    <cbc:TaxInclusiveAmount currencyID="EUR">10.00</cbc:TaxInclusiveAmount>
    <cbc:PayableAmount currencyID="EUR">10.00</cbc:PayableAmount>
  </cac:LegalMonetaryTotal>
  <cac:InvoiceLine>
    <cbc:ID>1</cbc:ID>
    <cbc:InvoicedQuantity unitCode="C62">1</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="EUR">10.00</cbc:LineExtensionAmount>
    <cac:Item><cbc:Name>Service</cbc:Name></cac:Item>
    <cac:Price><cbc:PriceAmount currencyID="EUR">10.00</cbc:PriceAmount></cac:Price>
  </cac:InvoiceLine>
</Invoice>"""
EMAIL = "fakturacia@dodavatel.example"


@tagged("post_install", "-at_install")
class TestPeppolCompleteSupplier(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids += cls.env.ref("edi_base.group_edi_manager")
        cls.Message = cls.env["edi.message"]
        cls.Message.PROVIDER_CONNECTOR_MAP["t_poll"] = "edi.connector.mixin"
        cls.addClassCleanup(
            cls.Message.PROVIDER_CONNECTOR_MAP.pop, "t_poll", None)
        cls.sk = cls.env.ref("base.sk")

    def setUp(self):
        super().setUp()
        self.startPatcher(patch.object(self.env.cr, "commit", lambda: None))
        self.startPatcher(patch.object(self.env.cr, "rollback", lambda: None))
        self.startPatcher(patch.object(
            type(self.Message), "_peppol_only_providers",
            lambda self_: ["t_poll"]))

    def _receive(self, number="FV-1", email=EMAIL):
        xml = UBL % {"number": number, "email": email}
        before = self.Message.search([])
        packages = [{"name": "d.xml", "raw_id": number, "xml_content": xml}]
        with patch.object(type(self.env["edi.connector.mixin"]), "_poll_inbound",
                          lambda self_: {"messages": packages, "has_more": False}), \
                patch.object(type(self.Message), "_dispatch_ack",
                             lambda self_, conn, raw_id: None):
            self.Message._poll_provider("t_poll")
        message = self.Message.search([]) - before
        self.assertEqual(message.state, "done", message.error_message)
        return message

    def test_a_contact_entered_by_hand_is_completed(self):
        supplier = self.env["res.partner"].create(
            {"name": "Dodávateľ Test", "email": EMAIL})
        message = self._receive()
        self.assertEqual(message.partner_id, supplier)
        self.assertRecordValues(supplier, [{
            "street": "Hlavná 1", "city": "Nitra", "zip": "949 01",
            "country_id": self.sk.id, "company_registry": "12345678",
            "peppol_eas": "0245", "peppol_endpoint": "2098765432",
            "is_company": True,
        }])
        self.assertIn("Filled in from the received e-invoice",
                      supplier.message_ids[:1].body)

    def test_what_the_contact_holds_is_kept(self):
        supplier = self.env["res.partner"].create({
            "name": "Dodávateľ Test", "email": EMAIL, "city": "Žilina",
            "company_registry": "87654321",
        })
        self._receive()
        # It has an address, so none of the document's is taken, not even
        # the parts it lacks; and its IČO stays.
        self.assertRecordValues(supplier, [{
            "street": False, "city": "Žilina", "zip": False,
            "country_id": False, "company_registry": "87654321",
            "peppol_endpoint": "2098765432",
        }])

    def test_a_peppol_address_another_contact_holds_is_not_copied(self):
        # Odoo's import looks for the Peppol address before the e-mail, so a
        # contact holding it would be the one found; the case arises when the
        # supplier is found first by its VAT number or bank account.
        from xml.etree import ElementTree
        self.env["res.partner"].create({
            "name": "Someone else", "peppol_eas": "0245",
            "peppol_endpoint": "2098765432",
        })
        supplier = self.env["res.partner"].create({"name": "Dodávateľ Test"})
        party = ElementTree.fromstring(
            (UBL % {"number": "FV-1", "email": EMAIL}).encode()
        ).find("{urn:oasis:names:specification:ubl:schema:xsd:"
               "CommonAggregateComponents-2}AccountingSupplierParty/"
               "{urn:oasis:names:specification:ubl:schema:xsd:"
               "CommonAggregateComponents-2}Party")
        vals = self.Message._peppol_supplier_completion_vals(party, supplier)
        self.assertNotIn("peppol_endpoint", vals)
        self.assertEqual(vals["company_registry"], "12345678")

    def test_a_refused_peppol_address_does_not_cost_the_rest(self):
        supplier = self.env["res.partner"].create(
            {"name": "Dodávateľ Test", "email": EMAIL})
        Partner = type(self.env["res.partner"])
        write = Partner.write

        def refuse_peppol(self_, vals):
            if "peppol_endpoint" in vals:
                from odoo.exceptions import ValidationError
                raise ValidationError("refused")
            return write(self_, vals)

        with patch.object(Partner, "write", refuse_peppol):
            self._receive()
        self.assertRecordValues(supplier, [{
            "city": "Nitra", "company_registry": "12345678",
            "peppol_endpoint": False,
        }])

    def test_a_vat_number_in_the_legal_id_is_not_taken_for_an_ico(self):
        from xml.etree import ElementTree
        xml = (UBL % {"number": "FV-1", "email": EMAIL}).replace(
            '<cbc:CompanyID schemeID="0158">12345678</cbc:CompanyID>',
            "<cbc:CompanyID>SK2098765432</cbc:CompanyID>")
        party = ElementTree.fromstring(xml.encode()).find(
            "{urn:oasis:names:specification:ubl:schema:xsd:"
            "CommonAggregateComponents-2}AccountingSupplierParty/"
            "{urn:oasis:names:specification:ubl:schema:xsd:"
            "CommonAggregateComponents-2}Party")
        supplier = self.env["res.partner"].create({"name": "Dodávateľ Test"})
        vals = self.Message._peppol_supplier_completion_vals(party, supplier)
        self.assertNotIn("company_registry", vals)

    def test_our_own_company_is_not_completed(self):
        own = self.env.company.partner_id
        own.write({"street": False, "city": False, "zip": False,
                   "country_id": False, "state_id": False,
                   "company_registry": False})
        message = self.Message.create({
            "provider": "t_poll", "direction": "in", "doc_family": "peppol",
            "message_xml": UBL % {"number": "FV-9", "email": EMAIL},
        }) if "message_xml" in self.Message._fields else None
        if message is None:
            self.skipTest("no message_xml field")
        message._peppol_complete_supplier(own)
        self.assertFalse(own.company_registry)
        self.assertFalse(own.city)

    def test_a_failure_while_completing_does_not_fail_the_import(self):
        self.env["res.partner"].create({"name": "Dodávateľ Test", "email": EMAIL})
        with patch.object(type(self.env["res.partner"]), "message_post",
                          side_effect=RuntimeError("mail down")), \
                self.assertLogs("odoo.addons.edi_base_peppol.models.edi_message",
                                "ERROR"):
            message = self._receive()
        self.assertTrue(message.partner_id)

    def test_a_supplier_the_import_creates_gets_ico_and_peppol_address(self):
        message = self._receive(email="new@dodavatel.example")
        supplier = message.partner_id
        self.assertTrue(supplier)
        self.assertRecordValues(supplier, [{
            "company_registry": "12345678", "peppol_eas": "0245",
            "peppol_endpoint": "2098765432", "city": "Nitra",
        }])
