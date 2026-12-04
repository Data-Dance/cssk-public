"""The rules' "What to check" texts became steps, one per line.

The data file rewrites the English source on upgrade, but the catalogues load
with overwrite=False and would keep the old Slovak and Czech texts of the
changed source. Clear them here, before the catalogues load, so the new
translations take their place.

The description of SALE_DOMESTIC_VAT_EU changed too (a VAT number VIES
answered invalid is no longer reported)."""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    rules = api.Environment(cr, SUPERUSER_ID, {})["cssk.guardrail.rule"]
    rules._reset_fix_translations("l10n_cssk_guardrails")
    rules._reset_fix_translations(
        "l10n_cssk_guardrails", ("description",),
        xmlids=["rule_sale_domestic_vat_eu"])
