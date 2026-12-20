# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Purchase order lines tell the Intra-Community position goods from services.

See ``l10n_cz_vat_return_sale``: without this a service bought from an EU
business was self-assessed as an acquisition of goods (``21% EU G``, ř. 3/4)
instead of a received service (``21% EU S``, ř. 5/6).
"""

from odoo import api, models

from odoo.addons.l10n_cz_vat_return.models.account_fiscal_position import (
    CZ_TAX_SCOPE_KEY,
)


def _scope(product):
    if not product:
        return False
    return "service" if product.type == "service" else "consu"


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    def _compute_tax_id(self):
        # Core maps line by line, so one call per line costs nothing extra.
        for line in self:
            scope = _scope(line.product_id)
            if scope:
                line = line.with_context(**{CZ_TAX_SCOPE_KEY: scope})
            super(PurchaseOrderLine, line)._compute_tax_id()

    @api.model
    def _prepare_purchase_order_line(self, product_id, product_qty, product_uom,
                                     company_id, supplier, po):
        """Lines a procurement creates (reordering rules, MTO, dropship).

        Core maps through ``po.fiscal_position_id``, so the order carries the
        hint. 18.0 names the fifth parameter ``supplier``; it is passed
        through positionally, as every core caller does.
        """
        scope = _scope(product_id)
        if scope:
            po = po.with_context(**{CZ_TAX_SCOPE_KEY: scope})
        return super()._prepare_purchase_order_line(
            product_id, product_qty, product_uom, company_id, supplier, po)
