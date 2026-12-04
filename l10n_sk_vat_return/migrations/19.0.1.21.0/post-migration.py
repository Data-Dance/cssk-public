# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Give existing Slovak companies the § 50 proportional-deduction taxes
``23% K`` / ``19% K`` / ``5% K``.

``@template`` data reaches a company only when its chart is loaded, so an
existing company gets them here, through the same loader as 19.0.1.19.0: only
the taxes a company lacks are loaded, so re-running is harmless.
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
    _logger.info("l10n_sk_vat_return 19.0.1.21.0: %s tax(es) loaded across "
                 "%s company/companies", loaded, len(companies))
