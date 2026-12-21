# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

"""Give the new BONUS rule its accounts in a database installed before it.

The mapping is written when the Slovak chart is loaded, so a company set up
before the rule existed has none for it, and its bonus would leave the payslip
entry unbalanced. Only this rule is mapped: the others keep whatever accounts
the company has chosen since.
"""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    env["account.chart.template"]._l10n_sk_payroll_map_rules(
        "l10n_sk_hr_payroll_oca.l10n_sk_bonus"
    )
