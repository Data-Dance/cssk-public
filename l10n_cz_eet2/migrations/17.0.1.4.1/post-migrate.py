# -*- coding: utf-8 -*-
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Stop the verification-mode messages that earlier versions kept retrying.

    A verification message records no sale, so nothing is owed when it cannot
    be delivered; up to 17.0.1.4.0 the scheduled job nevertheless repeated it
    like a sale, for as long as the gateway refused the connection. They end
    in ``error`` with their last reason, as a new failed test now does.
    """
    if not version:
        return
    cr.execute("""
        UPDATE l10n_cz_eet2_transaction
           SET state = 'error', next_attempt = NULL
         WHERE overeni
           AND state IN ('to_send', 'sending', 'retry', 'error')
    """)
    if cr.rowcount:
        _logger.info("l10n_cz_eet2: %s verification-mode message(s) no longer "
                     "retried", cr.rowcount)
