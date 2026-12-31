# Copyright 2022 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import _, api, exceptions, fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    partner_gid = fields.Char(
        "Company database ID",
        related="partner_id.partner_gid",
        # Writable through the related field's own inverse. The explicit
        # inverse copied from old core named a method that no longer exists.
        readonly=False,
        store=True,
    )

    partner_autocomplete_provider = fields.Selection(
        selection=lambda self: self.env[
            "res.company"
        ]._selection_partner_autocomplete_provider(),
        string="Autocomplete provider",
        required=True,
        # No lookup leaves for Odoo unless chosen: "Odoo IAP" is paid.
        default=lambda self: self.env["partner.autocomplete.provider.none"]._name,
    )

    def _selection_partner_autocomplete_provider(self):
        return self.env[
            "partner.autocomplete.provider.registry"
        ]._get_available_providers()

    # Following are one2many fields that also can be populated from partner_autocomplete
    child_contact_ids = fields.One2many(related="partner_id.child_ids", readonly=False)
