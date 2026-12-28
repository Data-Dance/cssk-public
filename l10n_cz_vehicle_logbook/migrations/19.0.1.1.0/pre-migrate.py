# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The 2027 travel rates become module data.

One set of domestic rates per start date and one foreign rate per country and
start date are allowed. Where someone already entered a record for
1 January 2027, hand it to the module's record: the data file is noupdate, so
what was entered is kept, and the upgrade does not fail on a second record for
the same date. Records of the "not listed" row (no country) are matched too.
"""

import logging

_logger = logging.getLogger(__name__)

MODULE = "l10n_cz_vehicle_logbook"


def _adopt(cr, name, model, res_id):
    cr.execute(
        """
        INSERT INTO ir_model_data (module, name, model, res_id, noupdate)
        VALUES (%s, %s, %s, %s, true)
        """,
        (MODULE, name, model, res_id),
    )
    _logger.warning(
        "%s: a %s record entered for 1 January 2027 is kept as %s; check its "
        "amounts against vyhláška č. 301/2026 Sb. (domestic) or č. 283/2026 "
        "Sb. (foreign)", MODULE, model, name)


def migrate(cr, version):
    if not version:
        return
    cr.execute(
        """
        SELECT r.id FROM l10n_cz_travel_rate r
         WHERE r.date_from = '2027-01-01'
           AND NOT EXISTS (SELECT 1 FROM ir_model_data d
                            WHERE d.model = 'l10n.cz.travel.rate'
                              AND d.res_id = r.id)
        """
    )
    row = cr.fetchone()
    if row:
        _adopt(cr, "travel_rate_2027_01", "l10n.cz.travel.rate", row[0])
    cr.execute(
        """
        SELECT r.id, c.code FROM l10n_cz_travel_foreign_rate r
          LEFT JOIN res_country c ON c.id = r.country_id
         WHERE r.date_from = '2027-01-01'
           AND NOT EXISTS (SELECT 1 FROM ir_model_data d
                            WHERE d.model = 'l10n.cz.travel.foreign.rate'
                              AND d.res_id = r.id)
        """
    )
    for res_id, code in cr.fetchall():
        # The data file names the United Kingdom by its ISO code.
        suffix = (code or "other").lower()
        cr.execute(
            "SELECT 1 FROM ir_model_data WHERE module = %s AND name = %s",
            (MODULE, "foreign_rate_2027_" + suffix))
        if not cr.fetchone():
            _adopt(cr, "foreign_rate_2027_" + suffix,
                   "l10n.cz.travel.foreign.rate", res_id)
