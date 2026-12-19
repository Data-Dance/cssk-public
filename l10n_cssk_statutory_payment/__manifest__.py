# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "CZ/SK Statutory Payments",
    "version": "19.0.1.0.0",
    "summary": "Recognise payroll, tax and insurance payments on bank statements, "
               "mark their type and period, and book them to the right account.",
    "description": """
CZ/SK Statutory Payments
========================

Payments that no invoice stands behind: net wages, social and health
insurance, wage-tax advances, VAT, income tax, road tax, the financial
transaction tax, bank fees. When payroll and taxes are not produced in Odoo,
these bank lines are the only trace of them in the books, so they have to be
recognised, marked and booked, or the ledger understates costs and
liabilities all year.

* ``cssk.statutory.payment.type``: what a payment is (category, default
  account by code prefix, per-company account override, period kind).
* ``cssk.statutory.payment.rule``: how to recognise it on a bank line:
  counterparty IBAN pattern, constant / variable / specific symbol patterns,
  label pattern, "the payee is an employee", and where the period sits
  (named groups ``mm`` / ``yyyy`` in the symbol). Country modules ship the
  rules (``l10n_sk_statutory_payment``).
* ``account.bank.statement.line``: type, period and the rule that matched,
  set when the line is created and on demand. "Book" moves the suspense leg
  to the type's account and stamps type and period on the journal item;
  "Undo" is Odoo's own.

Depends on ``account`` and ``l10n_cssk_payment_symbols`` only: Community and
Enterprise alike, no reconciliation widget required.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "license": "AGPL-3",
    "category": "Accounting/Localizations",
    "depends": ["account", "l10n_cssk_payment_symbols"],
    "data": [
        "security/ir.model.access.csv",
        "data/statutory_payment_type_data.xml",
        "views/statutory_payment_type_views.xml",
        "views/statutory_payment_rule_views.xml",
        "views/account_bank_statement_line_views.xml",
        "views/res_config_settings_views.xml",
        "views/statutory_payment_coverage_views.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
}
