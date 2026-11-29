# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Give the companies that already keep Czech books the car taxes, and
    the tax depreciation register its § 30e limit where it has none."""
    companies = env["res.company"].search([("chart_template", "=", "cz")])
    created = companies._l10n_cz_create_selected_car_taxes()
    capped = companies._l10n_cz_set_vehicle_depreciation_cap()
    _logger.info(
        "l10n_cz_vehicle_expense: %s car tax(es) created, § 30e limit set "
        "for %s company(ies)", created, capped)
