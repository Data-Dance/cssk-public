# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The 2027 meal limit and garnishment amounts become module data.

A parameter holds one value per date, and the annual guard told users to enter
a missing 2027 value by hand. Where one was entered for 1 January 2027, hand it
to the module's record, so that the data file updates it to the statutory
figure instead of failing on a second value for the same date.
"""

import logging

_logger = logging.getLogger(__name__)

MODULE = "l10n_cz_hr_payroll_oca"
PARAMETERS = (
    "rule_parameter_meal_exempt",
    "rule_parameter_garnish_subsistence",
    "rule_parameter_garnish_normative_rent",
    "rule_parameter_garnish_energy",
    "rule_parameter_garnish_base_pct",
    "rule_parameter_garnish_unlimited_limit",
)


def migrate(cr, version):
    if not version:
        return
    for name in PARAMETERS:
        cr.execute(
            """
            SELECT v.id, v.parameter_value
              FROM hr_rule_parameter_value v
              JOIN ir_model_data p
                ON p.model = 'hr.rule.parameter'
               AND p.res_id = v.rule_parameter_id
               AND p.module = %s
               AND p.name = %s
             WHERE v.date_from = '2027-01-01'
               AND NOT EXISTS (
                   SELECT 1 FROM ir_model_data d
                    WHERE d.model = 'hr.rule.parameter.value'
                      AND d.res_id = v.id)
             ORDER BY v.id
             LIMIT 1
            """,
            (MODULE, name),
        )
        row = cr.fetchone()
        if row:
            cr.execute(
                """
                INSERT INTO ir_model_data (module, name, model, res_id, noupdate)
                VALUES (%s, %s, 'hr.rule.parameter.value', %s, false)
                """,
                (MODULE, name + "_2027", row[0]),
            )
            _logger.info(
                "%s: the 2027 value %s entered by hand becomes %s_2027 and "
                "takes the statutory figure", MODULE, row[1], name)
