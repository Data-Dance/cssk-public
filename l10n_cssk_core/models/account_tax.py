# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import api, models


class AccountTax(models.Model):
    _inherit = "account.tax"

    @api.model
    def _cssk_add_tax_details(self, base_lines, company, tax_lines=None):
        """Compute and round the ``tax_details`` of ``base_lines``, in place.

        The one place our modules reach Odoo's tax computation for base lines
        they built themselves. Core spells it as two calls that are only ever
        correct together -- the unrounded details are not monetary amounts --
        and spells it differently per version, so the pair lives here and a
        port changes this method instead of every caller.

        :param base_lines: dicts from ``_prepare_base_line_for_taxes_computation``.
        :param company:    the company owning them (rounding method, currency).
        :param tax_lines:  booked tax lines to round from, when there are any.
        """
        self._add_tax_details_in_base_lines(base_lines, company)
        self._round_base_lines_tax_details(base_lines, company, tax_lines=tax_lines)
