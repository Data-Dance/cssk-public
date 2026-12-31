# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The seeded Czech tax offices in the address book."""

from odoo.tests import TransactionCase, tagged

from ..hooks import _seed_cz_tax_authorities


@tagged("post_install", "-at_install")
class TestCzTaxAuthorityContacts(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # A fresh seed, whatever the database held before.
        cls.env["cssk.tax.authority"].with_context(active_test=False).search(
            [("country_code", "=", "CZ")]
        ).unlink()
        _seed_cz_tax_authorities(cls.env)
        cls.offices = cls.env["cssk.tax.authority"].search(
            [("country_code", "=", "CZ")]
        )

    def test_seeded_offices_are_companies(self):
        self.assertTrue(self.offices)
        people = self.offices.filtered(lambda office: not office.partner_id.is_company)
        self.assertFalse(people, people.mapped("name"))

    def test_regional_offices_have_an_international_phone(self):
        regional = self.offices.filtered(lambda office: not office.parent_authority_id)
        self.assertTrue(regional)
        for office in regional:
            with self.subTest(office=office.name):
                self.assertTrue(office.phone.startswith("+420 "), office.phone)
