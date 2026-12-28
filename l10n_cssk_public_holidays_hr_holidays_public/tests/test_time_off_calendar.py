# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""A public holiday is listed once beside the Time Off calendar."""

from odoo.tests import TransactionCase, tagged

from odoo.addons.l10n_cssk_public_holidays.models.calendar_public_holiday import (
    LEAVE_COUNTRIES_PARAM,
)

YEAR = 2031
WINDOW = (f"{YEAR}-01-01 00:00:00", f"{YEAR}-12-31 23:59:59")


@tagged("post_install", "-at_install")
class TestTimeOffCalendarHolidays(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Holiday = cls.env["calendar.public.holiday"]
        cls.Line = cls.env["calendar.public.holiday.line"]
        cls.sk = cls.env.ref("base.sk")
        cls.cz = cls.env.ref("base.cz")
        cls.Holiday.search([("year", "=", YEAR)]).unlink()
        # The tests start from the default list of countries: Slovakia.
        cls.env["ir.config_parameter"].search(
            [("key", "=", LEAVE_COUNTRIES_PARAM)]
        ).unlink()
        cls.sk_company = cls.env["res.company"].create(
            {"name": "SK time off", "country_id": cls.sk.id}
        )
        cls.cz_company = cls.env["res.company"].create(
            {"name": "CZ time off", "country_id": cls.cz.id}
        )
        cls.sk_employee = cls._employee(cls.sk_company, cls.sk)
        cls.cz_employee = cls._employee(cls.cz_company, cls.cz)
        cls.sk_line = cls._line(cls.sk, f"{YEAR}-05-01", "Sviatok práce")
        cls.cz_line = cls._line(cls.cz, f"{YEAR}-10-28", "Den vzniku státu")

    @classmethod
    def _employee(cls, company, country):
        address = cls.env["res.partner"].create(
            {"name": f"Workplace {country.code}", "country_id": country.id}
        )
        return cls.env["hr.employee"].create(
            {
                "name": f"Employee {country.code}",
                "company_id": company.id,
                "address_id": address.id,
            }
        )

    @classmethod
    def _line(cls, country, day, name):
        holiday = cls.Holiday.search(
            [("year", "=", YEAR), ("country_id", "=", country.id)], limit=1
        ) or cls.Holiday.create({"year": YEAR, "country_id": country.id})
        return cls.Line.create(
            {"public_holiday_id": holiday.id, "date": day, "name": name}
        )

    def _titles(self, employee):
        """The titles listed for the employee, in the employee's company."""
        data = (
            self.env["hr.employee"]
            .with_company(employee.company_id)
            .with_context(
                employee_id=employee.id,
                allowed_company_ids=employee.company_id.ids,
            )
            .get_public_holidays_data(*WINDOW)
        )
        return [entry["title"] for entry in data]

    def test_holiday_kept_in_the_calendars_is_listed_once(self):
        self.assertTrue(self.sk_line._cssk_calendar_leaves())
        self.assertEqual(self._titles(self.sk_employee).count("Sviatok práce"), 1)

    def test_line_with_nothing_kept_is_still_listed(self):
        """A Czech line is in no working calendar by default."""
        self.assertFalse(self.cz_line._cssk_calendar_leaves())
        self.assertEqual(self._titles(self.cz_employee).count("Den vzniku státu"), 1)

    def test_regional_line_is_still_listed(self):
        region = self.env["res.country.state"].search(
            [("country_id", "=", self.sk.id)], limit=1
        ) or self.env["res.country.state"].create(
            {"name": "Region", "code": "RG", "country_id": self.sk.id}
        )
        self.sk_employee.address_id.state_id = region
        line = self._line(self.sk, f"{YEAR}-06-10", "Regional day")
        line.state_ids = region
        self.assertFalse(line._cssk_calendar_leaves())
        self.assertEqual(self._titles(self.sk_employee).count("Regional day"), 1)

    def test_line_reappears_when_its_calendar_holiday_is_removed(self):
        self.sk_line._cssk_calendar_leaves().unlink()
        self.assertEqual(self._titles(self.sk_employee).count("Sviatok práce"), 1)

    def test_holiday_of_a_company_out_of_view_does_not_hide_the_line(self):
        """Kept for the Slovak company only; seen from the Czech one."""
        self.cz_employee.address_id.country_id = self.sk
        self.assertEqual(self._titles(self.cz_employee).count("Sviatok práce"), 1)

    def test_two_lines_on_two_days_are_both_listed(self):
        other = self._line(self.sk, f"{YEAR}-05-08", "Deň víťazstva")
        self.assertTrue(other._cssk_calendar_leaves())
        titles = self._titles(self.sk_employee)
        self.assertEqual(titles.count("Sviatok práce"), 1)
        self.assertEqual(titles.count("Deň víťazstva"), 1)
