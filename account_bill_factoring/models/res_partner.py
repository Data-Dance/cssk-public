# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = "res.partner"

    is_factoring_company = fields.Boolean(
        string="Factoring Company",
        help="This company buys its clients' receivables. Bills of its clients "
        "can be marked as factored and paid into its bank accounts.",
    )
    factoring_partner_id = fields.Many2one(
        "res.partner",
        string="Factored By",
        domain="[('is_factoring_company', '=', True)]",
        ondelete="restrict",
        help="New bills from this supplier start as factored to this company. "
        "Each bill can still be changed; changing this never touches existing "
        "bills.",
    )
    factoring_date_from = fields.Date(
        string="Factored Since",
        help="Bills dated before this day do not start as factored. Leave "
        "empty when the factoring has no start date.",
    )

    @api.model
    def _commercial_fields(self):
        return super()._commercial_fields() + [
            "is_factoring_company",
            "factoring_partner_id",
            "factoring_date_from",
        ]

    @api.constrains("factoring_partner_id")
    def _check_factoring_partner_id(self):
        for partner in self:
            factor = partner.factoring_partner_id.commercial_partner_id
            if factor and factor == partner.commercial_partner_id:
                raise ValidationError(
                    _("%(partner)s cannot be its own factoring company.",
                      partner=partner.display_name)
                )

    def _factoring_partner_on(self, date):
        """The factoring company this supplier's bill dated ``date`` is paid
        to by default, or an empty recordset."""
        self.ensure_one()
        supplier = self.commercial_partner_id
        factor = supplier.factoring_partner_id.commercial_partner_id
        since = supplier.factoring_date_from
        if factor and (not since or not date or date >= since):
            return factor
        return self.browse()
