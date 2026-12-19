# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Give existing Slovak companies the fiscal position "Domestic, not a VAT
payer" and its ``0% NP`` tax.

``@template`` data reaches a company only when its chart is loaded, so an
existing company gets them here, through the same loader as 19.0.1.19.0: only
what a company lacks is loaded, so re-running is harmless. Documents already
booked keep their fiscal position; the new one applies to documents created
from now on, and to a draft whose contact is selected again.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    companies = env["res.company"].search([("chart_template", "=", "sk")])
    loaded = env["account.chart.template"]._cssk_load_sk_eu_service_taxes(
        companies)
    _logger.info("l10n_sk_vat_return 19.0.1.23.0: %s tax(es) loaded across "
                 "%s company/companies", loaded, len(companies))
