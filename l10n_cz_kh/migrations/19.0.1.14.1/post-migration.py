# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Recompute the section of lines that report triangular trade only.

The section is stored, so a line posted under a 0 % triangular-trade tax
before this version keeps the A.2 it was given. Only lines tagged for ř. 30 or
ř. 31 can change; a statement already populated is not touched (recompute it,
if it is not yet filed).
"""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    cz = env.ref("base.cz", raise_if_not_found=False)
    if not cz:
        return
    tags = env["account.account.tag"].search([
        ("name", "in", ("VAT 30", "VAT 31")), ("applicability", "=", "taxes"),
        ("country_id", "=", cz.id)])
    if not tags:
        return
    lines = env["account.move.line"].search([
        ("tax_tag_ids", "in", tags.ids), ("cssk_control_section_code", "!=", False)])
    if lines:
        env.add_to_compute(lines._fields["cssk_control_section_code"], lines)
        lines.flush_recordset()
