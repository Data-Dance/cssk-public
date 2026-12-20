---
title: Expenses — Original Receipts in One PDF
summary: Prints the original receipts of the selected expenses as one PDF, each page headed with the expense it belongs to.
verified: 19.0.1.1.0
---

Select expenses in the list and choose *Print → Original Receipts*. The PDF holds only the attached files, PDFs and photos alike, without the report page that Odoo's own *Expenses Report* puts before each expense. It is meant for handing the receipts of a month to an accountant.

- Expenses are ordered by date, then by the order they were entered. All files of an expense are printed, not only the main one; the same file attached twice to one expense is printed once.
- Each page gets a strip above the receipt with the date, description, amount, employee and file name. An amount in a foreign currency is followed by the amount in the company's currency. The strip is added to the page, so it covers nothing.
- A photo is turned the way the phone was held.
- If an expense has no file, or a file cannot be printed (damaged, protected by a password, neither a PDF nor a picture), the first page of the PDF names it and gives the reason.

The files are read from the expense. The copies Odoo attaches to the journal entry are not printed again.

## Receipt list in Excel

*Print → Receipt List (XLSX)* gives the same expenses, in the same order as the PDF, one row each. It is meant for an accountant who enters them into another program.

- The vendor, the vendor's country and VAT number, category, account, employee and who paid.
- The amount and currency on the receipt, the exchange rate (foreign units for one unit of the company's currency) and the total, the amount without VAT and the VAT in the company's currency. The last row adds up the company-currency columns.
- The number of attached files. Zero is highlighted: that receipt is missing from the PDF too.

The VAT is what the expense in Odoo says; the list does not decide whether it can be deducted. An expense with several VAT rates is one row with the VAT added up and the taxes named.
