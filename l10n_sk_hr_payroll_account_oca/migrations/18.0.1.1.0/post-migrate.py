# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

"""Give the new BONUS rule its accounts in a database installed before it.

The mapping is written when the Slovak chart is loaded, so a company set up
before the rule existed has none for it, and its bonus would leave the payslip
entry unbalanced. Only this rule is mapped, and only where the company has
no usable account on it: every other rule keeps the accounts the company
chose since.
"""

from odoo import SUPERUSER_ID, api

from odoo.addons.l10n_sk_hr_payroll_account_oca.models.account_chart_template import ACC_WAGE


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    rule = env.ref("l10n_sk_hr_payroll_oca.l10n_sk_bonus", raise_if_not_found=False)
    if not rule:
        return
    Account = env["account.account"]
    for company in env["res.company"].search([("chart_template", "=", "sk")]):
        domain = Account._check_company_domain(company)
        company_rule = rule.with_company(company)
        configured = company_rule.account_debit | company_rule.account_credit
        if configured.filtered_domain(domain):
            continue
        account = Account.with_company(company).search(
            [("code", "=", ACC_WAGE), *domain], limit=1
        )
        if account:
            company_rule.write({"account_debit": account.id, "account_credit": False})
