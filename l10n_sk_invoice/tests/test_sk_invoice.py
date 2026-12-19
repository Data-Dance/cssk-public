import re

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestSkInvoice(AccountTestInvoicingCommon):
    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.company.country_id = cls.env.ref("base.sk")
        cls.company.partner_id.l10n_sk_dic = "2020999999"

        cls.eu_partner = cls.env["res.partner"].with_context(
            no_vat_validation=True
        ).create({
            "name": "Berlin GmbH",
            "country_id": cls.env.ref("base.de").id,
            "vat": "DE123456788",
            "l10n_sk_dic": "DE-DIC-1",
        })
        cls.sk_partner = cls.env["res.partner"].with_context(
            no_vat_validation=True
        ).create({
            "name": "Bratislava s.r.o.",
            "country_id": cls.env.ref("base.sk").id,
            "vat": "SK2023456787",
            "l10n_sk_dic": "2023456787",
        })
        group = cls.tax_sale_a.tax_group_id.id
        cls.zero_tax = cls.env["account.tax"].create({
            "name": "EU 0%", "amount": 0.0, "amount_type": "percent",
            "type_tax_use": "sale", "tax_group_id": group,
        })
        cls.rc_tax = cls.env["account.tax"].create({
            "name": "RC 0%", "amount": 0.0, "amount_type": "percent",
            "type_tax_use": "sale", "tax_group_id": group,
            "l10n_sk_reverse_charge": True,
        })

    def _invoice(self, partner, tax):
        return self.init_invoice(
            "out_invoice", partner=partner, amounts=[100.0], taxes=tax, post=True
        )

    def test_intra_eu_supply_phrase(self):
        inv = self._invoice(self.eu_partner, self.zero_tax)
        self.assertIn("§43", inv.l10n_sk_legal_notes)
        self.assertIn("Intra-Community", inv.l10n_sk_legal_notes)

    def test_reverse_charge_phrase(self):
        inv = self._invoice(self.sk_partner, self.rc_tax)
        self.assertIn("§69 ods. 12", inv.l10n_sk_legal_notes)

    def test_domestic_standard_has_no_exemption_phrase(self):
        inv = self._invoice(self.sk_partner, self.zero_tax)
        # Domestic 0% with no RC flag -> no §43/§47/§69 phrase auto-added.
        self.assertNotIn("§43", inv.l10n_sk_legal_notes or "")
        self.assertNotIn("§69", inv.l10n_sk_legal_notes or "")

    def test_variable_symbol_from_name(self):
        inv = self._invoice(self.sk_partner, self.zero_tax)
        self.assertEqual(
            inv.l10n_cssk_variable_symbol, re.sub(r"\D", "", inv.name)
        )

    def test_manual_note_appended(self):
        inv = self._invoice(self.sk_partner, self.zero_tax)
        inv.l10n_sk_legal_note_manual = "Tovar dodaný podľa zmluvy č. 5."
        self.assertIn("zmluvy č. 5", inv.l10n_sk_legal_notes)

    def test_report_renders_sk_content(self):
        inv = self._invoice(self.eu_partner, self.zero_tax)
        inv.l10n_cssk_constant_symbol = "0308"
        html = self.env["ir.actions.report"]._render_qweb_html(
            "account.account_invoices", inv.ids
        )[0].decode()
        self.assertIn("DIČ", html)
        self.assertIn("§43", html)
        self.assertIn("0308", html)

    def test_payment_line_has_variable_symbol_and_bic(self):
        bank = self.env["res.bank"].create({"name": "Tatra banka", "bic": "TATRSKBX"})
        account = self.env["res.partner.bank"].create({
            "acc_number": "SK0911000000002929869337",
            "partner_id": self.company.partner_id.id,
            "bank_id": bank.id,
            "allow_out_payment": True,
        })
        inv = self._invoice(self.sk_partner, self.zero_tax)
        inv.partner_bank_id = account
        html = self.env["ir.actions.report"]._render_qweb_html(
            "account.account_invoices", inv.ids
        )[0].decode()
        payment = html[html.index('name="l10n_sk_payment_communication"'):]
        payment = payment[:payment.index("</p>")]
        self.assertIn(inv.l10n_cssk_variable_symbol, payment)
        self.assertNotIn(inv.name, payment)
        self.assertIn("TATRSKBX", payment)
        self.assertNotIn('name="payment_communication"', html)

    def _zero(self, name, scope=False):
        return self.env["account.tax"].create({
            "name": name, "amount": 0.0, "amount_type": "percent",
            "type_tax_use": "sale", "tax_scope": scope,
            "tax_group_id": self.tax_sale_a.tax_group_id.id,
        })

    def test_intra_eu_service_is_reverse_charge_not_section_43(self):
        """A B2B service to an EU customer is not an exempt §43 supply of
        goods; printing §43 contradicted core's article 196 note."""
        inv = self._invoice(self.eu_partner, self.env["account.chart.template"].ref("vy_eu_s"))
        self.assertNotIn("§43", inv.l10n_sk_legal_notes)
        self.assertIn("§15 ods. 1", inv.l10n_sk_legal_notes)
        self.assertIn("Prenesenie daňovej povinnosti", inv.l10n_sk_legal_notes)

    def test_service_product_without_tax_scope_counts_as_service(self):
        product = self.env["product.product"].create(
            {"name": "Consulting", "type": "service"})
        inv = self.init_invoice(
            "out_invoice", partner=self.eu_partner, products=product,
            taxes=self.zero_tax, post=True)
        self.assertNotIn("§43", inv.l10n_sk_legal_notes)
        self.assertIn("§15 ods. 1", inv.l10n_sk_legal_notes)

    def test_mixed_goods_and_services_print_both(self):
        inv = self.init_invoice(
            "out_invoice", partner=self.eu_partner, amounts=[100.0, 50.0],
            taxes=self.zero_tax)
        inv.invoice_line_ids[1].tax_ids = self.env["account.chart.template"].ref("vy_eu_s")
        inv.action_post()
        self.assertIn("§43", inv.l10n_sk_legal_notes)
        self.assertIn("§15 ods. 1", inv.l10n_sk_legal_notes)

    def test_service_export_cites_no_section_47(self):
        us = self.env["res.partner"].create({
            "name": "NY Inc.", "country_id": self.env.ref("base.us").id})
        inv = self._invoice(us, self._zero("0% EXP S", "service"))
        self.assertNotIn("§47", inv.l10n_sk_legal_notes or "")
        goods = self._invoice(us, self._zero("0% EXP G", "consu"))
        self.assertIn("§47", goods.l10n_sk_legal_notes)

    def test_triangular_trade_is_not_section_43(self):
        triangular = self.env["account.chart.template"].ref(
            "vy_eu_t", raise_if_not_found=False)
        if not triangular:
            self.skipTest("the SK chart ships no triangular tax here")
        inv = self._invoice(self.eu_partner, triangular)
        self.assertNotIn("§43", inv.l10n_sk_legal_notes or "")


