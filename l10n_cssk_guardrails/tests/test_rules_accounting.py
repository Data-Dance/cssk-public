# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The accounting rules (the accountant's list of her most common errors).
Assertions match rule codes and data, never the English text, so the suite
passes with sk_SK or cs_CZ loaded."""

from unittest.mock import patch

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form, tagged

from .common import D1, D2, DAY, GuardrailsCase

ACCOUNTING_RULES = {"PARTNER_ACCOUNT_TYPE", "INVOICE_NO_RECEIVABLE",
                    "PAYMENT_UNMATCHED"}


@tagged("post_install", "-at_install")
class TestAccountingRules(GuardrailsCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for ctx in cls.countries(cls):
            company = ctx["company"]
            Account = cls.env["account.account"].with_company(company)
            ctx["receivable"] = Account.search([
                ("company_ids", "in", company.ids),
                ("account_type", "=", "asset_receivable")], limit=1)
            ctx["payable"] = Account.search([
                ("company_ids", "in", company.ids),
                ("account_type", "=", "liability_payable")], limit=1)
            ctx["bank_journal"] = cls.env["account.journal"].search([
                ("company_id", "=", company.id), ("type", "=", "bank")],
                limit=1)

    def _customer(self, ctx, name, receivable=None, payable=None):
        partner = self._partner("%s %s" % (name, ctx["code"]), ctx["code"])
        own = partner.with_company(ctx["company"])
        if receivable:
            own.property_account_receivable_id = receivable
        if payable:
            own.property_account_payable_id = payable
        return partner

    # ------------------------------------------------------------------
    # Category
    # ------------------------------------------------------------------
    def test_categories(self):
        rules = self.Rule.search([])
        self.assertEqual(
            set(rules.filtered(lambda r: r.category == "accounting")
                .mapped("code")) & (ACCOUNTING_RULES | {"LINE_NO_TAX"}),
            ACCOUNTING_RULES)
        for code in ("LINE_NO_TAX", "LINE_TAX_OVERRIDDEN",
                     "SALE_DOMESTIC_VAT_EU", "TAX_NO_TAGS"):
            self.assertEqual(self._rule(code).category, "vat", code)
        for code in ACCOUNTING_RULES:
            self.assertFalse(self._rule(code).filing_keys, code)
        for code in ("LINE_NO_TAX", "LINE_TAX_OVERRIDDEN"):
            self.assertEqual(self._rule(code)._filing_keys(),
                             {"vat_return", "control_statement"}, code)

    def test_finding_carries_category_and_sweep_filters_it(self):
        ctx = self.ctx["SK"]
        move = self._move(ctx, ctx["home_business"], [(ctx["service"], None)])
        sweep = Form(self.env["cssk.guardrail.sweep"].with_company(
            ctx["company"]))
        sweep.company_id = ctx["company"]
        sweep.date_from, sweep.date_to = D1, D2
        sweep.category = "accounting"
        sweep.save().action_run()
        Finding = self.env["cssk.guardrail.finding"]
        domain = [("company_id", "=", ctx["company"].id),
                  ("res_model", "=", "account.move"), ("res_id", "=", move.id)]
        # LINE_NO_TAX is a VAT check: not run by an accounting-only sweep.
        self.assertFalse(Finding.search(domain + [
            ("rule_code", "=", "LINE_NO_TAX")]))
        self.engine.with_company(ctx["company"]).run_sweep(
            ctx["company"], D1, D2, self._rule("LINE_NO_TAX"))
        finding = Finding.search(domain + [("rule_code", "=", "LINE_NO_TAX")])
        self.assertEqual(finding.category, "vat")

    def _own_receivable(self, ctx, name):
        """A partner with a receivable account of its own, so that the
        account can be retyped without touching the other fixtures."""
        account = ctx["receivable"].copy({"code": "311%03d" % (
            self.env["account.account"].search_count([]) % 1000)})
        partner = self._customer(ctx, name, receivable=account)
        return partner, account

    def _retype(self, account):
        """What an import or a later change in the chart does: the account
        is no longer of the type Receivable. Odoo allows it while nothing on
        the account is reconciled."""
        account.write({"account_type": "asset_current", "reconcile": False})

    # ------------------------------------------------------------------
    # PARTNER_ACCOUNT_TYPE
    # ------------------------------------------------------------------
    def test_wrong_account_blocks_a_new_invoice(self):
        """Why the rule exists in Odoo 19: an invoice to such a contact
        cannot even be saved, and the message does not say why."""
        ctx = self.ctx["SK"]
        partner = self._customer(ctx, "Blocked", receivable=ctx["income"])
        with self.assertRaises(UserError):
            self._move(ctx, partner, [(ctx["service"], ctx["vat"])])

    def test_partner_account_type_fires(self):
        for ctx in self.countries():
            wrong_rec = self._customer(ctx, "Wrong receivable")
            wrong_pay = self._customer(ctx, "Wrong payable")
            self._move(ctx, wrong_rec, [(ctx["service"], ctx["vat"])])
            self._move(ctx, wrong_pay, [(ctx["service"], ctx["vat_purchase"])],
                       move_type="in_invoice")
            # Changed after trading (an import, a mass edit).
            wrong_rec.with_company(ctx["company"]) \
                .property_account_receivable_id = ctx["income"]
            wrong_pay.with_company(ctx["company"]) \
                .property_account_payable_id = ctx["expense"]
            hits = self._fired_on("PARTNER_ACCOUNT_TYPE", ctx, wrong_rec)
            self.assertEqual([r["key"] for r in hits], ["receivable"],
                             ctx["code"])
            hits = self._fired_on("PARTNER_ACCOUNT_TYPE", ctx, wrong_pay)
            self.assertEqual([r["key"] for r in hits], ["payable"],
                             ctx["code"])
            # Asked about the partner directly (the sweep's re-check).
            self.assertFires("PARTNER_ACCOUNT_TYPE", ctx, wrong_rec,
                             date_from=None, date_to=None, records=wrong_rec)

    def test_partner_account_type_retyped_account(self):
        for ctx in self.countries():
            partner, account = self._own_receivable(ctx, "Retyped")
            self._move(ctx, partner, [(ctx["service"], ctx["vat"])])
            self.assertSilent("PARTNER_ACCOUNT_TYPE", ctx, partner)
            self._retype(account)
            self.assertFires("PARTNER_ACCOUNT_TYPE", ctx, partner)

    def test_partner_account_type_silent(self):
        for ctx in self.countries():
            right = self._customer(ctx, "Right accounts",
                                   receivable=ctx["receivable"],
                                   payable=ctx["payable"])
            self._move(ctx, right, [(ctx["service"], ctx["vat"])])
            # Wrong, but not traded with in the period: not judged.
            idle = self._customer(ctx, "Idle", receivable=ctx["income"])
            self.assertSilent("PARTNER_ACCOUNT_TYPE", ctx, right)
            self.assertSilent("PARTNER_ACCOUNT_TYPE", ctx, idle)
            # The company default is right in a fresh chart.
            self.assertSilent("PARTNER_ACCOUNT_TYPE", ctx, ctx["company"])

    def test_partner_account_type_company_default(self):
        for ctx in self.countries():
            company = ctx["company"]
            self.env["ir.default"].set(
                "res.partner", "property_account_receivable_id",
                ctx["income"].id, company_id=company.id)
            hits = self._fired_on("PARTNER_ACCOUNT_TYPE", ctx, company)
            self.assertEqual([(r["key"], r["severity"]) for r in hits],
                             [("receivable", "error")], ctx["code"])
            self.assertFires("PARTNER_ACCOUNT_TYPE", ctx, company,
                             date_from=None, date_to=None, records=company)

    # ------------------------------------------------------------------
    # INVOICE_NO_RECEIVABLE
    # ------------------------------------------------------------------
    def test_invoice_no_receivable_retyped_account(self):
        """The accountant's case: the invoice is Paid although nobody paid
        it, because its receivable account is no longer of that type."""
        for ctx in self.countries():
            partner, account = self._own_receivable(ctx, "Paid at once")
            invoice = self._move(ctx, partner, [(ctx["service"], ctx["vat"])])
            draft = self._move(ctx, partner, [(ctx["service"], ctx["vat"])],
                               post=False)
            self.assertEqual(invoice.payment_state, "not_paid")
            self.assertSilent("INVOICE_NO_RECEIVABLE", ctx, invoice)
            self._retype(account)
            # Odoo zeroes what is left to pay on the account's lines (the
            # stored payment state follows at the next recompute).
            term = invoice.line_ids.filtered(
                lambda line: line.display_type == "payment_term")
            self.assertEqual(term.amount_residual, 0.0, ctx["code"])
            self.assertFires("INVOICE_NO_RECEIVABLE", ctx, invoice)
            # A draft, when the banner asks about it.
            self.assertFires("INVOICE_NO_RECEIVABLE", ctx, draft,
                             date_from=None, date_to=None, records=draft)

    def test_invoice_no_receivable_without_term_line(self):
        """An imported document with no line of the amount due."""
        for ctx in self.countries():
            for move_type in ("out_invoice", "in_invoice"):
                move = self._move(ctx, ctx["home_business"],
                                  [(ctx["service"], None)],
                                  move_type=move_type)
                self.assertSilent("INVOICE_NO_RECEIVABLE", ctx, move)
                term = move.line_ids.filtered(
                    lambda line: line.display_type == "payment_term")
                self.env.cr.execute(
                    "UPDATE account_move_line SET display_type = 'product' "
                    "WHERE id IN %s", [tuple(term.ids)])
                move.invalidate_recordset()
                move.line_ids.invalidate_recordset()
                self.assertFires("INVOICE_NO_RECEIVABLE", ctx, move)

    def test_invoice_no_receivable_silent(self):
        for ctx in self.countries():
            right = self._customer(ctx, "Right", receivable=ctx["receivable"])
            invoice = self._move(ctx, right, [(ctx["service"], ctx["vat"])])
            bill = self._move(ctx, right,
                              [(ctx["service"], ctx["vat_purchase"])],
                              move_type="in_invoice")
            self.assertEqual(invoice.payment_state, "not_paid")
            for move in (invoice, bill):
                self.assertSilent("INVOICE_NO_RECEIVABLE", ctx, move)
            # Nothing to pay: a zero total is left alone.
            partner, account = self._own_receivable(ctx, "Zero")
            zero = self._move(ctx, partner, [(ctx["service"], ctx["vat"])],
                              post=False)
            zero.invoice_line_ids.price_unit = 0.0
            zero.action_post()
            self._retype(account)
            self.assertSilent("INVOICE_NO_RECEIVABLE", ctx, zero)

    def test_invoice_no_receivable_fixed_by_recomputing(self):
        """The steps work: fix the contact, reset, select it again, post."""
        ctx = self.ctx["SK"]
        partner, account = self._own_receivable(ctx, "Fixed")
        invoice = self._move(ctx, partner, [(ctx["service"], ctx["vat"])])
        self._retype(account)
        self.assertFires("INVOICE_NO_RECEIVABLE", ctx, invoice)
        partner.with_company(ctx["company"]).property_account_receivable_id = \
            ctx["receivable"]
        invoice.button_draft()
        with Form(invoice) as form:
            form.partner_id = ctx["home_business"]
            form.partner_id = partner
        invoice.action_post()
        self.assertEqual(invoice.payment_state, "not_paid")
        self.assertSilent("INVOICE_NO_RECEIVABLE", ctx, invoice)

    # ------------------------------------------------------------------
    # LINE_NO_TAX
    # ------------------------------------------------------------------
    def test_line_no_tax_fires(self):
        for ctx in self.countries():
            sale = self._move(ctx, ctx["home_business"],
                              [(ctx["service"], ctx["vat"]),
                               (ctx["goods"], None)])
            bill = self._move(ctx, ctx["home_business"],
                              [(ctx["goods"], None)], move_type="in_invoice")
            for move in (sale, bill):
                hits = self._fired_on("LINE_NO_TAX", ctx, move)
                self.assertEqual(len(hits), 1, ctx["code"])
                self.assertEqual(hits[0]["facts"][0][1], ctx["goods"].id)

    def test_line_no_tax_silent(self):
        for ctx in self.countries():
            taxed = self._move(ctx, ctx["home_business"],
                               [(ctx["service"], ctx["vat"])])
            # Outside the scope of VAT, booked the right way: a 0 % tax.
            out_of_scope = self._move(ctx, ctx["home_business"],
                                      [(ctx["service"], ctx["not_subject"])],
                                      move_type="in_invoice")
            zero = self._move(ctx, ctx["home_business"],
                              [(ctx["service"], None)], post=False)
            zero.invoice_line_ids.price_unit = 0.0
            zero.action_post()
            for move in (taxed, out_of_scope, zero):
                self.assertSilent("LINE_NO_TAX", ctx, move)

    def _add_free_line(self, move, amount):
        """A line without a product or tax, as an extraction or a person
        types it."""
        move.write({"invoice_line_ids": [Command.create({
            "name": "free line", "price_unit": amount, "quantity": 1.0,
            "account_id": move.invoice_line_ids[:1].account_id.id,
            "tax_ids": [Command.clear()]})]})

    def test_line_no_tax_rounding_and_advance_lines_silent(self):
        """A rounding difference booked as a line (no product, within half a
        cent per line plus two cents), and an advance deducted (a negative
        line without a product), are no supply."""
        for ctx in self.countries():
            for amount, fires in ((0.01, False), (-0.03, False),
                                  (0.50, True), (-50.0, False)):
                for move_type in ("in_invoice", "out_invoice"):
                    tax = ctx["vat_purchase" if move_type == "in_invoice"
                              else "vat"]
                    move = self._move(ctx, ctx["home_business"],
                                      [(ctx["service"], tax)],
                                      move_type=move_type, post=False)
                    self._add_free_line(move, amount)
                    move.action_post()
                    if fires:
                        self.assertFires("LINE_NO_TAX", ctx, move)
                    else:
                        self.assertSilent("LINE_NO_TAX", ctx, move)

    def test_line_no_tax_down_payment_silent(self):
        if "is_downpayment" not in self.env["account.move.line"]._fields:
            self.skipTest("sale is not installed")
        ctx = self.ctx["SK"]
        move = self._move(ctx, ctx["home_business"],
                          [(ctx["service"], None)], post=False)
        move.invoice_line_ids.is_downpayment = True
        move.action_post()
        self.assertSilent("LINE_NO_TAX", ctx, move)

    def test_line_no_tax_not_a_vat_payer(self):
        for ctx in self.countries():
            move = self._move(ctx, ctx["home_business"],
                              [(ctx["service"], None)])
            self.assertFires("LINE_NO_TAX", ctx, move)
            vat = ctx["company"].vat
            # No VAT number (and no registration recorded): not a payer.
            ctx["company"].partner_id.vat = False
            self.assertSilent("LINE_NO_TAX", ctx, move)
            ctx["company"].partner_id.vat = vat
            with patch.object(type(self.engine), "_vat_payer_on",
                              lambda self, company, day: False):
                self.assertSilent("LINE_NO_TAX", ctx, move)

    def test_vat_payer_from_registration_module(self):
        """With our registration modules, the recorded category and date
        decide: a non-payer category is not a payer even with a VAT number,
        and nothing before the registration date is taxed."""
        fields_ = self.env["res.partner"]._fields
        cases = (("SK", "l10n_sk", "4", "7"),
                 ("CZ", "l10n_cz", "payer", "identified"))
        ran = False
        for code, prefix, payer, nonpayer in cases:
            if "%s_vat_payer_since" % prefix not in fields_:
                continue
            ran = True
            company = self.ctx[code]["company"]
            partner = company.partner_id
            partner["%s_vat_payer_since" % prefix] = DAY
            self.assertTrue(self.engine._vat_payer_on(company, DAY), code)
            self.assertFalse(self.engine._vat_payer_on(
                company, DAY.replace(day=1)), code)
            partner["%s_vat_registration_category" % prefix] = nonpayer
            self.assertFalse(self.engine._vat_payer_on(company, DAY), code)
            partner["%s_vat_registration_category" % prefix] = payer
            self.assertTrue(self.engine._vat_payer_on(company, DAY), code)
        if not ran:
            self.skipTest("no VAT registration module installed")

    # ------------------------------------------------------------------
    # LINE_TAX_OVERRIDDEN
    # ------------------------------------------------------------------
    def test_line_tax_overridden_fires(self):
        for ctx in self.countries():
            ctx["service"].taxes_id = ctx["vat"]
            ctx["goods"].supplier_taxes_id = ctx["vat_purchase"]
            sale = self._move(ctx, ctx["home_business"],
                              [(ctx["service"], ctx["eu_services"])])
            bill = self._move(ctx, ctx["home_business"],
                              [(ctx["goods"], ctx["rc_purchase"])],
                              move_type="in_invoice")
            for move in (sale, bill):
                self.assertFires("LINE_TAX_OVERRIDDEN", ctx, move)

    def test_line_tax_overridden_silent(self):
        for ctx in self.countries():
            ctx["service"].taxes_id = ctx["vat"]
            proposed = self._move(ctx, ctx["home_business"],
                                  [(ctx["service"], ctx["vat"])])
            # The product has no purchase tax of its own: no opinion.
            generic = self._move(ctx, ctx["home_business"],
                                 [(ctx["goods"], ctx["rc_purchase"])],
                                 move_type="in_invoice")
            for move in (proposed, generic):
                self.assertSilent("LINE_TAX_OVERRIDDEN", ctx, move)
            # A line without a product.
            free = self._move(ctx, ctx["home_business"],
                              [(ctx["service"], ctx["eu_services"])],
                              post=False)
            free.invoice_line_ids.product_id = False
            free.invoice_line_ids.tax_ids = ctx["eu_services"]
            free.action_post()
            self.assertSilent("LINE_TAX_OVERRIDDEN", ctx, free)

    def test_line_tax_overridden_ignores_an_equivalent_tax(self):
        """A chart that splits a rate into service and goods taxes ("23%"
        vs "23% S"): a line posted with the old tax books and reports the
        same as the product's new one, so it is no finding. A copy that
        reports elsewhere (another tax grid) still is."""
        for ctx in self.countries():
            ctx["service"].taxes_id = ctx["vat"]
            # An explicit "Tax Excluded" equals the company default of
            # excluded: compared by effect, as on a chart split in prod data.
            twin = ctx["vat"].copy({
                "name": "twin %s" % ctx["code"], "tax_scope": "service",
                "price_include_override": (
                    "tax_included" if ctx["vat"].price_include
                    else "tax_excluded")})
            for old, new in zip(ctx["vat"].invoice_repartition_line_ids,
                                twin.invoice_repartition_line_ids):
                new.tag_ids = old.tag_ids
            for old, new in zip(ctx["vat"].refund_repartition_line_ids,
                                twin.refund_repartition_line_ids):
                new.tag_ids = old.tag_ids
            self.assertTrue(self.engine._taxes_equivalent(twin, ctx["vat"]))
            same = self._move(ctx, ctx["home_business"],
                              [(ctx["service"], twin)])
            self.assertSilent("LINE_TAX_OVERRIDDEN", ctx, same)

            other = ctx["vat"].copy({"name": "other %s" % ctx["code"]})
            tag = self.env["account.account.tag"].create({
                "name": "elsewhere %s" % ctx["code"],
                "applicability": "taxes",
                "country_id": ctx["company"].account_fiscal_country_id.id})
            other.invoice_repartition_line_ids.filtered(
                lambda r: r.repartition_type == "tax").tag_ids = tag
            self.assertFalse(self.engine._taxes_equivalent(other, ctx["vat"]))
            moved = self._move(ctx, ctx["home_business"],
                               [(ctx["service"], other)])
            self.assertFires("LINE_TAX_OVERRIDDEN", ctx, moved)

    def test_line_tax_overridden_leaves_no_tax_to_line_no_tax(self):
        for ctx in self.countries():
            ctx["service"].taxes_id = ctx["vat"]
            move = self._move(ctx, ctx["home_business"],
                              [(ctx["service"], None)])
            self.assertSilent("LINE_TAX_OVERRIDDEN", ctx, move)
            self.assertFires("LINE_NO_TAX", ctx, move)

    def test_line_tax_overridden_follows_fiscal_position(self):
        """Odoo's own mapping decides: the fiscal position's tax is the
        proposal, and the product's unmapped tax is then the override."""
        for ctx in self.countries():
            ctx["service"].taxes_id = ctx["vat"]
            fpos = self.env["account.fiscal.position"].create({
                "name": "EU B2B %s" % ctx["code"],
                "company_id": ctx["company"].id})
            ctx["eu_services"].write({
                "fiscal_position_ids": [Command.link(fpos.id)],
                "original_tax_ids": [Command.link(ctx["vat"].id)]})
            mapped = self._move(ctx, self.partners["de_business"],
                                [(ctx["service"], ctx["eu_services"])],
                                fiscal_position_id=fpos.id)
            unmapped = self._move(ctx, self.partners["de_business"],
                                  [(ctx["service"], ctx["vat"])],
                                  fiscal_position_id=fpos.id)
            self.assertSilent("LINE_TAX_OVERRIDDEN", ctx, mapped)
            hits = self._fired_on("LINE_TAX_OVERRIDDEN", ctx, unmapped)
            self.assertTrue(hits, ctx["code"])
            self.assertEqual(hits[0]["facts"][0][2], tuple(ctx["eu_services"].ids))

    # ------------------------------------------------------------------
    # PAYMENT_UNMATCHED
    # ------------------------------------------------------------------
    def _payment(self, ctx, partner, amount, payment_type="inbound"):
        payment = self.env["account.payment"].with_company(
            ctx["company"]).create({
                "amount": amount, "date": DAY,
                "payment_type": payment_type,
                "partner_type": "customer" if payment_type == "inbound"
                else "supplier",
                "partner_id": partner.id if partner else False,
                "journal_id": ctx["bank_journal"].id,
            })
        payment.action_post()
        self.assertTrue(payment.move_id, "the payment must have an entry")
        return payment

    def _term_line(self, move):
        return move.line_ids.filtered(
            lambda line: line.account_id.account_type in (
                "asset_receivable", "liability_payable"))

    def test_payment_unmatched_fires(self):
        for ctx in self.countries():
            partner = self._customer(ctx, "Payer")
            self._move(ctx, partner, [(ctx["service"], ctx["vat"])])
            payment = self._payment(ctx, partner, 60.0)
            self.assertFires("PAYMENT_UNMATCHED", ctx, payment.move_id)
            # Asked about the entry directly (the sweep's re-check).
            self.assertFires("PAYMENT_UNMATCHED", ctx, payment.move_id,
                             date_from=None, date_to=None,
                             records=payment.move_id)

    def test_payment_unmatched_overpayment_with_another_open_invoice(self):
        """Matched to one invoice, the rest left beside a second one."""
        for ctx in self.countries():
            partner = self._customer(ctx, "Overpayer")
            first = self._move(ctx, partner, [(ctx["service"], None)])
            self._move(ctx, partner, [(ctx["service"], None)])
            payment = self._payment(ctx, partner, 150.0)
            (self._term_line(first) | self._term_line(payment.move_id)) \
                .reconcile()
            self.assertEqual(first.payment_state, "paid")
            self.assertFires("PAYMENT_UNMATCHED", ctx, payment.move_id)

    def test_payment_unmatched_silent(self):
        for ctx in self.countries():
            # Matched partially: right, the rest stays open on the invoice.
            partner = self._customer(ctx, "Partial")
            invoice = self._move(ctx, partner, [(ctx["service"], None)])
            payment = self._payment(ctx, partner, 60.0)
            (self._term_line(invoice) | self._term_line(payment.move_id)) \
                .reconcile()
            self.assertEqual(invoice.payment_state, "partial")
            self.assertSilent("PAYMENT_UNMATCHED", ctx, payment.move_id)
            # Nothing open to match: an advance.
            advance = self._payment(ctx, self._customer(ctx, "Advance"), 50.0)
            self.assertSilent("PAYMENT_UNMATCHED", ctx, advance.move_id)
            # A customer's payment does not match the same partner's bill.
            vendor = self._customer(ctx, "Both sides")
            self._move(ctx, vendor, [(ctx["service"], None)],
                       move_type="in_invoice")
            other = self._payment(ctx, vendor, 40.0)
            self.assertSilent("PAYMENT_UNMATCHED", ctx, other.move_id)

    def test_payment_unmatched_without_partner(self):
        for ctx in self.countries():
            payment = self._payment(ctx, None, 30.0)
            hits = self._fired_on("PAYMENT_UNMATCHED", ctx, payment.move_id)
            self.assertTrue(hits, ctx["code"])
            self.assertTrue(hits[0]["facts"][0][2], ctx["code"])

    def test_payment_unmatched_resolved_by_matching(self):
        ctx = self.ctx["SK"]
        partner = self._customer(ctx, "Resolved")
        invoice = self._move(ctx, partner, [(ctx["service"], None)])
        payment = self._payment(ctx, partner, 60.0)
        rule = self._rule("PAYMENT_UNMATCHED")
        engine = self.engine.with_company(ctx["company"])
        engine.run_sweep(ctx["company"], D1, D2, rule)
        finding = self.env["cssk.guardrail.finding"].search([
            ("rule_id", "=", rule.id), ("res_id", "=", payment.move_id.id),
            ("res_model", "=", "account.move")])
        self.assertEqual(finding.state, "open")
        (self._term_line(invoice) | self._term_line(payment.move_id)) \
            .reconcile()
        engine.run_sweep(ctx["company"], D1, D2, rule)
        self.assertEqual(finding.state, "resolved")

    # ------------------------------------------------------------------
    # Banner and filing panels
    # ------------------------------------------------------------------
    def test_on_the_banner(self):
        from lxml import html
        for ctx in self.countries():
            ctx["company"].cssk_guardrails_banner = True
            ctx["service"].taxes_id = ctx["vat"]
            partner, account = self._own_receivable(ctx, "Banner")
            move = self._move(ctx, partner,
                              [(ctx["service"], ctx["eu_services"]),
                               (ctx["goods"], None)], post=False)
            self._retype(account)
            move.invalidate_recordset()
            tree = html.fromstring(str(move.cssk_guardrail_banner))
            codes = {li.get("data-cssk-rule") for li in tree.iter("li")}
            self.assertLessEqual(
                {"INVOICE_NO_RECEIVABLE", "LINE_NO_TAX",
                 "LINE_TAX_OVERRIDDEN"}, codes, ctx["code"])
            # Sweep-only rules stay off it.
            self.assertFalse(codes & {"PARTNER_ACCOUNT_TYPE",
                                      "PAYMENT_UNMATCHED"}, ctx["code"])
            findings = move._cssk_guardrail_open_findings()
            self.assertEqual(
                set(findings.mapped("rule_code")),
                {"INVOICE_NO_RECEIVABLE", "LINE_NO_TAX",
                 "LINE_TAX_OVERRIDDEN"}, ctx["code"])
            self.assertEqual(set(findings.mapped("category")),
                             {"vat", "accounting"})

    def test_tax_rules_reach_the_vat_panels(self):
        for ctx in self.countries():
            move = self._move(ctx, ctx["home_business"],
                              [(ctx["service"], None)])
            for key in ("vat_return", "control_statement"):
                results = self.engine.filing_results(
                    key, ctx["company"], D1, D2)
                self.assertIn(("LINE_NO_TAX", move),
                              {(r.code, res["record"]) for r, res in results},
                              (ctx["code"], key))
            results = self.engine.filing_results(
                "ec_summary", ctx["company"], D1, D2)
            self.assertNotIn("LINE_NO_TAX", {r.code for r, _res in results})
