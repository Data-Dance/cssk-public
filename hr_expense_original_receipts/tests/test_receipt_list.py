# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import io
from datetime import datetime

from openpyxl import load_workbook

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged

from odoo.addons.hr_expense.tests.common import TestExpenseCommon


@tagged("post_install", "-at_install")
class TestReceiptList(TestExpenseCommon):

    def _expense(self, name, date, amount, **values):
        return self.env["hr.expense"].create({
            "name": name,
            "date": date,
            "employee_id": self.expense_employee.id,
            "product_id": self.product_c.id,
            "total_amount_currency": amount,
            "tax_ids": [Command.clear()],
            **values,
        })

    def _sheet(self, expenses, user=None, formulas=False):
        report = self.env["ir.actions.report"].with_context(active_model="hr.expense")
        if user:
            report = report.with_user(user)
        content, kind = report._render_xlsx(
            "hr_expense_original_receipts.receipt_list_xlsx", expenses.ids, {})
        self.assertEqual(kind, "xlsx")
        return load_workbook(io.BytesIO(content), data_only=not formulas).active

    def _rows(self, sheet):
        titles, *rows = sheet.iter_rows(values_only=True)
        return [dict(zip(titles, row)) for row in rows]

    def test_rows_amounts_and_total(self):
        home = self.env.company.currency_id.name
        tax = self.env["account.tax"].create({
            "name": "VAT 23", "amount": 23, "type_tax_use": "purchase"})
        vendor = self.env["res.partner"].create({
            "name": "Vzorová pumpa", "country_id": self.env.ref("base.sk").id})
        fuel = self._expense("Tankovanie", "2026-11-20", 123, vendor_id=vendor.id,
                             tax_ids=[Command.set(tax.ids)])
        hotel = self._expense("Hotel", "2026-11-03", 500, currency_id=self.other_currency.id)
        hotel.total_amount = 200
        self.env["ir.attachment"].create({
            "name": "a.txt", "raw": b"x", "res_model": "hr.expense", "res_id": fuel.id})

        first, second, total = self._rows(self._sheet(fuel | hotel))

        self.assertEqual(first["Description"], "Hotel")
        self.assertEqual(first["Date"], datetime(2026, 11, 3))
        self.assertEqual(first["Currency"], self.other_currency.name)
        self.assertEqual(first["Amount on the receipt"], 500)
        self.assertEqual(first["Exchange rate"], 2.5)
        self.assertEqual(first[f"Total ({home})"], 200)
        self.assertEqual(first["Files"], 0)
        self.assertEqual(second["Vendor"], "Vzorová pumpa")
        self.assertEqual(second["Vendor country"], "SK")
        self.assertIsNone(second["Exchange rate"])
        self.assertEqual(second[f"Without VAT ({home})"], 100)
        self.assertEqual(second[f"VAT ({home})"], 23)
        self.assertEqual(second["Taxes"], "VAT 23")
        self.assertEqual(second["Files"], 1)
        self.assertEqual(second["Account"], fuel.account_id.code)
        self.assertEqual(total["Date"], "Total")
        self.assertEqual(total[f"Total ({home})"], 323)
        self.assertEqual(total[f"VAT ({home})"], 23)
        self.assertIsNone(total["Amount on the receipt"])

    def test_total_is_a_formula_and_a_description_is_not(self):
        expense = self._expense('=HYPERLINK("http://example.com")', "2026-11-01", 5)
        sheet = self._sheet(expense, formulas=True)
        self.assertEqual(sheet["B2"].data_type, "s")
        formulas = [cell.value for cell in sheet[3] if cell.data_type == "f"]
        self.assertEqual(len(formulas), 3)
        self.assertTrue(all(f.startswith("=SUM(") for f in formulas))

    def test_two_companies_in_two_currencies_have_no_total(self):
        other = self.company_data_2["company"]
        other.currency_id = self.other_currency
        employee = self.env["hr.employee"].sudo().create({"name": "Other", "company_id": other.id})
        foreign = self.env["hr.expense"].with_company(other).create({
            "name": "Other company", "date": "2026-11-02", "employee_id": employee.id,
            "company_id": other.id, "product_id": self.product_c.id,
            "total_amount_currency": 7, "tax_ids": [Command.clear()]})
        rows = self._rows(self._sheet(self._expense("Own", "2026-11-01", 5) | foreign))
        self.assertEqual(len(rows), 2)
        self.assertEqual([row["Company"] for row in rows], [self.env.company.name, other.name])
        self.assertEqual(rows[1]["Company currency"], self.other_currency.name)

    def test_rights_are_those_of_the_expenses(self):
        expense = self._expense("Private", "2026-11-01", 5)
        stranger = new_test_user(self.env, "list_stranger", groups="base.group_user",
                                 company_id=self.env.company.id)
        with self.assertRaises(AccessError):
            self._sheet(expense, stranger)
        rows = self._rows(self._sheet(expense, self.expense_user_employee))
        self.assertEqual(rows[0]["Description"], "Private")
