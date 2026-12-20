# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models

from odoo.addons.l10n_cz_vat_return_sale.models.sale_order_line import (
    with_cz_tax_scope,
)


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _purchase_service_get_price_unit_and_taxes(self, supplierinfo,
                                                   purchase_order):
        """The purchase order a sold service raises with its subcontractor.

        Core maps through ``purchase_order.fiscal_position_id``, so the order
        carries the hint.
        """
        return super()._purchase_service_get_price_unit_and_taxes(
            supplierinfo, with_cz_tax_scope(purchase_order, self.product_id))
