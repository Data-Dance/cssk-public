# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import TransactionCase, tagged

# Synthetic identifiers: checksum-valid, made up, never a real firm.
VERIFIED_PAYER = {"outcome": "verified", "name": "Platiteľ s.r.o.",
                  "active": True, "vat": "SK2020273893"}
VERIFIED_NON_PAYER = {"outcome": "verified", "name": "Jana Vzorová-VZOR",
                      "active": True, "natural_person": True, "vat": ""}


@tagged("post_install", "-at_install")
class TestStoreVat(TransactionCase):

    def setUp(self):
        super().setUp()
        self.partner = self.env["res.partner"].create({
            "name": "Dodávateľ", "is_company": True,
            "country_id": self.env.ref("base.sk").id})

    def test_an_empty_vat_number_is_filled(self):
        self.partner._cssk_store_verification(VERIFIED_PAYER)
        self.assertEqual(self.partner.vat, "SK2020273893")
        self.assertTrue(self.partner.cssk_registry_vat_registered)

    def test_a_typed_number_is_kept(self):
        self.partner.vat = "SK2120046819"
        self.partner._cssk_store_verification(VERIFIED_PAYER)
        self.assertEqual(self.partner.vat, "SK2120046819")

    def test_a_non_payer_keeps_no_number(self):
        self.partner._cssk_store_verification(VERIFIED_NON_PAYER)
        self.assertFalse(self.partner.vat)
        self.assertFalse(self.partner.cssk_registry_vat_registered)
        self.assertEqual(self.partner.cssk_registry_outcome, "verified")

    def test_only_a_verified_answer_counts(self):
        self.partner._cssk_store_verification(
            dict(VERIFIED_PAYER, outcome="unavailable"))
        self.assertFalse(self.partner.vat)

    def test_a_contact_fills_its_company(self):
        person = self.env["res.partner"].create({
            "name": "Kontakt", "parent_id": self.partner.id})
        person._cssk_store_verification(VERIFIED_PAYER)
        self.assertEqual(self.partner.vat, "SK2020273893")
