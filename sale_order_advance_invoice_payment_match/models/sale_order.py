import re

from odoo import api, models


def _digits_int(value):
    """The digits of ``value`` as an int (leading-zero tolerant compare),
    or None when there are none."""
    digits = re.sub(r"\D", "", value or "")
    return int(digits) if digits else None


class SaleOrder(models.Model):
    _inherit = "sale.order"

    @api.model
    def _cssk_open_advances_for_statement_line(self, st_line):
        """Advance invoices this statement line could pay: same company,
        not cancelled, with an unpaid remainder, matching partner when the
        line already carries one."""
        orders = self.search([
            ("is_advance_invoice", "=", True),
            ("company_id", "=", st_line.company_id.id),
            ("state", "!=", "cancel"),
        ]).filtered(
            lambda order: order.currency_id.compare_amounts(
                order.amount_total - order.amount_paid, 0.0
            )
            > 0
        )
        if st_line.partner_id:
            partner = st_line.partner_id.commercial_partner_id
            orders = orders.filtered(
                lambda order: order.partner_invoice_id.commercial_partner_id
                == partner
            )
        return orders

    @api.model
    def _cssk_find_advance_for_statement_line(self, st_line):
        """Match ``st_line`` to exactly one open advance.

        Returns ``(order, tier)`` or ``None``. Tiers, strongest first; the
        first one that finds anything decides:

        * ``"exact"`` — the full advance number is in the line,
        * ``"vs"`` — the line's structured variable symbol equals the
          advance's digits,
        * ``"quotation"`` — the line names the quotation the advance was
          issued from (customers pay "per offer S00203" as often as per
          advance number); several open advances of that quotation are
          narrowed to the one whose remainder equals the amount,
        * ``"digits"`` — a loose digit run equals the advance's digits,
        * ``"partner_amount"`` — the line already carries the customer, and
          exactly one of that customer's open advances has exactly this
          remainder, while no open receivable of the customer has it too
          (that would more likely be what the money pays).

        More than one hit in the decisive tier bails out: an advance number
        is only unique per issuer, never globally. The caller decides which
        tiers may apply a partial amount (see ``_cssk_try_match_advance``).
        """
        orders = self._cssk_open_advances_for_statement_line(st_line)
        if not orders:
            return None
        keys = st_line._cssk_advance_matching_keys()

        exact = orders.filtered(lambda o: (o.name or "").upper() in keys["exact"])
        if exact:
            return (exact, "exact") if len(exact) == 1 else None

        for tier in ("vs", "quotation", "digits"):
            if tier == "quotation":
                hits = orders.filtered(
                    lambda o: (o.advance_invoice_parent_order_id.name or "")
                    .upper() in keys["exact"]
                )
                if len(hits) > 1:
                    hits = hits.filtered(
                        lambda o: not o.currency_id.compare_amounts(
                            o.amount_total - o.amount_paid, st_line.amount
                        )
                    )
                    if not hits:
                        return None
            else:
                tier_ints = {
                    value
                    for value in map(_digits_int, keys[tier])
                    if value is not None
                }
                if not tier_ints:
                    continue
                hits = orders.filtered(
                    lambda o: _digits_int(o.name) in tier_ints
                )
            if hits:
                return (hits, tier) if len(hits) == 1 else None

        return self._cssk_find_advance_by_partner_amount(st_line, orders)

    @api.model
    def _cssk_find_advance_by_partner_amount(self, st_line, orders):
        """Last resort: the customer is known, the amount fits exactly one
        open advance, and the customer owes nothing else.

        Any open debit on a receivable account other than the advance
        clearing account bails out, whatever its amount: the money may pay
        that invoice, or several invoices adding up to it, and this pass
        runs before the reconciliation widget's invoice matching."""
        if not st_line.partner_id:
            return None
        hits = orders.filtered(
            lambda o: not o.currency_id.compare_amounts(
                o.amount_total - o.amount_paid, st_line.amount
            )
        )
        if len(hits) != 1:
            return None
        company = st_line.company_id
        partner = st_line.partner_id.commercial_partner_id
        owes_something = self.env["account.move.line"].search_count([
            ("company_id", "=", company.id),
            ("parent_state", "=", "posted"),
            ("account_id.account_type", "=", "asset_receivable"),
            ("account_id", "!=", company.advance_received_account_id.id),
            ("reconciled", "=", False),
            ("amount_residual", ">", 0),
            ("partner_id", "child_of", partner.id),
        ], limit=1)
        if owes_something:
            return None
        return hits, "partner_amount"
