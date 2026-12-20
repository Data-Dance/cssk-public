# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models

from .sale_order_line import with_cz_tax_scope


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    def _sale_prepare_sale_line_values(self, order, price):
        """A cost re-invoiced to the customer: the order line it adds too.

        Core maps through ``order.fiscal_position_id``, so the order carries
        the hint.
        """
        return super()._sale_prepare_sale_line_values(
            with_cz_tax_scope(order, self.product_id), price)
