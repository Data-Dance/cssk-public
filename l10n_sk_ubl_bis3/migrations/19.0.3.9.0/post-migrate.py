# -*- coding: utf-8 -*-
"""Move the partners whose DIČ Odoo's l10n_sk_peppol just derived onto 0245.

This version depends on ``l10n_sk_peppol``, so upgrading it installs that
module first, and its post-init hook fills every empty Slovak DIČ from the IČ
DPH — in raw SQL. That bypasses ``res.partner.write``, which is what moves a
partner from ``9950`` onto ``0245`` on its first DIČ, and core's
``_compute_peppol_eas`` never revisits a valid ``9950``. Without this, every
Slovak VAT payer that had no DIČ before the upgrade would hold one afterwards
and still be published as ``9950:<IČ DPH>`` (measured on a rehearsal database).

The same conservative action as the 19.0.2.0.0 migration: only partners whose
endpoint is empty or is exactly what core derived from the VAT number move.
"""

import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    from odoo import api, SUPERUSER_ID
    from odoo.addons.l10n_sk_ubl_bis3 import adopt_dic_participants

    env = api.Environment(cr, SUPERUSER_ID, {})
    candidates, moved = adopt_dic_participants(env)
    _logger.info(
        "l10n_sk_ubl_bis3: moved %s of %s Slovak partner(s) holding a DIČ "
        "from 9950 onto 0245; the rest have a hand-set endpoint.",
        len(moved), len(candidates),
    )
