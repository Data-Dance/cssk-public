import importlib.util

from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools import file_path


@tagged("post_install", "-at_install")
class TestReturnKinds(TransactionCase):
    """DPHv25: "Druh priznania: riadne / opravné / dodatočné" — the kinds
    agree with "priznanie" (neuter), as the DPPO ones do. Codes and XML
    values are unchanged."""

    NAMES = {"rdp": ("R", "Riadne"), "odp": ("O", "Opravné"),
             "ddp": ("D", "Dodatočné")}

    def _types(self):
        return self.env["cssk.vat.return.type"].search([
            ("version_id.country_id.code", "=", "SK"),
            ("code", "in", list(self.NAMES))])

    def test_the_kinds_are_neuter(self):
        types = self._types()
        self.assertTrue(types)
        for kind in types:
            xml, name = self.NAMES[kind.code]
            self.assertEqual((kind.fa_xml_value, kind.name), (xml, name),
                             kind.version_id.name)

    def test_the_migration_renames_in_place(self):
        spec = importlib.util.spec_from_file_location("sk_vat_kinds", file_path(
            "l10n_sk_vat_return/migrations/19.0.1.17.0/post-migrate.py"))
        mig = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mig)
        types = self._types()
        count = len(types)
        old = {code: old for code, old, _new in mig.RENAMES}
        for kind in types:
            kind.name = old[kind.code]
        edited = types[:1]
        edited.name = "Vlastný názov"
        self.env.flush_all()
        mig.migrate(self.env.cr, "19.0.1.16.3")
        self.env.invalidate_all()
        self.assertEqual(len(self._types()), count, "renamed, not appended")
        self.assertEqual(edited.name, "Vlastný názov", "an edited name stays")
        for kind in types - edited:
            self.assertEqual(kind.name, self.NAMES[kind.code][1])
