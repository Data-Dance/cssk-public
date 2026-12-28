# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest import mock

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestRuleParameter(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.parameters = cls.env["hr.rule.parameter"]
        cls.parameter = cls.parameters.create({
            "name": "Shared model test",
            "code": "test_cssk_shared_parameter",
            "parameter_value_ids": [
                (0, 0, {"date_from": "2026-01-01", "parameter_value": "10"}),
                (0, 0, {"date_from": "2027-01-01", "parameter_value": "20"}),
            ],
        })

    def test_latest_value_in_force(self):
        self.assertEqual(
            self.parameters._get_parameter_value(self.parameter.code, "2026-12-31"), 10)
        self.assertEqual(
            self.parameters._get_parameter_value(self.parameter.code, "2027-03-01"), 20)

    def test_the_check_sees_the_chosen_row_and_can_refuse_it(self):
        calls = []

        def refuse(model, code, date, value):
            calls.append((code, str(date), value.parameter_value))
            raise UserError("refused")

        with mock.patch.object(
            type(self.parameters), "_check_parameter_value", refuse
        ), self.assertRaisesRegex(UserError, "refused"):
            self.parameters._get_parameter_value(self.parameter.code, "2027-03-01")
        self.assertEqual(calls, [("test_cssk_shared_parameter", "2027-03-01", "20")])

    def test_one_definition_of_the_lookup(self):
        """No module may declare the model again: a redefinition replaces it.

        Odoo builds a fresh class for a ``_name`` that is not also inherited,
        so every class in the registry's chain after the owner's must extend.
        """
        owners = [
            cls.__module__
            for cls in type(self.parameters).__mro__
            if cls.__dict__.get("_name") == "hr.rule.parameter"
            and "hr.rule.parameter" not in (cls.__dict__.get("_inherit") or ())
            and cls.__module__.startswith("odoo.addons.")
        ]
        self.assertEqual(
            owners,
            ["odoo.addons.l10n_cssk_hr_rule_parameter_oca.models.hr_rule_parameter"],
        )

    def test_menu(self):
        menu = self.env.ref("l10n_cssk_hr_rule_parameter_oca.hr_rule_parameter_menu")
        self.assertEqual(menu.action.res_model, "hr.rule.parameter")
