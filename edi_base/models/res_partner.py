from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    # The GLN (``account_add_gln``), its name search and its place on the
    # form belong to ``edi_base_gs1``: only the EDIFACT providers identify
    # parties by GLN. Peppol resolves scheme:id endpoints and needs none of it.

    edi_auto_send_override = fields.Boolean(
        string="Override EDI auto-send",
        help="Enable per-message-type overrides of the global auto-send "
        "configuration for this customer/vendor. When off (the default), "
        "outbound EDI messages follow the global ir.config_parameter "
        "values. When on, each provider module exposes per-message-type "
        "Selection fields (`always` / `never` / `default`) that take "
        "precedence over the global setting for this commercial partner.",
    )

    def _edi_resolve_auto_send(self, override_field_name, config_param):
        """Generic resolver used by all provider auto-send helpers.

        Reads the per-partner Selection override (`always` / `never` /
        `default`) from the commercial partner, cascading. When the
        override is `default` (or `edi_auto_send_override` is off on the
        commercial partner), falls through to the global ir.config_parameter.
        """
        self.ensure_one()
        cp = self.commercial_partner_id
        if cp.edi_auto_send_override and override_field_name in cp._fields:
            override = getattr(cp, override_field_name)
            if override == "always":
                return True
            if override == "never":
                return False
        return (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param(config_param, "True")
            .lower()
            not in ("0", "false")
        )
