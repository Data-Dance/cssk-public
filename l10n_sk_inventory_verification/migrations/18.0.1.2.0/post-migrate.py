# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Recompute the skutočný stav and the rozdiel of the súpisy that exist.

Up to 18.0.1.0.0 one method computed all three amounts of a súpis, and a
fyzická inventúra saved with a typed účtovný stav and its items in one go
was left with an empty skutočný stav and rozdiel. The amounts are computed
by three methods now, but a stored value is not recomputed by an upgrade,
so the súpisy written before it would keep the empty ones. The účtovný
stav is not touched: on a fyzická inventúra it is what the accountant typed.
"""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    Sheet = env["l10n.sk.inventurny.supis"]
    sheets = Sheet.with_context(active_test=False).search([])
    if not sheets:
        return
    for name in ("actual_amount", "difference"):
        env.add_to_compute(Sheet._fields[name], sheets)
    sheets.flush_recordset(["actual_amount", "difference"])
