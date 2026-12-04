# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The bundle installs the Slovak Community payroll and nothing else."""

from odoo.modules.module import get_manifest
from odoo.tests import TransactionCase, tagged

# `l10n_sk_hr_payroll_account_oca` is missing on purpose until OCA
# `payroll_account` reaches 19.0 (OCA/payroll#269); see the manifest.
EXPECTED = {
    "l10n_sk_hr_payroll_oca",
    "l10n_sk_hr_payroll_surcharges_oca",
    "l10n_sk_hr_payroll_mvp",
    "l10n_sk_hr_payroll_vpp",
    "l10n_sk_hr_payroll_health",
    "l10n_sk_hr_payroll_monthly_tax_overview",
    "l10n_sk_hr_payroll_annual_tax_report",
    "l10n_sk_hr_payroll_eldp",
    "l10n_sk_hr_payroll_rlfo",
    "l10n_cssk_hr_payroll_garnishment_oca",
    "l10n_cssk_hr_payroll_garnishment_account",
}


@tagged("post_install", "-at_install")
class TestBundle(TransactionCase):
    def test_depends_on_exactly_the_community_set(self):
        module = self.env.ref("base.module_l10n_sk_hr_payroll_bundle")
        self.assertEqual(set(module.dependencies_id.mapped("name")), EXPECTED)

    def test_every_bundled_module_is_installed(self):
        installed = set(
            self.env["ir.module.module"]
            .search([("name", "in", list(EXPECTED)), ("state", "=", "installed")])
            .mapped("name")
        )
        self.assertEqual(installed, EXPECTED)

    def test_closure_pulls_no_enterprise_or_test_harness(self):
        """An `_ee` bridge needs Enterprise; a `_parity` module is a test rig.

        Walk the full dependency closure from the manifests, so a bridge that
        sneaks in through a dependency of a dependency is caught too.
        """
        seen, todo = set(), ["l10n_sk_hr_payroll_bundle"]
        while todo:
            name = todo.pop()
            if name in seen:
                continue
            seen.add(name)
            todo.extend(get_manifest(name).get("depends", []))
        unwanted = {
            n for n in seen
            if n.endswith("_ee") or n.endswith("_parity") or n == "hr_payroll"
        }
        self.assertFalse(unwanted)
