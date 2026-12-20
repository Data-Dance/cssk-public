# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Expenses: Original Receipts in One PDF",
    "version": "19.0.1.1.0",
    "summary": "Print the original receipts of the selected expenses as one "
               "PDF, and the expenses as an Excel list in the same order.",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "license": "AGPL-3",
    "category": "Human Resources/Expenses",
    "depends": ["hr_expense", "report_xlsx"],
    "data": ["report/original_receipts.xml"],
    "installable": True,
}
