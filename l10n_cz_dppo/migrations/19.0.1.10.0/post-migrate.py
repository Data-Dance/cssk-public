# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Give an installed DPPDP9 version ř. 220 and ř. 330 (19.0.1.10.0).

The version and its rows are ``noupdate`` data, so an upgrade does not add
rows. This script does, by row code; a row that exists is left as it is. No
existing row is touched: both are sums of rows already there, and a return
gets them the next time it is computed.
"""
from odoo import SUPERUSER_ID, api

NEW_ROWS = [
    {"code": "r220", "kind": "aggregate", "sequence": 45,
     "name": "ř.220 Základ daně po úpravě o část připadající na "
             "komplementáře a o příjmy vyňaté ze zdanění "
             "(ř.200 − 201 − 210) nebo daňová ztráta",
     "aggregate_formula": "r200"},
    {"code": "r330", "kind": "aggregate", "sequence": 125,
     "name": "ř.330 Daň po snížení na ř.319, 319a a po zápočtu na ř.320",
     "aggregate_formula": "r310"},
]


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    ver = env.ref("l10n_cz_dppo.cz_dppo_version_2025", raise_if_not_found=False)
    if not ver:
        return
    codes = set(ver.line_def_ids.mapped("code"))
    LineDef = env["cssk.income.tax.line.def"]
    for row in NEW_ROWS:
        if row["code"] not in codes:
            LineDef.create(dict(row, version_id=ver.id))
