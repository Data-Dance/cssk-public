# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Split účet 374 (pohľadávky z nájmu) by maturity on the Súvaha.

All of 374 went to B.II.7 (r051, long-term). The chart types 374000 as a
current asset, and the Súvaha lists 374 under both r051 and r065, so 374000
now goes to B.III.9 (r065, short-term) and an analytic 374100 to r051 — the
same split 378 already had with 378100. The data file is ``noupdate``, so an
existing database keeps the old rows unless they are written here.

Only a row still carrying the formula we shipped is touched: one somebody has
since edited is left alone. A statement already computed keeps its stored
lines until it is recomputed.
"""

import logging

_logger = logging.getLogger(__name__)

ROWS = {
    # code: (formula shipped before, formula now)
    "s051": ("374000,378100", "374100,378100"),
    "s065": ("335000,378000,371000,375000",
             "335000,378000,371000,375000,374000"),
}


def migrate(cr, version):
    if not version:
        return
    cr.execute("""
        SELECT res_id FROM ir_model_data
         WHERE module = 'l10n_sk_fs' AND name = 'uzpod_v14'
           AND model = 'cssk.fs.statement.version'
    """)
    row = cr.fetchone()
    if not row:
        return
    for code, (old, new) in ROWS.items():
        cr.execute("""
            UPDATE cssk_fs_statement_line_def
               SET account_formula = %s
             WHERE version_id = %s AND code = %s AND account_formula = %s
        """, [new, row[0], code, old])
        if cr.rowcount:
            _logger.info(
                "l10n_sk_fs 19.0.1.9.0: UZPODv14 row %s now reads %s", code, new)
