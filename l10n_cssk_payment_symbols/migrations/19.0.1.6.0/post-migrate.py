# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

"""Recompute the vendor-bill variable symbol under the 19.0.1.6.0 rule.

Changing a compute's dependencies does not recompute a stored field on
upgrade, so bills keep the digits-of-``ref`` value until someone edits
them. This brings them over — but only where the stored value is still
exactly what the old rule produced. Anything else was typed by a user and
is left alone.

Unsent outgoing payments carry a copy taken when they were registered, and
are brought over under the same test. Payments already sent to the bank,
or paid, keep the value they were submitted with: a payment in an
Enterprise batch past draft, or in an OCA payment order whose file has
been generated or uploaded, counts as sent.

Each UPDATE re-checks the value it read, so a write landing between the
read and the update is kept rather than overwritten. The check treats NULL
and '' alike: the old rule stored '' for a ref with no digits at all, and
a NULL-only comparison skipped exactly those bills.

Written through SQL: the field is plain digits (valid by construction), no
stored field depends on a bill's symbol, and a posted move in a locked or
hashed period would refuse an ORM write for a field that is neither.
"""

import logging

from odoo import SUPERUSER_ID, api

from odoo.addons.l10n_cssk_payment_symbols.models.account_move import (
    _symbol_digits,
)

_logger = logging.getLogger(__name__)

BILL_TYPES = ("in_invoice", "in_refund", "in_receipt")


def _old_bill_symbol(move):
    """The pre-19.0.1.6.0 rule, restated so the migration can recognise
    values it produced."""
    return (_symbol_digits(move.ref) if move.ref else False) or False


def _unanimous(values):
    """The one value every source agrees on — how the payment register
    wizard carries a symbol over (``_l10n_cssk_symbol_vals``)."""
    values = set(values)
    return values.pop() if len(values) == 1 else False


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    Move = env["account.move"].with_context(active_test=False)

    bills = Move.search([("move_type", "in", BILL_TYPES)])
    old_by_bill, new_by_bill = {}, {}
    changed = 0
    for bill in bills:
        old = _old_bill_symbol(bill)
        new = bill._l10n_cssk_default_variable_symbol() or False
        old_by_bill[bill.id], new_by_bill[bill.id] = old, new
        current = bill.l10n_cssk_variable_symbol or False
        if current == old and new != current:
            cr.execute(
                "UPDATE account_move SET l10n_cssk_variable_symbol = %s "
                "WHERE id = %s "
                "AND COALESCE(l10n_cssk_variable_symbol, '') = %s",
                (new or None, bill.id, current or ""),
            )
            changed += cr.rowcount
    Move.invalidate_model(["l10n_cssk_variable_symbol"])
    _logger.info(
        "l10n_cssk_payment_symbols: variable symbol recomputed on %s of %s "
        "vendor documents",
        changed, len(bills),
    )

    Payment = env["account.payment"]
    domain = [
        ("payment_type", "=", "outbound"),
        ("state", "in", ("draft", "in_process")),
    ]
    if "batch_payment_id" in Payment._fields:
        # account_batch_payment (Enterprise): a batch past draft has been
        # exported or sent — its payments are what the bank received.
        domain += [
            "|",
            ("batch_payment_id", "=", False),
            ("batch_payment_id.state", "=", "draft"),
        ]
    if "payment_order_id" in Payment._fields:
        # account_payment_order (OCA): its payments exist from the moment the
        # order is confirmed; once the file is generated or uploaded they are
        # what the bank received.
        domain += [
            "|",
            ("payment_order_id", "=", False),
            ("payment_order_id.state", "in", ("draft", "open")),
        ]
    changed = 0
    payments = Payment.search(domain)
    for payment in payments:
        sources = payment.invoice_ids.filtered(
            lambda m: m.move_type in BILL_TYPES
        )
        if not sources:
            continue
        old = _unanimous(old_by_bill.get(m.id, False) for m in sources)
        new = _unanimous(new_by_bill.get(m.id, False) for m in sources)
        current = payment.l10n_cssk_variable_symbol or False
        if current == old and new != current:
            cr.execute(
                "UPDATE account_payment SET l10n_cssk_variable_symbol = %s "
                "WHERE id = %s "
                "AND COALESCE(l10n_cssk_variable_symbol, '') = %s",
                (new or None, payment.id, current or ""),
            )
            changed += cr.rowcount
    Payment.invalidate_model(["l10n_cssk_variable_symbol"])
    _logger.info(
        "l10n_cssk_payment_symbols: variable symbol recomputed on %s of %s "
        "unsent outgoing payments",
        changed, len(payments),
    )
