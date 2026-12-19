# -*- coding: utf-8 -*-
from . import models


def adopt_dic_participants(env):
    """Move Slovak partners on 9950 that hold a DIČ onto 0245 + that DIČ.

    Odoo's ``l10n_sk_peppol`` fills an empty DIČ from the IČ DPH in SQL when it
    is installed, and core's ``_compute_peppol_eas`` never revisits a stored
    ``9950``, so a database's existing VAT payers keep ``9950:<IČ DPH>``
    although their DIČ is now known. Run on install (this module auto-installs
    with ``account_peppol``, so a database can gain it with partners already
    there) and by the 19.0.3.9.0 migration on upgrade. The action is conservative:
    a hand-set endpoint is left alone.
    """
    candidates = env["res.partner"].with_context(active_test=False).search(
        [("peppol_eas", "=", "9950"), ("country_id.code", "=", "SK"),
         ("l10n_sk_dic", "!=", False)]
    )
    return candidates, candidates.action_l10n_sk_adopt_dic_participant()


def post_init_hook(env):
    adopt_dic_participants(env)


def uninstall_hook(env):
    # Scrub the SK format value from partners so the stored Selection stays valid.
    env["res.partner"]._clear_removed_edi_formats("ubl_bis3_sk")
