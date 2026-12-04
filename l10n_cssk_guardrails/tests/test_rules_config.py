# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import Command
from odoo.tests import tagged

from .common import GuardrailsCase


@tagged("post_install", "-at_install")
class TestConfigRules(GuardrailsCase):

    # TAX_NO_TAGS ------------------------------------------------------
    def test_untagged_tax_used_fires(self):
        for ctx in self.countries():
            self._move(ctx, self.partners["de_consumer"],
                       [(ctx["service"], ctx["untagged_sale"]),
                        (ctx["goods"], ctx["refund_untagged"])])
            none = self._fired_on("TAX_NO_TAGS", ctx, ctx["untagged_sale"])
            self.assertEqual([r["key"] for r in none], ["none"], ctx["code"])
            self.assertEqual(none[0]["severity"], "error")
            refund = self._fired_on("TAX_NO_TAGS", ctx, ctx["refund_untagged"])
            self.assertEqual([r["key"] for r in refund], ["refund"], ctx["code"])

    def test_tagged_or_unused_or_not_subject_silent(self):
        for ctx in self.countries():
            self._move(ctx, self.partners["at_supplier"],
                       [(ctx["service"], ctx["not_subject"])],
                       move_type="in_invoice")
            self._move(ctx, self.partners["de_consumer"],
                       [(ctx["service"], ctx["vat"])])
            # Tagged and used; 0 % purchase without tags (outside the scope
            # of VAT); untagged but not used in the period.
            for tax in (ctx["vat"], ctx["not_subject"]):
                self.assertSilent("TAX_NO_TAGS", ctx, tax)
            other = self._tax(ctx, "never used", 5.0, "sale",
                              invoice_tags=False, refund_tags=False)
            self.assertSilent("TAX_NO_TAGS", ctx, other)

    # FPOS_ORDER -------------------------------------------------------
    def _fpos(self, ctx, name, sequence, vat_required, zero_tax_for=None):
        fpos = self.env["account.fiscal.position"].create({
            "name": "%s %s" % (ctx["code"], name),
            "company_id": ctx["company"].id,
            "auto_apply": True, "sequence": sequence,
            "vat_required": vat_required,
            "country_group_id": self.eu.id,
        })
        if zero_tax_for:
            self._tax(ctx, "%s 0%%" % name, 0.0, "sale",
                      fiscal_position_ids=[Command.set(fpos.ids)],
                      original_tax_ids=[Command.set(zero_tax_for.ids)])
        return fpos

    def test_consumer_position_before_business_fires(self):
        for ctx in self.countries():
            consumer = self._fpos(ctx, "EU consumer", 1, False)
            business = self._fpos(ctx, "EU business", 2, True)
            fired = self._fired_on("FPOS_ORDER", ctx, business)
            self.assertEqual([r["key"] for r in fired],
                             ["shadow:%s" % consumer.id], ctx["code"])
            self.assertEqual(fired[0]["severity"], "error")
            self.assertSilent("FPOS_ORDER", ctx, consumer)

    def test_eu_zero_without_vat_required_fires(self):
        for ctx in self.countries():
            fpos = self._fpos(ctx, "EU zero", 3, False, zero_tax_for=ctx["vat"])
            keys = [r["key"] for r in self._fired_on("FPOS_ORDER", ctx, fpos)]
            self.assertIn("eu_zero", keys, ctx["code"])

    def test_zero_to_zero_mapping_silent(self):
        """Odoo's Slovak chart maps the domestic 0 % to a 0 % goods variant
        in its EU-consumer position: no exemption is granted by that."""
        for ctx in self.countries():
            zero = self._tax(ctx, "domestic 0%", 0.0, "sale")
            fpos = self._fpos(ctx, "EU consumer 0-0", 4, False, zero_tax_for=zero)
            keys = [r["key"] for r in self._fired_on("FPOS_ORDER", ctx, fpos)]
            self.assertNotIn("eu_zero", keys, ctx["code"])

    def test_business_before_consumer_silent(self):
        for ctx in self.countries():
            business = self._fpos(ctx, "EU business", 1, True,
                                  zero_tax_for=ctx["vat"])
            consumer = self._fpos(ctx, "EU consumer", 2, False)
            for fpos in (business, consumer):
                self.assertSilent("FPOS_ORDER", ctx, fpos)
