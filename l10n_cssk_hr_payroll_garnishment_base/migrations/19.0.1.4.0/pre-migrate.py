# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The Czech amounts of 1 January 2027 become module data.

One rate record per country and date is allowed, and the register told users
to add the record for a new year themselves. Where a Czech record for
1 January 2027 exists, hand it to the module's ``rate_cz_2027`` so that the
data file updates it to the statutory figures instead of failing.
"""

import logging

_logger = logging.getLogger(__name__)

MODULE = "l10n_cssk_hr_payroll_garnishment_base"


def migrate(cr, version):
    if not version:
        return
    cr.execute(
        """
        SELECT r.id, r.cz_base_pct, r.cz_unlimited_limit
          FROM hr_wage_garnishment_rate r
          JOIN res_country c ON c.id = r.country_id AND c.code = 'CZ'
         WHERE r.date_from = '2027-01-01'
           AND NOT EXISTS (
               SELECT 1 FROM ir_model_data d
                WHERE d.model = 'hr.wage.garnishment.rate' AND d.res_id = r.id)
        """
    )
    row = cr.fetchone()
    if row:
        cr.execute(
            """
            INSERT INTO ir_model_data (module, name, model, res_id, noupdate)
            VALUES (%s, 'rate_cz_2027', 'hr.wage.garnishment.rate', %s, false)
            """,
            (MODULE, row[0]),
        )
        _logger.info(
            "%s: the Czech rate record of 1 January 2027 entered by hand "
            "(%s %%, limit %s) becomes rate_cz_2027 and takes the figures of "
            "NV 297/2026 Sb.", MODULE, row[1], row[2])
