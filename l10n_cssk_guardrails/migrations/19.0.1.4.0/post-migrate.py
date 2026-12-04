"""The sweep wizard's intro now mentions payments.

An upgrade rewrites the English arch of the view but loads the catalogues
with overwrite=False, and the view's Slovak and Czech arch keep the old
sentence (verified on an upgraded database). Drop the view's non-English
arch here, before the catalogues load, so they fill it again from the new
translations. The rules' texts need nothing: the accounting rules are new
records, and no existing rule's text changed."""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    view = env.ref("l10n_cssk_guardrails.cssk_guardrail_sweep_view_form",
                   raise_if_not_found=False)
    if not view:
        return
    cr.execute(
        """UPDATE ir_ui_view
              SET arch_db = jsonb_build_object('en_US', arch_db->'en_US')
            WHERE id = %s AND arch_db ? 'en_US'""", [view.id])
    view.invalidate_recordset(["arch_db"])
