# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""DPH priznanie → reconcile-with-účtovníctvo action (umbrella module)."""
from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_amount

_ICON = {"ok": "✅", "mismatch": "⚠️", "info": "ℹ️"}


class CSSKVatReturn(models.Model):
    _inherit = "cssk.vat.return"

    # For the buttons: the forms are shared with the Czech suite. The related
    # of the 19.0 base modules is not on this series.
    l10n_sk_country_code = fields.Char(related="country_id.code")

    def _l10n_sk_check_slovak_filing(self):
        """The comparison reads Slovak rows; on another country's filing it
        would compare figures that mean something else."""
        if self.country_id.code != "SK":
            raise UserError(_(
                "This comparison is for Slovak filings. %(name)s belongs to "
                "a company filing in %(country)s.",
                name=self.display_name,
                country=self.country_id.name or "?"))

    def action_reconcile_books(self):
        """Porovnanie priznania s účtovníctvom (účet 343 + tržby)."""
        self.ensure_one()
        self._l10n_sk_check_slovak_filing()
        recon = self.env["l10n.sk.dph.reconciliation"]
        rows = recon.reconcile_dph_books(self)
        body = ["<b>%s</b>:<ul>" % _("Porovnanie priznania s účtovníctvom")]
        for r in rows:
            body.append("<li>%s %s — priznanie %s / účtovníctvo %s "
                        "(rozdiel %s)</li>" % (
                            _ICON.get(r["status"], ""), r["label"],
                            format_amount(self.env, r["left"], self.currency_id),
                            format_amount(self.env, r["right"], self.currency_id),
                            format_amount(self.env, r["diff"], self.currency_id)))
        body.append("</ul>")
        warnings = recon.check_kontroly_dph_books(self)
        if warnings:
            body.append("<b>%s</b><ul>%s</ul>" % (
                _("Upozornenia:"),
                "".join("<li>%s</li>" % w["detail"] for w in warnings)))
        self.message_post(body="".join(body))
        return {
            "type": "ir.actions.client", "tag": "display_notification",
            "params": {
                "title": _("Porovnanie s účtovníctvom"),
                "message": (_("%d upozornení — pozri záznam.", len(warnings))
                            if warnings else _("Priznanie sa zhoduje s účtom 343.")),
                "type": "warning" if warnings else "success", "sticky": False,
            },
        }