@tagged("post_install", "-at_install")
class TestSkInvoiceRegistryLabel(AccountTestInvoicingCommon):
    """Core l10n_sk prints the registry number as "ID:" (and translates it as
    "ID:"); a Slovak invoice must say IČO for the supplier and the customer."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.company.country_id = cls.env.ref("base.sk")
        cls.company.company_registry = "11111119"
        cls.customer = cls.env["res.partner"].with_context(no_vat_validation=True).create({
            "name": "Košice a.s.", "is_company": True,
            "country_id": cls.env.ref("base.sk").id, "company_registry": "12345679"})

    def _html(self, lang="en_US"):
        inv = self.init_invoice("out_invoice", partner=self.customer, amounts=[100.0], post=True)
        return self.env["ir.actions.report"].with_context(lang=lang)._render_qweb_html(
            "account.account_invoices", inv.ids)[0].decode()

    def test_supplier_and_customer_say_ico(self):
        html = self._html()
        for registry in ("11111119", "12345679"):
            self.assertRegex(html, r"IČO:\s*<span[^>]*>\s*%s" % registry)
        self.assertNotRegex(html, r"\bID:\s*<span")

    def test_supplier_vat_is_printed_once(self):
        """Core's layout prints the company VAT; l10n_sk printed it again.

        Odoo removed l10n_sk's own line in 19.0 on 2026-10-14 (135758684),
        and this module no longer removes it itself (a missing xpath target
        is a hard error). On an Odoo older than that commit the line is
        still there and the VAT prints twice: that is the checkout, not this
        module, and no other module prints one. The test says which it is
        run on instead of failing for a reason nothing here can change.
        """
        core = self.env.ref("l10n_sk.vat_registry_tax_id_external_layout")
        if "company.vat" in core.arch_db:
            self.skipTest(
                "this Odoo 19.0 predates 135758684 (2026-10-14): core "
                "l10n_sk still prints its own VAT line, so the supplier "
                "VAT is on the invoice twice. Update Odoo.")
        self.company.with_context(no_vat_validation=True).vat = "SK2022749619"
        self.assertEqual(self._html().count("SK2022749619"), 1)


@tagged("post_install", "-at_install")
class TestSkCashLimit(AccountTestInvoicingCommon):
    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.cash = cls.env["account.journal"].search(
            [("company_id", "=", cls.company_data["company"].id), ("type", "=", "cash")],
            limit=1,
        )

    def _invoice(self, amount):
        return self.init_invoice(
            "out_invoice", amounts=[amount], post=True, taxes=self.env["account.tax"]
        )

    def _wizard(self, invoice, amount):
        return (
            self.env["account.payment.register"]
            .with_context(active_model="account.move", active_ids=invoice.ids)
            .create({"journal_id": self.cash.id, "amount": amount})
        )

    def test_exactly_the_limit_is_allowed(self):
        wizard = self._wizard(self._invoice(5000.0), 5000.0)
        self.assertFalse(wizard.l10n_sk_cash_limit_warning)

    def test_above_the_limit_warns(self):
        wizard = self._wizard(self._invoice(5000.01), 5000.01)
        self.assertIn("394/2012", wizard.l10n_sk_cash_limit_warning)

    def test_the_warning_is_in_the_user_s_language(self):
        """It was built where Odoo could not read the language and came
        out English for everybody."""
        if not self.env["res.lang"].search([("code", "=", "sk_SK")]):
            self.skipTest("Slovak is not loaded")
        invoice = self._invoice(5000.01)
        english = self._wizard(invoice, 5000.01).with_context(
            lang="en_US").l10n_sk_cash_limit_warning
        wizard = self._wizard(invoice, 5000.01).with_context(lang="sk_SK")
        wizard.invalidate_recordset(["l10n_sk_cash_limit_warning"])
        slovak = wizard.l10n_sk_cash_limit_warning
        self.assertIn("394/2012", slovak)
        self.assertIn("Platby v hotovosti", slovak)
        self.assertNotEqual(slovak, english)

    def test_split_payments_are_added_together(self):
        invoice = self._invoice(6000.0)
        self._wizard(invoice, 3000.0)._create_payments()
        self.assertTrue(self._wizard(invoice, 2500.0).l10n_sk_cash_limit_warning)

    def test_bank_payment_is_not_limited(self):
        invoice = self._invoice(9000.0)
        bank = self.company_data["default_journal_bank"]
        wizard = self._wizard(invoice, 9000.0)
        wizard.journal_id = bank
        self.assertFalse(wizard.l10n_sk_cash_limit_warning)

    def _cash_line(self, amount, partner=None, **vals):
        values = {
            "journal_id": self.cash.id,
            "date": "2026-06-08",
            "payment_ref": "Hotovosť",
            "amount": amount,
            "partner_id": (partner or self.partner_a).id if partner is not False else False,
        }
        values.update(vals)
        return self.env["account.bank.statement.line"].create(values)

    def _reconcile(self, st_line, invoice):
        _liquidity, suspense, _other = st_line._seek_for_lines()
        receivable = invoice.line_ids.filtered(
            lambda line: line.account_id.account_type == "asset_receivable"
        )
        suspense.with_context(skip_readonly_check=True).account_id = receivable.account_id
        (suspense + receivable).reconcile()

    def test_cash_statement_line_above_the_limit_warns_in_the_chatter(self):
        line = self._cash_line(5000.01)
        self.assertIn("394/2012", line.l10n_sk_cash_limit_warning)
        self.assertIn("394/2012", line.move_id.message_ids[:1].body)

    def test_cash_out_without_a_partner_is_not_a_payment(self):
        line = self._cash_line(-9000.0, partner=False)
        self.assertFalse(line.l10n_sk_cash_limit_warning)

    def test_statement_line_and_payment_add_up(self):
        invoice = self._invoice(6000.0)
        line = self._cash_line(3000.0)
        self.assertFalse(line.l10n_sk_cash_limit_warning)
        self._reconcile(line, invoice)
        self.assertEqual(invoice.amount_residual, 3000.0)
        self.assertTrue(self._wizard(invoice, 2500.0).l10n_sk_cash_limit_warning)
        self.assertFalse(self._wizard(invoice, 1500.0).l10n_sk_cash_limit_warning)
