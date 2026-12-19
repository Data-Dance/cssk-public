# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from datetime import date
from unittest.mock import patch

from odoo.tests import tagged

from .common import GuardrailsCase


@tagged("post_install", "-at_install")
class TestDocumentRules(GuardrailsCase):

    # SALE_DOMESTIC_VAT_EU ---------------------------------------------
    def test_domestic_vat_to_eu_business_fires(self):
        for ctx in self.countries():
            move = self._move(ctx, self.partners["de_business"],
                              [(ctx["service"], ctx["vat"])])
            self.assertFires("SALE_DOMESTIC_VAT_EU", ctx, move)

    def test_domestic_vat_legitimate_cases_silent(self):
        for ctx in self.countries():
            # Intra-EU tax applied: right.
            right = self._move(ctx, self.partners["de_business"],
                               [(ctx["service"], ctx["eu_services"])])
            # A consumer: domestic VAT is right.
            consumer = self._move(ctx, self.partners["de_consumer"],
                                  [(ctx["service"], ctx["vat"])])
            # Goods that stay at home (delivered to a domestic address).
            stays = self._move(ctx, self.partners["de_business"],
                               [(ctx["goods"], ctx["vat"])],
                               partner_shipping_id=ctx["home_address"].id)
            # A foreign company quoting a home VAT number.
            registered = self._move(ctx, ctx["foreign_registered_here"],
                                    [(ctx["service"], ctx["vat"])])
            for move in (right, consumer, stays, registered):
                self.assertSilent("SALE_DOMESTIC_VAT_EU", ctx, move)

    def test_domestic_vat_vies_invalid_silent(self):
        """VIES answered that the number is not valid: the customer is not
        shown to be identified for VAT, so the domestic VAT Odoo chose is
        right. PARTNER_VIES reports the number; this rule stays silent. A
        number never checked, or Odoo's unconfirmed flag, still fires."""
        engine_cls = type(self.engine)
        for result, fires in (("invalid", False), ("unchecked", True),
                              ("unconfirmed", True), ("off", True),
                              ("valid", True)):
            evidence = {"source": "cssk", "result": result,
                        "date": date(2026, 10, 1)}
            with patch.object(engine_cls, "_vies_evidence",
                              lambda self, *a, ev=evidence: dict(ev)):
                for ctx in self.countries():
                    move = self._move(ctx, self.partners["de_business"],
                                      [(ctx["service"], ctx["vat"])])
                    if fires:
                        self.assertFires("SALE_DOMESTIC_VAT_EU", ctx, move)
                    else:
                        self.assertSilent("SALE_DOMESTIC_VAT_EU", ctx, move)

    def test_domestic_vat_vies_invalid_logged_silent(self):
        """The same with l10n_cssk_vies's dated log: invalid before the
        invoice date silences the rule, invalid only after it does not (it
        says nothing about the invoice date), and PARTNER_VIES still
        reports the number."""
        if "cssk.vies.check" not in self.env:
            self.skipTest("l10n_cssk_vies is not installed")
        for ctx in self.countries():
            before = self._partner("DE invalid %s" % ctx["code"], "DE",
                                   "DE123456788")
            after = self._partner("DE later %s" % ctx["code"], "DE",
                                  "DE123456788")
            for partner, day in ((before, "2026-10-01 10:00:00"),
                                 (after, "2026-11-20 10:00:00")):
                self.env["cssk.vies.check"].sudo().create({
                    "partner_id": partner.id,
                    "company_id": ctx["company"].id,
                    "vat": "DE123456788", "result": "invalid",
                    "check_date": day})
            silent = self._move(ctx, before, [(ctx["service"], ctx["vat"])])
            self.assertSilent("SALE_DOMESTIC_VAT_EU", ctx, silent)
            self.assertFires("PARTNER_VIES", ctx, before)
            fires = self._move(ctx, after, [(ctx["service"], ctx["vat"])])
            self.assertFires("SALE_DOMESTIC_VAT_EU", ctx, fires)

    def test_domestic_vat_names_domestic_delivery_address(self):
        """Odoo takes the fiscal position from the delivery address, so a
        delivery contact at home makes a foreign customer's document
        domestic. The customer's record is right, so the finding names the
        address and the position that came of it. A delivery address in the
        customer's own state, or none, adds nothing."""
        customer = self.partners["de_business"]
        for ctx in self.countries():
            site = self._partner("Service site %s" % ctx["code"], ctx["code"],
                                 is_company=False, type="delivery",
                                 parent_id=customer.id)
            abroad = self._partner("Berlin site %s" % ctx["code"], "DE",
                                   is_company=False, type="delivery",
                                   parent_id=customer.id)
            line = [(ctx["service"], ctx["vat"])]
            at_home = self._move(ctx, customer, line,
                                 partner_shipping_id=site.id)
            (finding,) = self._fired_on("SALE_DOMESTIC_VAT_EU", ctx, at_home)
            # Language-neutral on purpose: the suite runs under sk_SK too.
            self.assertIn(site.display_name, finding["detail"])
            self.assertIn("\n\n", finding["detail"])
            if at_home.fiscal_position_id:
                self.assertIn(at_home.fiscal_position_id.display_name,
                              finding["detail"])
            for move in (
                    self._move(ctx, customer, line,
                               partner_shipping_id=abroad.id),
                    self._move(ctx, customer, line)):
                (finding,) = self._fired_on("SALE_DOMESTIC_VAT_EU", ctx, move)
                self.assertNotIn("\n\n", finding["detail"])
                self.assertNotIn(abroad.display_name, finding["detail"])

    # SALE_EU_GOODS_NO_VAT_ID ------------------------------------------
    def test_eu_goods_without_vat_id_fires(self):
        for ctx in self.countries():
            move = self._move(ctx, self.partners["de_consumer"],
                              [(ctx["goods"], ctx["eu_goods"])])
            self.assertFires("SALE_EU_GOODS_NO_VAT_ID", ctx, move)
            # A domestic VAT number cannot carry the exemption either.
            home = self._move(ctx, ctx["foreign_registered_here"],
                              [(ctx["goods"], ctx["eu_goods"])],
                              partner_shipping_id=self.partners["de_consumer"].id)
            self.assertFires("SALE_EU_GOODS_NO_VAT_ID", ctx, home)

    def test_eu_goods_legitimate_cases_silent(self):
        for ctx in self.countries():
            valid = self._move(ctx, self.partners["de_business"],
                               [(ctx["goods"], ctx["eu_goods"])])
            # Services are not an exemption: goods only.
            service = self._move(ctx, self.partners["de_consumer"],
                                 [(ctx["service"], ctx["eu_services"])])
            # Dispatched outside the EU: an export.
            export = self._move(ctx, self.partners["us_customer"],
                                [(ctx["goods"], ctx["eu_goods"])])
            # Before the Quick Fixes made the VAT number a material condition.
            old = self._move(ctx, self.partners["de_consumer"],
                             [(ctx["goods"], ctx["eu_goods"])],
                             day=date(2019, 6, 1))
            for move in (valid, service, export):
                self.assertSilent("SALE_EU_GOODS_NO_VAT_ID", ctx, move)
            self.assertSilent("SALE_EU_GOODS_NO_VAT_ID", ctx, old,
                              date_from=date(2019, 6, 1),
                              date_to=date(2019, 6, 30))

    def test_eu_goods_vies_invalid_fires(self):
        """Only with l10n_cssk_vies, whose log is dated evidence."""
        if "cssk.vies.check" not in self.env:
            self.skipTest("l10n_cssk_vies is not installed")
        for ctx in self.countries():
            partner = self._partner("DE expired %s" % ctx["code"], "DE",
                                    "DE123456788")
            self.env["cssk.vies.check"].sudo().create({
                "partner_id": partner.id, "company_id": ctx["company"].id,
                "vat": "DE123456788", "result": "invalid",
                "check_date": "2026-10-01 10:00:00"})
            move = self._move(ctx, partner, [(ctx["goods"], ctx["eu_goods"])])
            self.assertFires("SALE_EU_GOODS_NO_VAT_ID", ctx, move)

    def test_eu_goods_later_invalid_vies_silent(self):
        """Invalid only after the invoice date: says nothing about that date."""
        if "cssk.vies.check" not in self.env:
            self.skipTest("l10n_cssk_vies is not installed")
        for ctx in self.countries():
            partner = self._partner("DE later %s" % ctx["code"], "DE",
                                    "DE123456788")
            self.env["cssk.vies.check"].sudo().create({
                "partner_id": partner.id, "company_id": ctx["company"].id,
                "vat": "DE123456788", "result": "invalid",
                "check_date": "2026-11-20 10:00:00"})
            move = self._move(ctx, partner, [(ctx["goods"], ctx["eu_goods"])])
            self.assertSilent("SALE_EU_GOODS_NO_VAT_ID", ctx, move)

    # PURCHASE_EU_NO_SELF_ASSESSMENT -----------------------------------
    def test_eu_bill_without_self_assessment_fires(self):
        for ctx in self.countries():
            bill = self._move(ctx, self.partners["at_supplier"],
                              [(ctx["service"], None)], move_type="in_invoice")
            self.assertFires("PURCHASE_EU_NO_SELF_ASSESSMENT", ctx, bill)

    def test_eu_bill_legitimate_cases_silent(self):
        for ctx in self.countries():
            rc = self._move(ctx, self.partners["at_supplier"],
                            [(ctx["service"], ctx["rc_purchase"])],
                            move_type="in_invoice")
            # The supplier charged our VAT (registered here).
            charged = self._move(ctx, self.partners["at_supplier"],
                                 [(ctx["service"], ctx["vat_purchase"])],
                                 move_type="in_invoice")
            # A supplier without an EU VAT number.
            novat = self._move(ctx, self.partners["at_novat"],
                               [(ctx["service"], None)], move_type="in_invoice")
            for bill in (rc, charged, novat):
                self.assertSilent("PURCHASE_EU_NO_SELF_ASSESSMENT", ctx, bill)

    def test_eu_bill_outside_scope_tax_silent(self):
        """The false positives measured on prod (passenger transport, an
        Austrian motorway vignette with Austrian VAT): booked with a 0 %
        purchase tax for supplies outside the scope of domestic VAT, the
        bill is classified and the rule leaves it alone. Booked with no tax
        at all it still fires, being indistinguishable from a forgotten
        self-assessment."""
        for ctx in self.countries():
            classified = self._move(ctx, self.partners["at_supplier"],
                                    [(ctx["service"], ctx["not_subject"])],
                                    move_type="in_invoice")
            self.assertSilent("PURCHASE_EU_NO_SELF_ASSESSMENT", ctx,
                              classified)
            # One classified line does not excuse an untaxed one.
            mixed = self._move(ctx, self.partners["at_supplier"],
                               [(ctx["service"], ctx["not_subject"]),
                                (ctx["goods"], None)],
                               move_type="in_invoice")
            fired = self._fired_on("PURCHASE_EU_NO_SELF_ASSESSMENT", ctx,
                                   mixed)
            self.assertTrue(fired, ctx["code"])
            untaxed = mixed.invoice_line_ids.filtered(lambda l: not l.tax_ids)
            self.assertEqual(
                [line_id for line_id, *_rest in fired[0]["facts"][2]],
                untaxed.ids, ctx["code"])
