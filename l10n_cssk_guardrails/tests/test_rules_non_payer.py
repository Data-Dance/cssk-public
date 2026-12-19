# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Suppliers who are not VAT payers: a bill of theirs without VAT is right,
one that deducts VAT is not, and the non-payer position on a VAT payer's bill
loses a deduction. Codes and data only, never the English text."""

from odoo.tests import tagged

from .common import GuardrailsCase


@tagged("post_install", "-at_install")
class TestNonPayerRules(GuardrailsCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.has_flag = "cssk_vat_non_payer" in cls.env[
            "account.fiscal.position"]._fields
        cls.has_registry = "cssk_registry_vat_registered" in cls.env[
            "res.partner"]._fields
        for ctx in cls.countries(cls):
            ctx["non_payer"] = cls._partner(
                "Živnostník %s" % ctx["code"], ctx["code"])
            if cls.has_flag:
                ctx["np_fpos"] = cls.env["account.fiscal.position"].create({
                    "name": "%s domestic non-payer" % ctx["code"],
                    "company_id": ctx["company"].id,
                    "auto_apply": True, "sequence": 1,
                    "country_id": ctx["country"].id,
                    "cssk_vat_non_payer": True,
                })

    def setUp(self):
        super().setUp()
        if not self.has_flag:
            self.skipTest("l10n_cssk_core is not installed")

    def _bill(self, ctx, partner, taxes, fpos=None):
        vals = {"fiscal_position_id": fpos.id} if fpos else {}
        return self._move(ctx, partner, [(ctx["service"], taxes)],
                          move_type="in_invoice", **vals)

    def _without_position(self, ctx, partner, taxes):
        """A bill whose position is cleared: what the rules see when the
        data says nothing about the supplier's VAT status."""
        bill = self._move(ctx, partner, [(ctx["service"], taxes)],
                          move_type="in_invoice", post=False)
        bill.fiscal_position_id = False
        bill.invoice_line_ids.tax_ids = taxes or False
        bill.action_post()
        return bill

    def _registry(self, partner, registered):
        partner.write({"cssk_registry_outcome": "verified",
                       "cssk_registry_vat_registered": registered})

    # ------------------------------------------------------------------
    def test_the_position_applies_on_its_own(self):
        for ctx in self.countries():
            bill = self._move(ctx, ctx["non_payer"], [(ctx["service"], None)],
                              move_type="in_invoice", post=False)
            self.assertEqual(bill.fiscal_position_id, ctx["np_fpos"],
                             ctx["code"])
            # Never to a contact with a VAT number.
            bill = self._move(ctx, ctx["home_business"],
                              [(ctx["service"], None)],
                              move_type="in_invoice", post=False)
            self.assertNotEqual(bill.fiscal_position_id, ctx["np_fpos"],
                                ctx["code"])

    def test_line_no_tax_silent_for_a_non_payer(self):
        for ctx in self.countries():
            bill = self._bill(ctx, ctx["non_payer"], None, ctx["np_fpos"])
            self.assertSilent("LINE_NO_TAX", ctx, bill)
            # The same bill without the position: a missing VAT number
            # alone does not make the supplier a non-payer.
            other = self._without_position(ctx, ctx["non_payer"], None)
            self.assertFalse(other.fiscal_position_id)
            self.assertFires("LINE_NO_TAX", ctx, other)
            # ... and sales to such a contact still need their VAT.
            invoice = self._move(ctx, ctx["non_payer"],
                                 [(ctx["service"], None)])
            self.assertEqual(invoice.fiscal_position_id, ctx["np_fpos"])
            self.assertFires("LINE_NO_TAX", ctx, invoice)

    def test_bill_vat_from_non_payer(self):
        for ctx in self.countries():
            bill = self._bill(ctx, ctx["non_payer"], ctx["vat_purchase"],
                              ctx["np_fpos"])
            hits = self._fired_on("BILL_VAT_FROM_NON_PAYER", ctx, bill)
            self.assertTrue(hits, ctx["code"])
            self.assertEqual(hits[0]["severity"], "error")
            for taxes in (None, ctx["not_subject"], ctx["rc_purchase"]):
                silent = self._bill(ctx, ctx["non_payer"], taxes,
                                    ctx["np_fpos"])
                self.assertSilent("BILL_VAT_FROM_NON_PAYER", ctx, silent)
            # A VAT payer's bill under its own position is none of this.
            payer = self._bill(ctx, ctx["home_business"], ctx["vat_purchase"])
            self.assertSilent("BILL_VAT_FROM_NON_PAYER", ctx, payer)

    def test_registry_says_non_payer(self):
        if not self.has_registry:
            self.skipTest("l10n_cssk_registry_verify is not installed")
        for ctx in self.countries():
            supplier = self._partner("Registry %s" % ctx["code"], ctx["code"])
            vat_bill = self._without_position(ctx, supplier,
                                              ctx["vat_purchase"])
            no_tax = self._without_position(ctx, supplier, None)
            self.assertSilent("BILL_VAT_FROM_NON_PAYER", ctx, vat_bill)
            self.assertFires("LINE_NO_TAX", ctx, no_tax)
            self._registry(supplier, False)
            hits = self._fired_on("BILL_VAT_FROM_NON_PAYER", ctx, vat_bill)
            self.assertTrue(hits, ctx["code"])
            self.assertEqual(hits[0]["severity"], "warning")
            self.assertSilent("LINE_NO_TAX", ctx, no_tax)
            self._registry(supplier, True)
            self.assertSilent("BILL_VAT_FROM_NON_PAYER", ctx, vat_bill)
            self.assertFires("LINE_NO_TAX", ctx, no_tax)

    def test_non_payer_position_on_a_vat_payer(self):
        sk, cz = self.ctx["SK"], self.ctx["CZ"]
        bill = self._bill(sk, sk["home_business"], None, sk["np_fpos"])
        self.assertEqual(bill.fiscal_position_id, sk["np_fpos"])
        self.assertFires("BILL_NON_PAYER_FPOS_VAT_PAYER", sk, bill)
        # A Czech DIČ is held by non-payers too: only the register counts.
        bill = self._bill(cz, cz["home_business"], None, cz["np_fpos"])
        self.assertSilent("BILL_NON_PAYER_FPOS_VAT_PAYER", cz, bill)
        if self.has_registry:
            self._registry(cz["home_business"].commercial_partner_id, True)
            self.assertFires("BILL_NON_PAYER_FPOS_VAT_PAYER", cz, bill)
        for ctx in self.countries():
            ok = self._bill(ctx, ctx["non_payer"], None, ctx["np_fpos"])
            self.assertSilent("BILL_NON_PAYER_FPOS_VAT_PAYER", ctx, ok)

    def test_fpos_order_knows_the_non_payer_position(self):
        for ctx in self.countries():
            domestic = self.env["account.fiscal.position"].create({
                "name": "%s domestic payer" % ctx["code"],
                "company_id": ctx["company"].id,
                "auto_apply": True, "sequence": 2, "vat_required": True,
                "country_id": ctx["country"].id,
            })
            self.assertSilent("FPOS_ORDER", ctx, domestic)
            self.assertSilent("FPOS_ORDER", ctx, ctx["np_fpos"])
            # Behind a position that takes everyone, it is never reached.
            catch_all = self.env["account.fiscal.position"].create({
                "name": "%s domestic all" % ctx["code"],
                "company_id": ctx["company"].id,
                "auto_apply": True, "sequence": 0,
                "country_id": ctx["country"].id,
            })
            self.assertFires("FPOS_ORDER", ctx, ctx["np_fpos"])
            catch_all.unlink()
