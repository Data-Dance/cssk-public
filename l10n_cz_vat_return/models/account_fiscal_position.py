# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models
from odoo.tools import unique

#: Context key carrying the kind of supply a tax is being mapped for:
#: ``"service"`` or ``"consu"`` (goods), the values of ``account.tax.tax_scope``.
#: Set by ``account.move.line._get_computed_taxes``; see there for how a line
#: decides.
CZ_TAX_SCOPE_KEY = "cz_tax_scope"


class AccountFiscalPosition(models.Model):
    _inherit = "account.fiscal.position"

    def map_tax(self, taxes):
        """Choose the goods or the service destination by the kind of supply.

        18.0's Czech chart has ONE domestic 21 % and ONE domestic 12 % tax for
        goods and services alike, on both sides, while the intra-Community
        taxes it replaces them with come in pairs that report on different
        rows: ``0% EU G`` (ř. 20, souhrnné hlášení code 0) against
        ``0% EU S`` (ř. 21, code 3), ``21% EU G`` (ř. 3/4) against
        ``21% EU S`` (ř. 5/6). The Intra-Community position therefore maps
        each domestic tax to both, and core ``map_tax`` returns every
        destination it finds: a line would carry two taxes.

        Where one source has destinations of more than one ``tax_scope``, this
        keeps those of the scope in the context (``cz_tax_scope``), and goods
        when nothing says. Goods is the default because the callers that
        give no hint (a sale or purchase order line) mostly carry stored
        products, and because a service line without a product is caught by
        the account it is booked to (see
        ``account.move.line._cz_tax_scope``). A source with a single
        destination, or destinations of one scope, maps as in core.
        """
        if not self or not taxes:
            return super().map_tax(taxes)
        tax_map = self.tax_map or {}
        if not any(len(tax_map.get(tax.id, ())) > 1 for tax in taxes):
            return super().map_tax(taxes)
        scope = self.env.context.get(CZ_TAX_SCOPE_KEY) or "consu"
        Tax = self.env["account.tax"]
        mapped = []
        for tax in taxes:
            dest_ids = tax_map.get(tax.id, [tax.id])
            if len(dest_ids) > 1:
                dests = Tax.browse(dest_ids)
                if len(set(dests.mapped("tax_scope"))) > 1:
                    # The supply's kind; failing that, a destination for
                    # either kind; only failing both, every destination.
                    chosen = (dests.filtered(lambda t: t.tax_scope == scope)
                              or dests.filtered(lambda t: not t.tax_scope))
                    dest_ids = chosen.ids or dest_ids
            mapped.extend(dest_ids)
        return Tax.browse(unique(mapped))
