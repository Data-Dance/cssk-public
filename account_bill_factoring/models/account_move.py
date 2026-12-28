# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""A factored vendor bill: booked on the supplier, paid to the factor.

When a supplier assigns a receivable, the debtor is discharged only by paying
the assignee once the assignment has been notified
(SK: § 526 ods. 1 Občianskeho zákonníka; CZ: the občanský zákoník rules on
postoupení pohledávky).
Nothing else changes: the supply, and so the VAT and the payable, stay the
supplier's. The bill therefore keeps the supplier as its partner, and only
the account the money goes to is taken from the factoring company, through
``bank_partner_id``, which core already uses to offer and pick that account.
"""

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

#: Bills paid out to the supplier. A credit note is paid to us, so there is
#: nothing to redirect on it.
FACTORABLE_TYPES = ("in_invoice", "in_receipt")


class AccountMove(models.Model):
    _inherit = "account.move"

    is_factored = fields.Boolean(
        string="Factored",
        compute="_compute_is_factored",
        store=True,
        readonly=False,
        tracking=True,
        help="The supplier assigned this bill to a factoring company: it is "
        "paid into the factoring company's account. The bill, its VAT and the "
        "payable stay the supplier's.",
    )
    factoring_partner_id = fields.Many2one(
        "res.partner",
        string="Factoring Company",
        compute="_compute_factoring_partner_id",
        store=True,
        readonly=False,
        tracking=True,
        index="btree_not_null",
        ondelete="restrict",
        domain="[('is_factoring_company', '=', True)]",
        help="The company this bill is paid to instead of the supplier.",
    )
    partner_bank_owner_id = fields.Many2one(
        related="partner_bank_id.partner_id.commercial_partner_id",
        string="Account Holder",
    )
    factoring_foreign_account = fields.Boolean(
        compute="_compute_factoring_foreign_account",
        help="The recipient account belongs neither to the supplier nor to "
        "the bill's factoring company.",
    )

    @api.depends("partner_id", "move_type")
    def _compute_is_factored(self):
        # The supplier's default is taken when the supplier is chosen, and
        # only then: neither a later change of the default nor a date edited
        # afterwards may undo a choice made on the bill. A bill without a
        # date yet is judged by today.
        today = fields.Date.context_today(self)
        for move in self:
            move.is_factored = bool(
                move.move_type in FACTORABLE_TYPES
                and move.partner_id
                and move.partner_id._factoring_partner_on(move.invoice_date or today)
            )

    @api.depends("is_factored", "partner_id")
    def _compute_factoring_partner_id(self):
        for move in self:
            if not move.is_factored:
                move.factoring_partner_id = False
                continue
            default = move.partner_id.commercial_partner_id.factoring_partner_id
            move.factoring_partner_id = (
                default.commercial_partner_id or move.factoring_partner_id
            )

    @api.depends(
        "commercial_partner_id", "company_id", "move_type",
        "is_factored", "factoring_partner_id",
    )
    def _compute_bank_partner_id(self):
        super()._compute_bank_partner_id()
        for move in self:
            if move._is_paid_to_factor():
                move.bank_partner_id = move.factoring_partner_id.commercial_partner_id

    @api.depends(
        "partner_bank_id", "commercial_partner_id", "move_type",
        "is_factored", "factoring_partner_id",
    )
    def _compute_factoring_foreign_account(self):
        for move in self:
            owner = move.partner_bank_id.partner_id.commercial_partner_id
            move.factoring_foreign_account = bool(
                move.move_type in FACTORABLE_TYPES
                and owner
                and owner != move.commercial_partner_id
                and owner != move.factoring_partner_id.commercial_partner_id
            )

    def write(self, vals):
        """Factoring is fixed once a bill is confirmed: switching it off
        would hand the payment back to the supplier without any check."""
        if {"is_factored", "factoring_partner_id"} & vals.keys():
            for move in self:
                if move.state != "posted" or move.move_type not in FACTORABLE_TYPES:
                    continue
                changed = (
                    "is_factored" in vals and bool(vals["is_factored"]) != move.is_factored
                ) or (
                    "factoring_partner_id" in vals
                    and (vals["factoring_partner_id"] or False) != move.factoring_partner_id.id
                )
                if changed:
                    raise UserError(
                        _("%(bill)s is confirmed. Reset it to draft to change "
                          "its factoring.", bill=move.display_name)
                    )
        return super().write(vals)

    def _is_paid_to_factor(self):
        self.ensure_one()
        return bool(
            self.is_factored
            and self.factoring_partner_id
            and self.move_type in FACTORABLE_TYPES
        )

    @api.constrains("state", "is_factored", "factoring_partner_id", "partner_bank_id")
    def _check_factoring_bank(self):
        """A confirmed factored bill names an account of its factoring company.

        Without one the bill would be paid to the supplier, who is no longer
        entitled to the money once the assignment was notified.
        """
        for move in self:
            if move.state != "posted" or not move.is_factored:
                continue
            if move.move_type not in FACTORABLE_TYPES:
                continue
            factor = move.factoring_partner_id.commercial_partner_id
            if not factor:
                raise ValidationError(
                    _("%(bill)s is marked as factored but has no factoring "
                      "company.", bill=move.display_name)
                )
            if move.partner_bank_id.partner_id.commercial_partner_id != factor:
                raise ValidationError(
                    _("%(bill)s is factored to %(factor)s, so it must be paid "
                      "into an account of %(factor)s. Choose one as the "
                      "recipient bank, or add it to %(factor)s first.",
                      bill=move.display_name, factor=factor.display_name)
                )
