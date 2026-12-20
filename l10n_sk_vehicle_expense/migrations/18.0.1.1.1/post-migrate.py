# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The deducted half of the vehicle VAT takes the odd cent.

Until 1.2.1 the vehicle taxes listed the deducted leg before the undeducted
one, and Odoo gives the rounding remainder of two equal legs to the first: on
a VAT of 32.91 the company deducted 16.45 and expensed 16.46, where the half
rounded up, 16.46, is what is deducted. The template now lists the undeducted
leg first; this reorders the legs of the taxes that already exist.

Only the order changes, and only for bills entered from now on. A posted bill
keeps the cents it was posted with.
"""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    companies = env["res.company"].search([("chart_template", "=", "sk")])
    if companies:
        env["account.chart.template"]._l10n_sk_vehicle_order_repartition(
            companies)
