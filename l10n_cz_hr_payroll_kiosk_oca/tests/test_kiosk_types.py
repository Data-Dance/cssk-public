# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestKioskTypes(TransactionCase):
    """The Czech payroll's doctor's-visit type is a kiosk reason, and a
    departure with it waits for HR although the type needs no validation."""

    def test_doctor_visit_is_a_kiosk_reason(self):
        leave_type = self.env.ref("l10n_cz_hr_payroll_oca.leave_type_cz_obstacle")
        self.assertTrue(leave_type.kiosk_visible)
        self.assertEqual(leave_type.leave_validation_type, "no_validation")

        employee = self.env["hr.employee"].create({"name": "Jana Lékařová"})
        attendance = self.env["hr.attendance"].create({
            "employee_id": employee.id,
            "check_in": "2026-05-20 06:00:00",
            "check_out": "2026-05-20 09:00:00",
        })
        leave = employee._kiosk_create_departure_leave(leave_type, attendance)
        self.assertEqual(leave.holiday_status_id, leave_type)
        self.assertEqual(leave.state, "confirm")
        self.assertTrue(leave.request_unit_hours)
