# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The seeded Slovak tax offices in the address book."""

from lxml import etree

from odoo.tests import TransactionCase, tagged
from odoo.tools.misc import file_open

SEEDED = ("ba", "tt", "tn", "nr", "za", "bb", "po", "ke", "vds")
DATA_FILE = "l10n_sk_statutory/data/sk_tax_authority_data.xml"


@tagged("post_install", "-at_install")
class TestSkTaxAuthorityContacts(TransactionCase):
    def test_seeded_offices_are_companies(self):
        for suffix in SEEDED:
            office = self.env.ref(f"l10n_sk_statutory.sk_du_{suffix}")
            with self.subTest(office=office.name):
                self.assertTrue(office.partner_id.is_company)

    def test_seeded_phones_are_international(self):
        """Read from the data file: a phone in the database may be edited."""
        with file_open(DATA_FILE, "rb") as handle:
            phones = etree.parse(handle).xpath("//field[@name='phone']/text()")
        self.assertEqual(len(phones), len(SEEDED))
        for phone in phones:
            with self.subTest(phone=phone):
                self.assertTrue(phone.startswith("+421 "))
