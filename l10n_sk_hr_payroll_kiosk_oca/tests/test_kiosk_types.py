# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestKioskTypes(TransactionCase):
    """The Slovak payroll's medical-examination and accompanying types are
    kiosk reasons. They count days against a yearly allocation: with one, a
    departure gives a one-day draft waiting for HR; without, none."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.exam = cls.env.ref("l10n_sk_hr_payroll_oca.l10n_sk_leave_type_obstacle_exam")
        cls.accompany = cls.env.ref(
            "l10n_sk_hr_payroll_oca.l10n_sk_leave_type_obstacle_accompany")
        cls.employee = cls.env["hr.employee"].create({"name": "Eva Lekárová"})

    def _departure(self, leave_type):
        attendance = self.env["hr.attendance"].create({
            "employee_id": self.employee.id,
            "check_in": "2026-05-20 06:00:00",
            "check_out": "2026-05-20 09:00:00",
        })
        return self.employee._kiosk_create_departure_leave(
            leave_type, attendance)

    def test_both_types_are_kiosk_reasons(self):
        self.assertTrue(self.exam.kiosk_visible)
        self.assertTrue(self.accompany.kiosk_visible)
        self.assertLess(self.exam.kiosk_sequence, self.accompany.kiosk_sequence)

    def test_with_an_allocation_the_draft_waits_for_hr(self):
        allocation = self.env["hr.leave.allocation"].sudo().create({
            "employee_id": self.employee.id,
            "holiday_status_id": self.exam.id,
            "number_of_days": 7,
            "date_from": "2026-01-01",
        })
        if allocation.state != "validate":
            allocation.action_approve()
        leave = self._departure(self.exam)
        self.assertEqual(leave.holiday_status_id, self.exam)
        self.assertEqual(leave.state, "confirm")
        self.assertEqual(leave.number_of_days, 1)

    def test_without_an_allocation_there_is_no_draft(self):
        self.assertFalse(self._departure(self.accompany))
