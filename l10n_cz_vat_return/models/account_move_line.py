# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models

from .account_fiscal_position import CZ_TAX_SCOPE_KEY

#: Account code prefixes of the Czech chart that say what a line WITHOUT a
#: product is: 518 služby and 602 tržby z prodeje služeb are services; 501
#: materiál, 504 prodané zboží, 601 tržby za vlastní výrobky, 604 tržby za
#: zboží and the 02x tangible fixed assets are goods.
CZ_SERVICE_ACCOUNT_PREFIXES = ("518", "602")
CZ_GOODS_ACCOUNT_PREFIXES = ("501", "504", "601", "604", "02")


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    def _cz_tax_scope(self):
        """``"service"``, ``"consu"`` or ``False``: what this line supplies.

        The product's type decides; a line without a product is read off its
        account. ``False`` (no product, an account that says nothing) leaves
        the choice to ``account.fiscal.position.map_tax``.
        """
        self.ensure_one()
        if self.product_id:
            return "service" if self.product_id.type == "service" else "consu"
        code = self.account_id.code or ""
        if code.startswith(CZ_SERVICE_ACCOUNT_PREFIXES):
            return "service"
        if code.startswith(CZ_GOODS_ACCOUNT_PREFIXES):
            return "consu"
        return False

    def _get_computed_taxes(self):
        scope = self._cz_tax_scope()
        if not scope:
            return super()._get_computed_taxes()
        return super(
            AccountMoveLine, self.with_context(**{CZ_TAX_SCOPE_KEY: scope})
        )._get_computed_taxes()
