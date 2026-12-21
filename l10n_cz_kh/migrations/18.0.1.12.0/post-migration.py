# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Put the refreshed DPHKH1 schema (03.01.17) on the version record.

The record is ``noupdate``, so the data file reaches a new database only. The
change is documentation: the old copy validates the same files.
"""
import base64

from odoo import SUPERUSER_ID, api
from odoo.tools.misc import file_open


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    record = env.ref("l10n_cz_kh.cz_kh_version_2025", raise_if_not_found=False)
    if not record:
        return
    with file_open("l10n_cz_kh/data/dphkh1_epo2.xsd", "rb") as schema:
        record.xml_schema_data = base64.b64encode(schema.read())
