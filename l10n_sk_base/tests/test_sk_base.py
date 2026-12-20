# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import TransactionCase, tagged

from ..hooks import post_init_hook, pre_init_hook


@tagged("post_install", "-at_install")
class TestSkDic(TransactionCase):
    """The DIČ lives in Odoo's l10n_sk_peppol field; this module only feeds it."""

    def test_the_field_is_odoos(self):
        """One definition, upstream's. A second one of ours would merge into it
        and change its behaviour depending on load order."""
        field = self.env["res.partner"]._fields["l10n_sk_dic"]
        modules = set(
            self.env["ir.model.data"].search([
                ("model", "=", "ir.model.fields"),
                ("res_id", "=", self.env["ir.model.fields"]._get(
                    "res.partner", "l10n_sk_dic").id),
            ]).mapped("module")
        )
        self.assertIn("l10n_sk_peppol", modules)
        self.assertNotIn("l10n_sk_base", modules)
        self.assertTrue(field.store)

    def test_the_company_alias_is_gone(self):
        """res.company.income_tax_id is the company's DIČ; l10n_sk_dic on the
        company was our second name for it and is not kept."""
        self.assertNotIn("l10n_sk_dic", self.env["res.company"]._fields)

    def test_a_subject_can_hold_a_dic_without_being_a_vat_payer(self):
        partner = self.env["res.partner"].create(
            {"name": "Neplatiteľ s.r.o.", "company_registry": "31333532",
             "l10n_sk_dic": "2020317068"}
        )
        self.assertEqual(partner.l10n_sk_dic, "2020317068")
        self.assertFalse(partner.vat)

    def test_income_tax_id_is_the_partner_dic(self):
        company = self.env["res.company"].create({"name": "Testovacia s.r.o."})
        company.income_tax_id = "2020317068"
        self.assertEqual(company.partner_id.l10n_sk_dic, "2020317068")
        company.partner_id.l10n_sk_dic = "1111111111"
        self.assertEqual(company.income_tax_id, "1111111111")

    def test_a_contact_inherits_the_company_dic(self):
        parent = self.env["res.partner"].create(
            {"name": "Materská s.r.o.", "is_company": True,
             "l10n_sk_dic": "2020317068"}
        )
        child = self.env["res.partner"].create(
            {"name": "Jozef Mrkvička", "parent_id": parent.id}
        )
        self.assertEqual(child.l10n_sk_dic, "2020317068")


@tagged("post_install", "-at_install")
class TestSkDicCarryOver(TransactionCase):
    """The install hook, run against legacy columns made for the test.

    The DDL rolls back with the test transaction.
    """

    def _partner(self, vat=None, dic=None):
        partner = self.env["res.partner"].create({"name": "Legacy s.r.o.", "vat": vat})
        self.env.flush_all()
        # Behind the ORM, as upstream's post-init hook writes it.
        self.env.cr.execute(
            "UPDATE res_partner SET l10n_sk_dic = %s WHERE id = %s", (dic, partner.id))
        return partner

    def _legacy_partner_column(self, values):
        self.env.cr.execute(
            "ALTER TABLE res_partner ADD COLUMN IF NOT EXISTS l10n_cssk_dic varchar")
        for partner, value in values.items():
            self.env.cr.execute(
                "UPDATE res_partner SET l10n_cssk_dic = %s WHERE id = %s",
                (value, partner.id))

    def _run_hooks(self):
        pre_init_hook(self.env)
        post_init_hook(self.env)
        self.env.invalidate_all()

    def test_legacy_value_fills_an_empty_dic(self):
        partner = self._partner()
        self._legacy_partner_column({partner: "2020317068"})
        self._run_hooks()
        self.assertEqual(partner.l10n_sk_dic, "2020317068")

    def test_legacy_value_replaces_upstreams_guess_from_the_vat(self):
        """l10n_sk_peppol fills an empty DIČ from the IČ DPH before our hook
        runs. A hand-typed legacy DIČ must not lose to that guess."""
        partner = self._partner(vat="SK2020317068", dic="2020317068")
        self._legacy_partner_column({partner: "2020317079"})
        self._run_hooks()
        self.assertEqual(partner.l10n_sk_dic, "2020317079")

    def test_a_dic_entered_since_is_kept(self):
        """A value that is not upstream's derivation was entered by someone
        after the old column was abandoned; it wins."""
        partner = self._partner(vat="SK2020317068", dic="1111111111")
        self._legacy_partner_column({partner: "2020317079"})
        self._run_hooks()
        self.assertEqual(partner.l10n_sk_dic, "1111111111")

    def test_old_payroll_company_column_reaches_income_tax_id(self):
        company = self.env["res.company"].create({"name": "Mzdová s.r.o."})
        self.env.flush_all()
        self.env.cr.execute(
            "ALTER TABLE res_company ADD COLUMN IF NOT EXISTS l10n_sk_dic varchar")
        self.env.cr.execute(
            "UPDATE res_company SET l10n_sk_dic = %s WHERE id = %s",
            ("2020317068", company.id))
        self._run_hooks()
        self.assertEqual(company.partner_id.l10n_sk_dic, "2020317068")
        self.assertEqual(company.income_tax_id, "2020317068")
