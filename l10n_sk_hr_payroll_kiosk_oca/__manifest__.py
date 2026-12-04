# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Slovakia — Payroll Time Off at the Attendance Kiosk (OCA payroll)",
    "version": "19.0.1.0.0",
    "category": "Human Resources/Time Off",
    "summary": "Offers the medical-examination and accompanying time off types of the Slovak payroll "
               "(OCA payroll) as reasons for leaving at the attendance kiosk.",
    "author": "Data Dance s.r.o.",
    "website": "https://github.com/Data-Dance/l10n_cssk",
    "license": "AGPL-3",
    "depends": [
        "l10n_sk_hr_payroll_oca",
        "hr_attendance_holidays_kiosk",
    ],
    "data": [
        "data/hr_leave_type_data.xml",
    ],
    "auto_install": True,
    "installable": True,
}
