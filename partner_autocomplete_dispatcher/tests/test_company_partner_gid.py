# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""``res.company.partner_gid`` is the company's partner's field.

It was declared with an inverse copied from old core (``_inverse_partner_gid``,
dropped from core in 17.0), and no such method existed here. The name is
resolved only when the field is written, so the module installed and loaded
cleanly and failed on the first write: choosing an autocomplete suggestion on
a company form raised ``'res.company' object has no attribute
'_inverse_partner_gid'``.
"""
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestCompanyPartnerGid(TransactionCase):
    def test_a_company_write_reaches_its_partner(self):
        company = self.env["res.company"].create({"name": "Gid Co"})
        company.partner_gid = "36250481"
        self.assertEqual(company.partner_id.partner_gid, "36250481")

    def test_a_company_created_with_it_hands_it_to_its_partner(self):
        company = self.env["res.company"].create({
            "name": "Gid Created Co",
            "partner_gid": "44123456",
        })
        self.assertEqual(company.partner_id.partner_gid, "44123456")

    def test_the_partner_side_shows_on_the_company(self):
        company = self.env["res.company"].create({"name": "Gid Read Co"})
        company.partner_id.partner_gid = "12345679"
        self.assertEqual(company.partner_gid, "12345679")
