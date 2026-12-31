# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The address book entry of a tax office."""

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestTaxAuthorityContact(TransactionCase):
    def test_new_office_is_a_company(self):
        office = self.env["cssk.tax.authority"].create(
            {
                "name": "Office under test",
                "code": "SK-TEST-1",
                "country_id": self.env.ref("base.sk").id,
            }
        )
        self.assertTrue(office.partner_id.is_company)
        self.assertEqual(office.partner_id.company_type, "company")

    def test_office_on_an_existing_contact_leaves_it_alone(self):
        partner = self.env["res.partner"].create(
            {"name": "Existing contact", "country_id": self.env.ref("base.cz").id}
        )
        office = self.env["cssk.tax.authority"].create(
            {"partner_id": partner.id, "code": "CZ-TEST-1"}
        )
        self.assertEqual(office.partner_id, partner)
        self.assertFalse(partner.is_company)
