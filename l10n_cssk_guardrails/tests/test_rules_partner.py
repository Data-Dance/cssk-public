# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import tagged

from .common import GuardrailsCase


@tagged("post_install", "-at_install")
class TestPartnerRules(GuardrailsCase):

    def _trade(self, ctx, partner):
        return self._move(ctx, partner, [(ctx["service"], ctx["eu_services"])])

    # PARTNER_VAT_PREFIX -----------------------------------------------
    def test_vat_prefix_mismatch_fires(self):
        for ctx in self.countries():
            for key in ("gr_badprefix", "at_hu_vat", "it_unprefixed"):
                self._trade(ctx, self.partners[key])
                self.assertFires("PARTNER_VAT_PREFIX", ctx, self.partners[key])

    def test_vat_prefix_legitimate_cases_silent(self):
        for ctx in self.countries():
            # A domestic partner whose number carries no prefix (an SK DIČ of
            # a non-payer): left alone.
            dic = self._partner("Domestic non-payer %s" % ctx["code"],
                                ctx["code"], "2020273893")
            for partner in (self.partners["de_business"], dic):
                self._trade(ctx, partner)
                self.assertSilent("PARTNER_VAT_PREFIX", ctx, partner)
            # A non-EU company registered for VAT in a member state.
            us_ie = self._partner("US vendor with IE VAT %s" % ctx["code"], "US",
                                  "IE6388047V")
            self._trade(ctx, us_ie)
            self.assertSilent("PARTNER_VAT_PREFIX", ctx, us_ie)
            # Not traded with in the period: not judged at all.
            idle = self._partner("Idle GR", "GR", "GR094259216")
            self.assertSilent("PARTNER_VAT_PREFIX", ctx, idle)

    # PARTNER_VIES -----------------------------------------------------
    def test_vies_unconfirmed_fires(self):
        for ctx in self.countries():
            self._trade(ctx, self.partners["de_business"])
            self.assertFires("PARTNER_VIES", ctx, self.partners["de_business"])

    def test_vies_legitimate_cases_silent(self):
        for ctx in self.countries():
            # A domestic VAT number is not VIES's concern here.
            self._trade(ctx, ctx["home_business"])
            self.assertSilent("PARTNER_VIES", ctx, ctx["home_business"])
            # An EU partner the company did not trade with in the period.
            self.assertSilent("PARTNER_VIES", ctx, self.partners["at_supplier"])

    def test_vies_confirmed_silent(self):
        if "cssk.vies.check" not in self.env:
            self.skipTest("l10n_cssk_vies is not installed")
        for ctx in self.countries():
            partner = self._partner("DE checked %s" % ctx["code"], "DE",
                                    "DE123456788")
            self.env["cssk.vies.check"].sudo().create({
                "partner_id": partner.id, "company_id": ctx["company"].id,
                "vat": "DE123456788", "result": "valid",
                "consultation_number": "WAPIAAAAW", "check_date":
                "2026-10-02 10:00:00"})
            self._trade(ctx, partner)
            self.assertSilent("PARTNER_VIES", ctx, partner)
            # Too old: counts as not checked.
            ctx["company"].cssk_guardrails_vies_max_age = 5
            self.assertFires("PARTNER_VIES", ctx, partner)
            ctx["company"].cssk_guardrails_vies_max_age = 365

    # PARTNER_EU_NO_COUNTRY --------------------------------------------
    def test_eu_partner_without_country_fires(self):
        for ctx in self.countries():
            self._trade(ctx, self.partners["pl_nocountry"])
            self.assertFires("PARTNER_EU_NO_COUNTRY", ctx,
                             self.partners["pl_nocountry"])

    def test_eu_partner_with_country_silent(self):
        for ctx in self.countries():
            nocountry_nonEU = self._partner("No country, no EU VAT", None,
                                            "CHE123456789")
            for partner in (self.partners["de_business"], nocountry_nonEU):
                self._trade(ctx, partner)
                self.assertSilent("PARTNER_EU_NO_COUNTRY", ctx, partner)
