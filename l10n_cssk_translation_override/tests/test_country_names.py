# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestCountryNames(TransactionCase):
    """Odoo's Slovak catalogue stores some country names in English; country
    records are ``noupdate``, which would keep that copy for good."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang("sk_SK")
        cls.montenegro = cls.env.ref("base.me")
        cls.kyrgyzstan = cls.env.ref("base.kg")

    def _apply(self):
        self.env.flush_all()
        self.env["ir.module.module"]._cssk_apply_translation_overrides(["sk_SK"], only={"base"})

    def test_english_copy_is_replaced(self):
        self.montenegro.with_context(lang="sk_SK").name = "Montenegro"
        self._apply()
        self.assertEqual(self.montenegro.with_context(lang="sk_SK").name, "Čierna Hora")
        self.assertEqual(self.montenegro.with_context(lang="en_US").name, "Montenegro")

    def test_own_name_is_kept(self):
        self.kyrgyzstan.with_context(lang="sk_SK").name = "Kirgizská republika"
        self._apply()
        self.assertEqual(self.kyrgyzstan.with_context(lang="sk_SK").name, "Kirgizská republika")
