# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Close DPPDP9 at the periods begun in 2025 and refresh its schema.

DPPD10 arrives as new data. The DPPDP9 version is ``noupdate``, so the end
date and the refreshed schema reach an installed database only through this
script. The end date is set only where none is, so an accountant's own edit
stays.

A return entered for a period begun in 2026 still points at DPPDP9. It is not
moved: its typed adjustment lumps (``r70_other`` / ``r170_other``) have no
row on DPPD10 and would be dropped without a word by the next compute. The
export now refuses it, naming the version to choose; the log lists them.
"""
import base64
import logging

from odoo import SUPERUSER_ID, api
from odoo.tools.misc import file_open

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    ver = env.ref("l10n_cz_dppo.cz_dppo_version_2025", raise_if_not_found=False)
    if not ver:
        return
    if not ver.valid_to:
        ver.valid_to = "2025-12-31"
    with file_open("l10n_cz_dppo/data/dppdp9_epo2.xsd", "rb") as schema:
        ver.xml_schema_data = base64.b64encode(schema.read())
    stranded = env["cssk.income.tax.return"].search([
        ("version_id", "=", ver.id),
        ("date_from", ">", "2025-12-31"),
        ("state", "in", ("draft", "preview")),
    ])
    for ret in stranded:
        _logger.warning(
            "DPPO return %s (id %s, %s – %s) is on DPPDP9, which covers "
            "periods begun 2021-2025; choose DPPD10 on it and compute again "
            "before exporting.", ret.display_name, ret.id, ret.date_from,
            ret.date_to)
