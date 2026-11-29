# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The import car tax for the companies that got the first two at install."""

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    companies = env["res.company"].search([("chart_template", "=", "cz")])
    created = companies._l10n_cz_create_selected_car_taxes()
    _logger.info(
        "l10n_cz_vehicle_expense: %s car tax(es) created on upgrade", created)
