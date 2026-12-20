# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Who may keep the children of an employee. Tests that run as the superuser
do not notice a model without an access rule, so these run as real users."""

from datetime import date

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestChildAccess(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.employee = cls.env["hr.employee"].create({"name": "Rodič"})

    def _child_as(self, user, **vals):
        return self.env["l10n.cz.employee.child"].with_user(user).create(dict({
            "employee_id": self.employee.id,
            "first_name": "Dítě",
            "surname": "Rodičovo",
            "birthday": date(2020, 5, 5),
        }, **vals))

    def _check_full_access(self, group):
        user = new_test_user(self.env, login="cz_child_user", groups=group)
        child = self._child_as(user)
        # From a cold cache, as a separate request of this user would find it.
        self.env.flush_all()
        self.env.invalidate_all()
        child.order = "2"
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertEqual(child.read(["order"])[0]["order"], "2")
        child.unlink()
        self.assertFalse(child.exists())

    def test_hr_officer_keeps_the_children(self):
        self._check_full_access("base.group_user,hr.group_hr_user")

    def test_hr_manager_keeps_the_children(self):
        self._check_full_access("base.group_user,hr.group_hr_manager")

    def test_other_users_do_not_reach_the_children(self):
        user = new_test_user(self.env, login="cz_child_other",
                             groups="base.group_user")
        child = self._child_as(self.env.user)
        with self.assertRaises(AccessError):
            child.with_user(user).read(["first_name"])
        with self.assertRaises(AccessError):
            self._child_as(user)
