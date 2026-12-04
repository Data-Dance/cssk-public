# -*- coding: utf-8 -*-
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Fill the new "Issued for" field on the certificates already stored.

    It is read from the certificate itself whenever a file is saved; the ones
    uploaded before the field existed are read once here. A certificate that
    no longer opens (lost attachment, changed password) is skipped: it would
    fail at the next send anyway and says so there.
    """
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    Certificate = env["l10n.cz.eet2.certificate"].with_context(active_test=False)
    for cert in Certificate.search([]):
        try:
            with cr.savepoint():
                cert._load_metadata()
        except Exception as exc:  # noqa: BLE001 - one bad file must not stop the upgrade
            _logger.warning(
                "l10n_cz_eet2: certificate %s could not be read, 'Issued for' "
                "left empty: %s", cert.id, exc)
