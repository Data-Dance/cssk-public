"""The e-invoice as a checkbox of 17.0's Send & Print wizard.

17.0 only: 18.0+ offers it as a sending method, and its tests live elsewhere.
The route and the emission are patched: which invoice routes to Peppol is
``test_peppol_route``'s subject, and generating and queueing the UBL is
``_peppol_emit``'s. What is tested here is the wizard's own part — what it
offers, what it defaults, what it hands to ``_peppol_emit``, and that an
e-invoiced invoice is not emailed as well.
"""

from unittest.mock import patch

from odoo.tests import tagged

from odoo.addons.account.tests.test_account_move_send import TestAccountMoveSendCommon


@tagged("post_install", "-at_install")
class TestSendAndPrintEInvoice(TestAccountMoveSendCommon):

    @classmethod
    def setUpClass(cls, chart_template_ref=None):
        super().setUpClass(chart_template_ref=chart_template_ref)
        cls.company_data["company"].write({
            "invoice_is_email": True, "invoice_is_download": False,
            "peppol_send_enabled": True})
        cls.peppol_invoice = cls.init_invoice(
            "out_invoice", partner=cls.partner_a, amounts=[1000], post=True)
        cls.pdf_invoice = cls.init_invoice(
            "out_invoice", partner=cls.partner_b, amounts=[500], post=True)

    def setUp(self):
        super().setUp()
        Move = type(self.env["account.move"])
        peppol_partner = self.partner_a

        def route(move):
            if move.partner_id.commercial_partner_id == peppol_partner:
                return "peppol", ""
            return "pdf", "not for Peppol"

        self.emitted = []

        def emit(move, queue_send=True, raise_on_error=True, attachments=None, pdf_raw=None):
            self.emitted.append((move, attachments, pdf_raw))
            return True

        Message = type(self.env["edi.message"])
        selection = Message._selection_provider
        patcher = patch.object(Message, "_selection_provider",
                               lambda m: selection(m) + [("t_peppol", "T peppol")])
        patcher.start()
        self.addCleanup(patcher.stop)
        for name, value in (("_peppol_provider", lambda move: "t_peppol"),
                            ("_peppol_route", route),
                            ("_peppol_emit", emit)):
            patcher = patch.object(Move, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    # -- what the wizard offers ---------------------------------------------

    def test_an_invoice_for_peppol_is_offered_and_ticked_instead_of_email(self):
        wizard = self.create_send_and_print(self.peppol_invoice)
        self.assertTrue(wizard.enable_edi_peppol)
        self.assertTrue(wizard.checkbox_edi_peppol)
        self.assertFalse(wizard.checkbox_send_mail,
                         "the e-invoice replaces the email default")

    def test_an_invoice_not_for_peppol_is_not_offered(self):
        wizard = self.create_send_and_print(self.pdf_invoice)
        self.assertFalse(wizard.enable_edi_peppol)
        self.assertFalse(wizard.checkbox_edi_peppol)
        self.assertTrue(wizard.checkbox_send_mail)

    def test_a_company_that_does_not_send_e_invoices_is_not_offered(self):
        self.company_data["company"].peppol_send_enabled = False
        wizard = self.create_send_and_print(self.peppol_invoice)
        self.assertFalse(wizard.enable_edi_peppol)

    def test_a_mixed_batch_keeps_the_email_for_the_others(self):
        wizard = self.create_send_and_print(self.peppol_invoice + self.pdf_invoice)
        self.assertTrue(wizard.checkbox_edi_peppol)
        self.assertTrue(wizard.checkbox_send_mail)
        self.assertTrue(wizard.edi_peppol_info)

    # -- what sending does --------------------------------------------------

    def test_sending_hands_the_invoice_and_its_pdf_to_the_emission(self):
        wizard = self.create_send_and_print(self.peppol_invoice)
        wizard.action_send_and_print()
        self.assertEqual(len(self.emitted), 1)
        move, _attachments, pdf_raw = self.emitted[0]
        self.assertEqual(move, self.peppol_invoice)
        self.assertTrue(pdf_raw, "the PDF just rendered, so no copy is embedded")
        self.assertFalse(self._get_mail_message(self.peppol_invoice).filtered(
            lambda m: m.message_type == "comment" and m.partner_ids),
            "an e-invoiced invoice is not emailed as well")

    def test_unticked_it_is_not_sent(self):
        wizard = self.create_send_and_print(self.peppol_invoice)
        wizard.checkbox_edi_peppol = False
        wizard.action_send_and_print()
        self.assertFalse(self.emitted)

    def test_a_batch_e_invoices_one_and_emails_the_other(self):
        wizard = self.create_send_and_print(self.peppol_invoice + self.pdf_invoice)
        moves_data = {
            self.peppol_invoice: {**wizard._get_wizard_values(),
                                  "edi_peppol_emitted": True},
            self.pdf_invoice: wizard._get_wizard_values(),
        }
        with patch.object(type(wizard), "_send_mails") as send_mails:
            wizard._hook_if_success(moves_data)
        mailed = send_mails.call_args[0][0]
        self.assertEqual(list(mailed), [self.pdf_invoice])

    def test_both_ticked_on_one_invoice_sends_both(self):
        wizard = self.create_send_and_print(self.peppol_invoice)
        wizard.checkbox_send_mail = True
        values = {**wizard._get_wizard_values(), "edi_peppol_emitted": True}
        with patch.object(type(wizard), "_send_mails") as send_mails:
            wizard._hook_if_success({self.peppol_invoice: values})
        self.assertEqual(list(send_mails.call_args[0][0]), [self.peppol_invoice])

    def test_email_ticked_back_on_an_all_e_invoice_batch_sends_both(self):
        second = self.init_invoice(
            "out_invoice", partner=self.partner_a, amounts=[200], post=True)
        wizard = self.create_send_and_print(self.peppol_invoice + second)
        self.assertFalse(wizard.checkbox_send_mail)
        wizard.checkbox_send_mail = True
        values = {**wizard._get_wizard_values(), "edi_peppol_emitted": True}
        with patch.object(type(wizard), "_send_mails") as send_mails:
            wizard._hook_if_success({self.peppol_invoice: dict(values), second: dict(values)})
        self.assertEqual(set(send_mails.call_args[0][0]), {self.peppol_invoice, second})

    def test_an_invoice_already_on_its_way_is_not_sent_again(self):
        self.env["edi.message"].sudo().create({
            "name": "already.xml", "provider": "t_peppol", "direction": "out",
            "state": "sent", "doc_family": "peppol",
            "peppol_move_id": self.peppol_invoice.id,
        })
        wizard = self.create_send_and_print(self.peppol_invoice)
        wizard.action_send_and_print()
        self.assertFalse(self.emitted)

    def test_a_failed_emission_is_reported_in_the_wizard(self):
        def fail(move, **kwargs):
            raise ValueError("no Peppol address")

        wizard = self.create_send_and_print(self.peppol_invoice)
        invoice_data = {**wizard._get_wizard_values(), "mail_attachments_widget": []}
        with patch.object(type(self.env["account.move"]), "_peppol_emit", fail):
            wizard._call_web_service_after_invoice_pdf_render(
                {self.peppol_invoice: invoice_data})
        self.assertEqual(invoice_data["error"]["error_title"],
                         "The e-invoice could not be sent")
        self.assertIn("no Peppol address", invoice_data["error"]["errors"])
