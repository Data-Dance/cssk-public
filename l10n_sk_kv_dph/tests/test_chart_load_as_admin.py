# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestChartLoadAsAdministrator(TransactionCase):
    """An administrator creates a company while working in another one.

    Core loads the chart as superuser; our post-load steps must too. The new
    company is not among the user's active companies, so without it they were
    refused access to its taxes, or searched and found none.
    """

    def _new_company(self, user, name):
        main = self.env.ref("base.main_company")
        env = self.env(user=user, su=user == self.env.ref("base.user_root"),
                       context={"allowed_company_ids": [main.id]})
        company = env["res.company"].create({
            "name": name,
            "country_id": self.env.ref("base.sk").id,
            "currency_id": self.env.ref("base.EUR").id,
        })
        env["account.chart.template"].try_loading("sk", company)
        return company.with_env(self.env)

    def _snapshot(self, company):
        taxes = self.env["account.tax"].with_context(
            active_test=False, lang="en_US").search([
                ("company_id", "=", company.id)])
        return sorted(
            (tax.name, tax.type_tax_use, tax.active,
             tax.cssk_control_is_reverse_charge,
             [(line.document_type, line.repartition_type,
               line.factor_percent, line.account_id.with_company(company).code,
               sorted(line.tag_ids.mapped("name")))
              for line in tax.repartition_line_ids])
            for tax in taxes)

    def test_same_taxes_as_the_superuser_gets(self):
        admin = new_test_user(
            self.env, "chart_admin_sk", company_id=self.env.ref("base.main_company").id,
            groups="base.group_system,account.group_account_manager")
        expected = self._snapshot(
            self._new_company(self.env.ref("base.user_root"), "By superuser"))
        created = self._snapshot(self._new_company(admin, "By administrator"))
        self.assertTrue(expected)
        self.assertEqual(created, expected)
