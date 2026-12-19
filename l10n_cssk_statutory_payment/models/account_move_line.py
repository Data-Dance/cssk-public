# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models

PERIOD_KINDS = [("month", "Month"), ("quarter", "Quarter"), ("year", "Year")]


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    cssk_payment_type_id = fields.Many2one(
        "cssk.statutory.payment.type", string="Statutory payment type",
        index="btree_not_null", copy=False, readonly=True,
    )
    cssk_payment_period = fields.Date(
        string="Statutory period", copy=False, readonly=True,
        help="First day of the month, quarter or year the payment belongs to.",
    )
    cssk_payment_period_kind = fields.Selection(
        PERIOD_KINDS, string="Statutory period kind", copy=False, readonly=True,
    )
