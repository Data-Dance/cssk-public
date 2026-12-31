# -*- coding: utf-8 -*-
from . import models


def uninstall_hook(env):
    # Scrub the SK format value from partners so the stored Selection stays valid.
    # 17.0: no _clear_removed_edi_formats (18.0+); plain SQL does the same.
    # peppol_eas '0245' is deliberately NOT cleared: edi_base_peppol and
    # edi_epostak_base declare it too, and the field's ondelete='set null'
    # clears it only when no installed module offers it any more.
    env.cr.execute(
        "UPDATE res_partner SET ubl_cii_format = NULL WHERE ubl_cii_format = 'ubl_bis3_sk'")
