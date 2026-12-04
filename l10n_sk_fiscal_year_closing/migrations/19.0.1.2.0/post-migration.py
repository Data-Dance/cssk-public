# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
"""Give SK companies the "Year-end closing" journal (UZAV) and leave it out of
the statutory statements. A closing already posted into another journal is not
moved: the pre-close check names that journal for the next closing."""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    for company in env["res.company"].search([("chart_template", "=", "sk")]):
        env["account.fiscalyear.closing"]._l10n_sk_closing_journal(
            company, create=True)
