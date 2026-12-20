# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Order lines tell the Intra-Community position goods from services.

18.0's Czech chart has one domestic tax per rate for goods and services, so
``l10n_cz_vat_return``'s Intra-Community position maps it to both the goods
and the services intra-Community tax, and its ``map_tax`` keeps the one the
context names (``cz_tax_scope``), goods when nothing does. Invoice lines name
it themselves; core order lines do not, so without this a service sold to an
EU business got ``0% EU G`` (ř. 20, souhrnné hlášení code 0) instead of
``0% EU S`` (ř. 21, code 3), and kept it on the invoice made from the order.
"""

from collections import defaultdict

from odoo import models

from odoo.addons.l10n_cz_vat_return.models.account_fiscal_position import (
    CZ_TAX_SCOPE_KEY,
)


def cz_product_tax_scope(product):
    """``"service"``, ``"consu"`` (goods) or ``False`` for no product."""
    if not product:
        return False
    return "service" if product.type == "service" else "consu"


def with_cz_tax_scope(records, product):
    """``records`` with the kind of supply ``product`` is in the context."""
    scope = cz_product_tax_scope(product)
    return records.with_context(**{CZ_TAX_SCOPE_KEY: scope}) if scope else records


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _compute_tax_id(self):
        # Core caches the mapped taxes per (position, company, taxes) within
        # one call, so lines of different kinds must not share a call.
        by_scope = defaultdict(lambda: self.browse())
        for line in self:
            by_scope[cz_product_tax_scope(line.product_id)] |= line
        for scope, lines in by_scope.items():
            if scope:
                lines = lines.with_context(**{CZ_TAX_SCOPE_KEY: scope})
            super(SaleOrderLine, lines)._compute_tax_id()
