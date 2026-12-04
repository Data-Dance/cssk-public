# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Carry r26/r27 onto the § 25a bad-debt taxes' refund legs.

Stock ``l10n_sk`` tags the ``vy_bad_debt_*`` taxes (§ 25a oprava základu dane
pri nevymožiteľnej pohľadávke) on the invoice legs only — base → r26, tax →
r27 — so the relief, issued as a dobropis (``out_refund``), carried the amount
on an untagged refund leg and reached no row of the DP DPH. The leg-tagging
step runs at chart load for new companies; an existing company gets it here,
with the lines already posted backfilled from the legs. Idempotent: a leg that
already carries the tag, or an upstream fix that tagged it, is a no-op.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    companies = env["res.company"].search([("chart_template", "=", "sk")])
    backfilled = env["account.chart.template"]._cssk_sk_tag_bad_debt_refund_legs(
        companies)
    _logger.info(
        "l10n_sk_vat_return 19.0.1.22.0: § 25a bad-debt refund legs tagged "
        "r26/r27 for %s company/companies, %s posted line(s) backfilled",
        len(companies), backfilled)
