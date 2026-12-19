# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""A Slovak DIČ typed into the Tax ID must not become an IČ DPH."""
from odoo.exceptions import ValidationError
from odoo.tests import Form, TransactionCase

#: Passes the Slovak check digit, with or without the prefix.
DIC = "2022749619"


class TestSkDicInVat(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sk = cls.env.ref("base.sk")
        cls.cz = cls.env.ref("base.cz")
        if cls.env["ir.module.module"]._get("base_vat").state != "installed":
            cls.skipTest(cls, "base_vat is what validates and prefixes the Tax ID")

    def _partner(self, **vals):
        return self.env["res.partner"].create(
            {"name": "Test", "is_company": True, "country_id": self.sk.id, **vals})

    def test_bare_dic_is_refused(self):
        for number in (DIC, "2022 749 619"):
            with self.subTest(number=number), self.assertRaises(ValidationError) as cm:
                self._partner(vat=number)
            self.assertIn(DIC, str(cm.exception))
        partner = self._partner()
        with self.assertRaises(ValidationError):
            partner.vat = DIC

    def test_bare_dic_typed_in_the_form_is_refused_on_save(self):
        """Typing raises nothing (the onchange does not validate); saving does."""
        form = Form(self._partner())
        form.vat = DIC
        with self.assertRaises(ValidationError):
            form.save()

    def test_ic_dph_and_empty_are_accepted(self):
        self.assertEqual(self._partner(vat="SK" + DIC).vat, "SK" + DIC)
        self.assertFalse(self._partner().vat)
        partner = self._partner(vat="SK" + DIC)
        partner.vat = False
        self.assertFalse(partner.vat)

    def test_country_set_afterwards_is_checked(self):
        partner = self._partner(country_id=False, vat=DIC)
        with self.assertRaises(ValidationError):
            partner.country_id = self.sk

    def test_contact_person_follows_the_company(self):
        company = self._partner()
        with self.assertRaises(ValidationError):
            self.env["res.partner"].create(
                {"name": "Person", "parent_id": company.id, "vat": DIC})

    def test_other_countries_and_explicit_bypass_are_untouched(self):
        self.assertEqual(
            self._partner(country_id=self.cz.id, vat="CZ25000063").vat, "CZ25000063")
        partner = self.env["res.partner"].with_context(no_vat_validation=True).create(
            {"name": "Pushed", "country_id": self.sk.id, "vat": DIC})
        self.assertEqual(partner.vat, DIC)
