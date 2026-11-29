from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from ..models.hr_payroll_declaration import CORRECTION_TYPES


@tagged("post_install", "-at_install")
class TestFilingTypeLabels(TransactionCase):
    """The kind of filing is labelled in the reader's language, or in the
    form's own statutory wording — never "Regular" next to a Slovak label.

    A selection given as a method is not translated from the .po the way a
    static one is, so the generic labels are lazy and rendered per reader."""

    EXPECTED = {
        "sk_SK": {"regular": "Riadne", "corrective": "Opravné",
                  "supplementary": "Dodatočné", "cancellation": "Storno"},
        "cs_CZ": {"regular": "Řádné", "corrective": "Opravné",
                  "supplementary": "Dodatečné", "cancellation": "Storno"},
    }

    def test_every_generic_label_renders_translated(self):
        for lang, expected in self.EXPECTED.items():
            env = self.env(context=dict(self.env.context, lang=lang))
            for key, label in CORRECTION_TYPES:
                self.assertEqual(env._(label), expected[key], (lang, key))

    def test_a_form_without_wording_of_its_own_reads_translated(self):
        Mixin = self.env["cssk.payroll.declaration.mixin"]
        self.assertEqual(
            Mixin.with_context(lang="sk_SK")._selection_correction_type(),
            [("regular", "Riadne")])
        self.assertEqual(
            Mixin.with_context(lang="en_US")._selection_correction_type(),
            [("regular", "Regular")])

    def test_each_form_names_the_box_as_its_tlacivo(self):
        """The forms that accept amendments name the choice and its values
        as their own form does, untranslated, in every language."""
        wording = {
            "l10n.sk.prehlad": ("Druh prehľadu",
                                {"regular": "Riadny", "corrective": "Opravný"}),
            "l10n.sk.hlasenie": ("Druh hlásenia",
                                 {"regular": "Riadne", "corrective": "Opravné",
                                  "supplementary": "Dodatočné"}),
            "l10n.sk.vpp": ("Typ výkazu",
                            {"regular": "Riadny", "corrective": "Opravný"}),
            "l10n.cz.pppz": ("Typ přehledu",
                             {"regular": "Řádný", "corrective": "Opravný"}),
            "l10n.cz.jmhz.mh": ("Typ podání",
                                {"regular": "Řádné", "corrective": "Opravné",
                                 "cancellation": "Storno"}),
        }
        checked = 0
        for model, (label, values) in wording.items():
            if model not in self.env:
                continue
            for lang in ("en_US", "sk_SK", "cs_CZ"):
                info = self.env[model].with_context(lang=lang).fields_get(
                    ["correction_type"])["correction_type"]
                self.assertEqual(info["string"], label, (model, lang))
                self.assertEqual(dict(info["selection"]), values, (model, lang))
            checked += 1
        if not checked:
            self.skipTest("no payroll declaration with corrections installed")

    def test_the_versions_carry_the_official_titles(self):
        titles = {
            "l10n_sk_hr_payroll_monthly_tax_overview.prehlad_version_2026":
                "Prehľad o zrazených a odvedených preddavkoch (vzor 2026)",
            "l10n_sk_hr_payroll_annual_tax_report.hlasenie_version_2023":
                "Hlásenie o vyúčtovaní dane a o úhrne príjmov (vzor od 2023)",
            "l10n_cz_hr_payroll_annual_tax_settlement.vyuctovani_version_dpzvd6":
                "Vyúčtování daně z příjmů ze závislé činnosti (DPZVD6)",
            "l10n_cz_hr_payroll_jmhz.jmhz_mh_version_2027":
                "Jednotné měsíční hlášení zaměstnavatele 2027 (schéma 1.5.0.3)",
        }
        for xmlid, title in titles.items():
            version = self.env.ref(xmlid, raise_if_not_found=False)
            if version:
                self.assertEqual(version.name, title, xmlid)

    def test_the_rename_migration(self):
        """The data file is noupdate, so an installed database is renamed by
        the post-migration — and a name somebody edited is left alone."""
        version = self.env.ref(
            "l10n_sk_hr_payroll_monthly_tax_overview.prehlad_version_2026",
            raise_if_not_found=False)
        if not version:
            self.skipTest("l10n_sk_hr_payroll_monthly_tax_overview not installed")
        import importlib.util
        from odoo.tools import file_path
        spec = importlib.util.spec_from_file_location(
            "prehlad_mig", file_path(
                "l10n_sk_hr_payroll_monthly_tax_overview/migrations/"
                "19.0.2.3.0/post-migrate.py"))
        mig = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mig)
        version.name = mig.OLD
        version.flush_recordset()
        mig.migrate(self.env.cr, "19.0.2.2.0")
        version.invalidate_recordset()
        self.assertEqual(version.name, mig.NEW)
        version.name = "Our own name"
        version.flush_recordset()
        mig.migrate(self.env.cr, "19.0.2.2.0")
        version.invalidate_recordset()
        self.assertEqual(version.name, "Our own name")

    def test_the_old_translated_label_is_dropped_on_upgrade(self):
        """Reflection rewrites only the English label and an upgrade loads
        the catalogues without overwriting, so the old "Typ opravy" would
        stay; the post-migration drops it for the catalogue to refill."""
        import importlib.util
        from odoo.tools import file_path
        spec = importlib.util.spec_from_file_location(
            "payroll_base_mig", file_path(
                "l10n_cssk_payroll_declaration_base/migrations/"
                "19.0.1.8.0/post-migrate.py"))
        mig = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mig)
        installed = [m for m in mig.MODELS if m in self.env]
        if not installed:
            self.skipTest("no payroll declaration installed")
        cr = self.env.cr
        cr.execute("""UPDATE ir_model_fields
                         SET field_description = field_description
                             || '{"sk_SK": "Typ opravy"}'::jsonb
                       WHERE name = 'correction_type' AND model = %s""",
                   (installed[0],))
        mig.migrate(cr, "19.0.1.7.0")
        cr.execute("""SELECT field_description FROM ir_model_fields
                       WHERE name = 'correction_type' AND model = %s""",
                   (installed[0],))
        self.assertNotIn("sk_SK", cr.fetchone()[0])
