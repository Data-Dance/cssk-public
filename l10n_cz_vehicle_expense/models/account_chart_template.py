# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class AccountChartTemplate(models.AbstractModel):
    _inherit = "account.chart.template"

    def _load(self, template_code, company, install_demo, force_create=True):
        """A company that loads the Czech chart after this module was
        installed gets the car taxes too. They are copies of the ř. 47
        twins, which ``l10n_cz_vat_return`` makes in its own ``_load``
        before this line is reached."""
        result = super()._load(
            template_code, company, install_demo, force_create)
        if template_code == "cz":
            companies = company or self.env.company
            companies._l10n_cz_create_selected_car_taxes()
            companies._l10n_cz_set_vehicle_depreciation_cap()
        return result
