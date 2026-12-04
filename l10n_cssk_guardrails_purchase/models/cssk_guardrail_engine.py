# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Vendor bills against their purchase order (the accountant's item 4:
"Po spárovaní PO a faktúry mi nedosiahne množstvo a čiastky na faktúru =
tovar nie je prijatý").

Both rules read the purchase order line a bill line came from
(``account.move.line.purchase_line_id``) and nothing else, so they judge
exactly the bills Odoo itself links to an order.
"""

from odoo import _, api, models
from odoo.tools import float_compare, float_is_zero


class CsskGuardrailEngine(models.AbstractModel):
    _inherit = "cssk.guardrail.engine"

    @api.model
    def _po_bill_lines(self, company, date_from, date_to, records):
        """``{bill: lines}`` of the period's vendor bills (drafts too for an
        explicit record) whose product lines come from a purchase order line
        and bill a non-zero quantity."""
        out = {}
        for move in self._period_moves(company, date_from, date_to,
                                       ("in_invoice",), records):
            lines = self._product_lines(move).filtered(
                lambda line: line.purchase_line_id and not float_is_zero(
                    line.quantity,
                    precision_rounding=line.product_uom_id.rounding or 0.01))
            if lines:
                out[move] = lines
        return out

    @api.model
    def _billed_up_to(self, pol, move):
        """What the purchase order line's bills up to and including ``move``
        bill, in the order line's unit, credit notes deducted: the way
        ``purchase.order.line._prepare_qty_invoiced`` counts, limited to the
        bills dated (then numbered) no later than this one. So a later bill
        that bills too much is reported on that bill, not on the earlier
        ones that were right when they were posted."""
        key = (move.date or move.create_date.date(), move.id)
        billed = 0.0
        for inv_line in pol.invoice_lines:
            other = inv_line.move_id
            if other.state == "cancel" \
                    or other.move_type not in ("in_invoice", "in_refund"):
                continue
            if (other.date or other.create_date.date(), other.id) > key:
                continue
            qty = inv_line.product_uom_id._compute_quantity(
                inv_line.quantity, pol.product_uom_id)
            billed += qty if other.move_type == "in_invoice" else -qty
        return billed

    # ------------------------------------------------------------------
    # BILL_QTY_NOT_RECEIVED
    # ------------------------------------------------------------------
    @api.model
    def _rule_bill_qty_not_received(self, company, date_from, date_to,
                                    records):
        """A bill line for goods whose purchase order line is billed for more
        than has been received.

        The quantity billed on the order line by this bill and the ones
        before it (``_billed_up_to``: Odoo's own ``qty_invoiced`` counting,
        converted to the order line's unit of measure, credit notes
        deducted) against ``qty_received`` (the validated receipts),
        compared at that unit's rounding. So a bill in boxes for an order in
        pieces is judged correctly, several partial bills are judged
        together, and the bill that goes over is the one reported.

        Goods only: the order lines whose received quantity comes from stock
        moves (``qty_received_method == 'stock_moves'``, every product of the
        type Goods). Services, and lines whose received quantity is entered
        by hand, are left alone. A product with the control policy "On
        ordered quantities" is judged as well: that policy is exactly how a
        bill for goods not yet received comes about.
        """
        out = []
        for move, lines in self._po_bill_lines(company, date_from, date_to,
                                               records).items():
            hits = []
            for line in lines:
                pol = line.purchase_line_id
                if pol.qty_received_method != "stock_moves":
                    continue
                rounding = pol.product_uom_id.rounding or 0.01
                billed = self._billed_up_to(pol, move)
                if float_compare(billed, pol.qty_received,
                                 precision_rounding=rounding) > 0:
                    hits.append((line, billed))
            if not hits:
                continue
            out.append({
                "record": move, "partner": move.commercial_partner_id or None,
                "date": move.date,
                "severity": "warning",
                "desc": _("Billed quantity not received"),
                "detail": _(
                    "More has been billed than received on the purchase "
                    "order:\n%s",
                    "\n".join(
                        _("• %(line)s (%(order)s): billed %(billed)s "
                          "%(uom)s, received %(received)s %(uom)s",
                          line=self._line_label(line),
                          order=line.purchase_line_id.order_id.name,
                          billed=billed,
                          received=line.purchase_line_id.qty_received,
                          uom=line.purchase_line_id.product_uom_id.name)
                        for line, billed in hits)),
                "facts": tuple(sorted(
                    (line.id, line.purchase_line_id.id, billed,
                     line.purchase_line_id.qty_received)
                    for line, billed in hits)),
            })
        return out

    # ------------------------------------------------------------------
    # BILL_PRICE_NOT_PO
    # ------------------------------------------------------------------
    @api.model
    def _rule_bill_price_not_po(self, company, date_from, date_to, records):
        """A bill line whose net unit price differs from its purchase order
        line's by more than the bill currency's rounding.

        Both prices are taken after discount, and the order's price is
        converted to the bill line's unit of measure
        (``uom.uom._compute_price``), so a bill in boxes for an order in
        pieces compares like with like. A bill in another currency than the
        order is left alone: the rate of the bill date legitimately moves
        the price.
        """
        out = []
        for move, lines in self._po_bill_lines(company, date_from, date_to,
                                               records).items():
            hits = []
            for line in lines:
                pol = line.purchase_line_id
                if pol.currency_id != line.currency_id:
                    continue
                po_price = pol.product_uom_id._compute_price(
                    pol.price_unit, line.product_uom_id) * (
                        1 - (pol.discount or 0.0) / 100.0)
                bill_price = line.price_unit * (
                    1 - (line.discount or 0.0) / 100.0)
                if line.currency_id.compare_amounts(po_price, bill_price):
                    hits.append((line, po_price, bill_price))
            if not hits:
                continue
            out.append({
                "record": move, "partner": move.commercial_partner_id or None,
                "date": move.date,
                "severity": "warning",
                "desc": _("Billed price differs from the purchase order"),
                "detail": _(
                    "The unit price on the bill is not the one on the "
                    "purchase order:\n%s",
                    "\n".join(
                        _("• %(line)s (%(order)s): billed %(billed)s, "
                          "ordered %(ordered)s",
                          line=self._line_label(line),
                          order=line.purchase_line_id.order_id.name,
                          billed=line.currency_id.round(bill),
                          ordered=line.currency_id.round(po))
                        for line, po, bill in hits)),
                "facts": tuple(sorted(
                    (line.id, line.currency_id.round(po),
                     line.currency_id.round(bill)) for line, po, bill in hits)),
            })
        return out
