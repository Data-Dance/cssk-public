# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import textwrap
import uuid
from datetime import timedelta

from lxml import etree

from odoo import Command, fields
from odoo.tests import RecordCapturer, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

UBL = """<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:ID>FV-1</cbc:ID>
  <cbc:IssueDate>2026-10-20</cbc:IssueDate>
  <cbc:DueDate>2026-11-19</cbc:DueDate>
  <cac:LegalMonetaryTotal>
    <cbc:TaxExclusiveAmount currencyID="EUR">100.00</cbc:TaxExclusiveAmount>
    <cbc:TaxInclusiveAmount currencyID="EUR">123.00</cbc:TaxInclusiveAmount>
    <cbc:PayableAmount currencyID="EUR">23.00</cbc:PayableAmount>
  </cac:LegalMonetaryTotal>
</Invoice>"""

CII = """<?xml version="1.0" encoding="UTF-8"?>
<rsm:CrossIndustryInvoice
    xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"
    xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
    xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100">
  <rsm:SupplyChainTradeTransaction><ram:ApplicableHeaderTradeSettlement>
    <ram:SpecifiedTradePaymentTerms><ram:DueDateDateTime>
      <udt:DateTimeString format="102">20261119</udt:DateTimeString>
    </ram:DueDateDateTime></ram:SpecifiedTradePaymentTerms>
    <ram:SpecifiedTradeSettlementHeaderMonetarySummation>
      <ram:GrandTotalAmount>246.00</ram:GrandTotalAmount>
    </ram:SpecifiedTradeSettlementHeaderMonetarySummation>
  </ram:ApplicableHeaderTradeSettlement></rsm:SupplyChainTradeTransaction>
</rsm:CrossIndustryInvoice>"""


