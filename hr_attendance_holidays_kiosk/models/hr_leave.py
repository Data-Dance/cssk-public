# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import _, fields, models


class HrLeave(models.Model):
    _inherit = "hr.leave"

    def _kiosk_schedule_approval(self):
        """Ask for the approval of a kiosk draft whose type has *No
        Validation*.

        Core schedules no activity for such a type, since it never waits. The
        kiosk draft does wait, and core lets only a Time Off Officer approve
        it (an employee's time off approver may refuse it). So it goes to the
        type's responsible officers, as for a type approved by the Time Off
        Officer; failing those, to the employee's time off approver, else
        their manager's user, who at least sees it. Approving the draft marks
        the activity done, as for any other request.
        """
        activity_type = self.env.ref('hr_holidays.mail_act_leave_approval')
        for leave in self:
            employee = leave.employee_id
            users = (leave.holiday_status_id.responsible_ids
                     or employee.leave_manager_id
                     or employee.parent_id.user_id)
            for user in users:
                leave.activity_schedule(
                    activity_type_id=activity_type.id,
                    date_deadline=max(leave.date_from.date(), fields.Date.today())
                    if leave.date_from else fields.Date.today(),
                    note=_("Departure at the kiosk: %(reason)s",
                           reason=leave.holiday_status_id.name),
                    user_id=user.id,
                )
