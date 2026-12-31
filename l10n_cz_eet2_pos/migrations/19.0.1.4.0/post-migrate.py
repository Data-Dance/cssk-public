# -*- coding: utf-8 -*-
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Customer-account payment methods stop being contact payments.

    The flag defaulted to True on every method, the journal-less "customer
    account" (pay later) ones included, so an order put on account was
    registered as a received sale and its later settlement in cash netted to
    zero. New methods of that kind now start unflagged; this brings the
    existing ones in line. The old value was the default on every method, so
    it cannot be told from a deliberate choice and is not preserved; the
    methods changed are named in the log, and the box can be ticked again on
    one where it really is wanted.

    A method with a payment terminal keeps the flag even without a journal:
    the card is charged at the till, which is a contact payment whatever the
    method books to.
    """
    if not version:
        return
    cr.execute("""
        UPDATE pos_payment_method
           SET l10n_cz_eet2_contact_payment = false
         WHERE journal_id IS NULL
           AND COALESCE(use_payment_terminal, '') = ''
           AND l10n_cz_eet2_contact_payment
     RETURNING id
    """)
    ids = [row[0] for row in cr.fetchall()]
    if ids:
        _logger.info(
            "l10n_cz_eet2_pos: %d customer-account payment method(s) no longer "
            "flagged as EET 2.0 contact payments: %s", len(ids), ids)