@tagged("post_install", "-at_install")
class TestIncomingCheck(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.journal = cls.company_data["default_journal_purchase"]
        cls.today = fields.Date.context_today(cls.env.user)

    def _bill(self, channel=None, **extra):
        vals = {
            "move_type": "in_invoice",
            "partner_id": self.partner_a.id,
            "invoice_date": self.today,
            "invoice_date_due": self.today + timedelta(days=14),
            "invoice_line_ids": [
                Command.create(
                    {
                        "product_id": self.product_a.id,
                        "quantity": 1,
                        "price_unit": 100.0,
                    }
                )
            ],
        }
        vals.update(extra)
        Move = self.env["account.move"]
        if channel:
            Move = Move.with_context(incoming_check_channel=channel)
        # The record must not keep the channel in its context: a later
        # create() through it would be flagged as well.
        return Move.create(vals).with_env(self.env)

    def _warnings(self, bill):
        return "\n".join(bill._incoming_check_collect_warnings())

    def _mail(self, move_type, journal):
        raw = textwrap.dedent(
            f"""\
            MIME-Version: 1.0
            Date: Sat, 25 Oct 2026 17:38:36 +0200
            Message-ID: <{uuid.uuid4()}@example.com>
            Subject: Invoice
            From: Supplier <billing@supplier.example.com>
            To: bills@example.com
            Content-Type: text/plain; charset="UTF-8"

            Please find our invoice attached.
            """
        )
        with RecordCapturer(self.env["account.move"], []) as capture:
            self.env["mail.thread"].message_process(
                "account.move",
                raw,
                custom_values={"move_type": move_type, "journal_id": journal.id},
            )
        return capture.records

    # -- raising the flag ------------------------------------------------
    def test_typed_bill_is_not_flagged(self):
        bill = self._bill()
        self.assertFalse(bill.incoming_to_check)
        self.assertFalse(bill.incoming_channel)
        self.assertFalse(bill.incoming_check_warnings)

    def test_alias_bill_is_flagged(self):
        bill = self._mail("in_invoice", self.journal)
        self.assertEqual(len(bill), 1)
        self.assertTrue(bill.incoming_to_check)
        self.assertEqual(bill.incoming_channel, "email")

    def test_alias_customer_invoice_is_not_flagged(self):
        invoice = self._mail("out_invoice", self.company_data["default_journal_sale"])
        self.assertEqual(len(invoice), 1)
        self.assertFalse(invoice.incoming_to_check)
        self.assertFalse(invoice.incoming_channel)

    def test_channel_from_context(self):
        bill = self._bill(channel="peppol")
        self.assertTrue(bill.incoming_to_check)
        self.assertEqual(bill.incoming_channel, "peppol")
        self.assertFalse(self._bill(channel="carrier-pigeon").incoming_to_check)
        self.assertFalse(
            self._bill(channel="peppol", move_type="out_invoice").incoming_to_check
        )

    def test_core_peppol_values_are_a_channel(self):
        Move = self.env["account.move"]
        self.assertEqual(
            Move._incoming_check_channel_from({"peppol_message_uuid": "x"}), "peppol"
        )
        self.assertFalse(Move._incoming_check_channel_from({}))

    def test_every_channel_value_is_selectable(self):
        values = self.env["account.move"]._fields["incoming_channel"].get_values(
            self.env
        )
        for channel in ("email", "peppol", "ai"):
            self.assertIn(channel, values)

    def test_ai_read_flags_and_keeps_the_first_channel(self):
        typed = self._bill()
        typed._incoming_check_flag("ai")
        self.assertTrue(typed.incoming_to_check)
        self.assertEqual(typed.incoming_channel, "ai")
        self.assertFalse(typed.is_manually_modified)

        mailed = self._bill(channel="email")
        mailed.action_incoming_mark_checked()
        mailed._incoming_check_flag("ai")
        self.assertTrue(mailed.incoming_to_check, "a re-read is checked again")
        self.assertEqual(mailed.incoming_channel, "email")

    def test_posted_bill_is_never_flagged(self):
        bill = self._bill()
        bill.action_post()
        bill._incoming_check_flag("ai")
        self.assertFalse(bill.incoming_to_check)

    def test_copy_is_not_flagged(self):
        copy = self._bill(channel="peppol").copy()
        self.assertFalse(copy.incoming_to_check)
        self.assertFalse(copy.incoming_channel)

    # -- lowering the flag -----------------------------------------------
    def test_mark_checked(self):
        bill = self._bill(channel="peppol")
        bill.action_incoming_mark_checked()
        self.assertFalse(bill.incoming_to_check)
        self.assertEqual(bill.incoming_channel, "peppol")
        self.assertEqual(bill.state, "draft")
        self.assertFalse(bill.is_manually_modified)

    def test_confirm_lowers_the_flag_and_reset_keeps_it_down(self):
        bill = self._bill(channel="peppol")
        bill.action_post()
        self.assertFalse(bill.incoming_to_check)
        bill.button_draft()
        self.assertFalse(bill.incoming_to_check)
        self.assertEqual(bill.incoming_channel, "peppol")

    def test_cancel_lowers_the_flag(self):
        bill = self._bill(channel="email")
        bill.button_cancel()
        self.assertEqual(bill.state, "cancel")
        self.assertFalse(bill.incoming_to_check)

    def test_autopost_waits_for_the_check(self):
        self.env.company.autopost_bills = True
        self.partner_a.autopost_bills = "always"
        bill = self._bill(channel="peppol")
        bill._autopost_bill()
        self.assertEqual(bill.state, "draft")
        self.assertTrue(bill.incoming_to_check)

        self.assertIn("Not auto-posted", bill.message_ids[0].body)

        bill.action_incoming_mark_checked()
        bill._autopost_bill()
        self.assertEqual(bill.state, "posted", "core auto-posting is untouched")

    # -- what to look at -------------------------------------------------
    def test_first_bill_then_known_supplier(self):
        first = self._bill(channel="email")
        self.assertIn("first bill", self._warnings(first))
        first.action_post()
        second = self._bill(channel="email")
        self.assertNotIn("first bill", self._warnings(second))

    def test_unrecognised_supplier_and_no_lines(self):
        bill = self._mail("in_invoice", self.journal)
        warnings = self._warnings(bill)
        self.assertIn("not recognised", warnings)
        self.assertIn("no lines", warnings)
        self.assertIn("<li>", bill.incoming_check_warnings)

    def test_new_bank_account(self):
        Bank = self.env["res.partner.bank"]
        known = Bank.create(
            {"acc_number": "SK3112000000198742637541", "partner_id": self.partner_a.id}
        )
        self._bill(partner_bank_id=known.id).action_post()
        new = Bank.create(
            {"acc_number": "SK8975000000000012345671", "partner_id": self.partner_a.id}
        )
        self.assertNotIn(
            "bank account", self._warnings(self._bill("peppol", partner_bank_id=known.id))
        )
        bill = self._bill("peppol", partner_bank_id=new.id)
        self.assertIn(new.acc_number, self._warnings(bill))
        new.allow_out_payment = True
        self.assertNotIn("bank account", self._warnings(bill))

    def test_due_date_passed(self):
        bill = self._bill("email", invoice_date_due=self.today - timedelta(days=1))
        self.assertIn("already passed", self._warnings(bill))
        self.assertNotIn("already passed", self._warnings(self._bill("email")))

    def test_due_date_against_payment_terms(self):
        term = self.env.ref("account.account_payment_term_30days")
        self.partner_a.property_supplier_payment_term_id = term
        bill = self._bill("email", invoice_payment_term_id=False)
        bill.invoice_payment_term_id = False
        bill.invoice_date_due = self.today + timedelta(days=14)
        self.assertIn("payment terms", self._warnings(bill))
        bill.invoice_date_due = self.today + timedelta(days=30)
        self.assertNotIn("payment terms", self._warnings(bill))

    def test_document_total_and_due_date(self):
        bill = self._bill("peppol")
        bill.incoming_document_total = bill.amount_total
        bill.incoming_document_due_date = bill.invoice_date_due
        warnings = self._warnings(bill)
        self.assertNotIn("states", warnings)
        bill.incoming_document_total = bill.amount_total + 1
        bill.incoming_document_due_date = bill.invoice_date_due + timedelta(days=3)
        warnings = self._warnings(bill)
        self.assertIn("states a total", warnings)
        self.assertIn("states the due date", warnings)

    def test_lines_without_tax(self):
        bill = self._bill("email")
        self.assertNotIn("without a tax", self._warnings(bill))
        bill.invoice_line_ids.tax_ids = [Command.clear()]
        self.assertIn("without a tax: 1", self._warnings(bill))

    def test_checked_bill_shows_nothing(self):
        bill = self._bill("email", invoice_date_due=self.today - timedelta(days=1))
        self.assertTrue(bill.incoming_check_warnings)
        bill.action_incoming_mark_checked()
        self.assertFalse(bill.incoming_check_warnings)

    # -- the document's own facts ----------------------------------------
    def test_xml_facts(self):
        Move = self.env["account.move"]
        facts = Move._incoming_check_xml_facts(etree.fromstring(UBL.encode()))
        self.assertEqual(facts["incoming_document_total"], 123.0)
        self.assertEqual(
            facts["incoming_document_due_date"], fields.Date.to_date("2026-11-19")
        )
        facts = Move._incoming_check_xml_facts(etree.fromstring(CII.encode()))
        self.assertEqual(facts["incoming_document_total"], 246.0)
        self.assertEqual(
            facts["incoming_document_due_date"], fields.Date.to_date("2026-11-19")
        )
        self.assertEqual(
            Move._incoming_check_xml_facts(etree.fromstring(b"<Order/>")), {}
        )

    def test_e_invoice_facts_are_kept_on_a_flagged_bill(self):
        attachment = self.env["ir.attachment"].create(
            {
                "name": "fv-1.xml",
                "raw": UBL.encode(),
                "mimetype": "application/xml",
            }
        )
        Move = self.env["account.move"]
        for channel, expected in (("peppol", 123.0), (None, 0.0)):
            bill = self._bill(channel)
            bill._extend_with_attachments(Move._to_files_data(attachment), new=True)
            self.assertEqual(bill.incoming_document_total, expected)

    # -- finding them ----------------------------------------------------
    def test_dashboard_counts_bills_to_check(self):
        def count():
            self.journal.invalidate_recordset()
            data = self.journal._get_journal_dashboard_data_batched()
            return data[self.journal.id]["number_incoming_to_check"]

        before = count()
        bill = self._bill("peppol")
        self._bill()
        self.assertEqual(count(), before + 1)
        bill.action_incoming_mark_checked()
        self.assertEqual(count(), before)

    def test_filter_finds_them(self):
        bill = self._bill("peppol")
        self._bill()
        found = self.env["account.move"].search(
            [("incoming_to_check", "=", True), ("journal_id", "=", self.journal.id)]
        )
        self.assertEqual(found, bill)
