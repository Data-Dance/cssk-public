# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from xlsxwriter.utility import xl_range

from odoo import models


class ReceiptListXlsx(models.AbstractModel):
    """The selected expenses as a sheet, for whoever types them into another
    accounting program. Its rows follow the pages of *Original Receipts*."""

    _name = "report.hr_expense_original_receipts.receipt_list_xlsx"
    _inherit = "report.report_xlsx.abstract"
    _description = "Receipt list of expenses (XLSX)"

    def _columns(self, expenses):
        """``[(title, width, kind, value of an expense)]``"""
        _ = self.env._
        selection = {
            name: dict(expenses._fields[name]._description_selection(self.env))
            for name in ("payment_mode", "state")
        }
        companies = expenses.company_currency_id
        home = companies.name if len(companies) == 1 else _("company currency")

        def rate(expense):
            # As the ECB quotes it: foreign units for one of the company's.
            if expense.currency_id == expense.company_currency_id or not expense.total_amount:
                return None
            return expense.total_amount_currency / expense.total_amount

        columns = [
            (_("Date"), 11, "date", lambda e: e.date),
            (_("Description"), 36, "text", lambda e: e.name),
            (_("Vendor"), 26, "text", lambda e: e.vendor_id.name),
            (_("Vendor country"), 10, "text", lambda e: e.vendor_id.country_id.code),
            (_("Vendor VAT number"), 16, "text", lambda e: e.vendor_id.vat),
            (_("Category"), 20, "text", lambda e: e.product_id.name),
            (_("Account"), 10, "text",
             lambda e: e.account_id.with_company(e.company_id).code),
            (_("Employee"), 20, "text", lambda e: e.employee_id.name),
            (_("Paid by"), 14, "text", lambda e: selection["payment_mode"].get(e.payment_mode)),
            (_("Currency"), 9, "text", lambda e: e.currency_id.name),
            (_("Amount on the receipt"), 13, "amount", lambda e: e.total_amount_currency),
            (_("Exchange rate"), 11, "rate", rate),
            (_("Total (%s)", home), 13, "total", lambda e: e.total_amount),
            (_("Without VAT (%s)", home), 13, "total", lambda e: e.untaxed_amount),
            (_("VAT (%s)", home), 11, "total", lambda e: e.tax_amount),
            (_("Taxes"), 20, "text", lambda e: ", ".join(e.tax_ids.mapped("name"))),
            (_("Files"), 7, "count", lambda e: len(e.attachment_ids)),
            (_("Status"), 12, "text", lambda e: selection["state"].get(e.state)),
        ]
        if len(expenses.company_id) > 1:
            columns.insert(0, (_("Company"), 20, "text", lambda e: e.company_id.name))
        if len(companies) > 1:
            columns.insert(-5, (_("Company currency"), 9, "text", lambda e: e.company_currency_id.name))
        return columns

    def generate_xlsx_report(self, workbook, data, expenses):
        expenses = expenses._original_receipts_sorted()
        sheet = workbook.add_worksheet(self.env._("Receipts")[:31])
        base = {"valign": "top", "border": 1, "border_color": "#BFBFBF"}
        formats = {
            "text": {"text_wrap": True},
            "date": {"num_format": "dd.mm.yyyy", "align": "left"},
            "amount": {"num_format": "#,##0.00"},
            "total": {"num_format": "#,##0.00"},
            "rate": {"num_format": "#,##0.0000##"},
            "count": {"num_format": "0"},
        }
        styles = {kind: workbook.add_format({**base, **extra}) for kind, extra in formats.items()}
        header = workbook.add_format(
            {**base, "bold": True, "text_wrap": True, "bg_color": "#E7E6E6"})
        no_file = workbook.add_format({**base, "bold": True, "bg_color": "#FFD966"})
        bold = workbook.add_format({**base, "bold": True})
        bold_total = workbook.add_format({**base, "bold": True, "num_format": "#,##0.00"})

        columns = self._columns(expenses)
        last_row, last_column = len(expenses), len(columns) - 1
        for column, (title, width, _kind, _value) in enumerate(columns):
            sheet.set_column(column, column, width)
            sheet.write_string(0, column, title, header)
        for row, expense in enumerate(expenses, 1):
            for column, (_title, _width, kind, get_value) in enumerate(columns):
                value = get_value(expense)
                style = styles[kind]
                if kind == "count" and not value:
                    style = no_file
                if value is None or value is False or value == "":
                    sheet.write_blank(row, column, None, style)
                elif kind == "text":
                    # Never write(): a description starting with "=" is text.
                    sheet.write_string(row, column, value, style)
                elif kind == "date":
                    sheet.write_datetime(row, column, value, style)
                else:
                    sheet.write_number(row, column, value, style)

        # Amounts of two companies in different currencies have no sum.
        if expenses and len(expenses.company_currency_id) == 1:
            total_row = last_row + 1
            sheet.write_string(total_row, 0, self.env._("Total"), bold)
            for column, (_title, _width, kind, get_value) in enumerate(columns):
                if kind == "total":
                    total = expenses.company_currency_id.round(sum(map(get_value, expenses)))
                    sheet.write_formula(
                        total_row, column,
                        f"=SUM({xl_range(1, column, last_row, column)})", bold_total, total)

        sheet.autofilter(0, 0, last_row, last_column)
        sheet.freeze_panes(1, 0)
        sheet.repeat_rows(0)
        sheet.set_landscape()
        sheet.set_paper(9)
        sheet.fit_to_pages(1, 0)
