"""Rename the form version to the official title, in the national language.

The record is noupdate, so the new name in the data file does not reach an
installed database. Only a name nobody has edited is changed: the new one
follows the title of PREHLADv26, Prehľad o zrazených a odvedených
preddavkoch na daň.
"""

OLD = 'Monthly tax overview 2026'
NEW = 'Prehľad o zrazených a odvedených preddavkoch (vzor 2026)'


def migrate(cr, version):
    if not version:
        return
    cr.execute(
        """
        UPDATE cssk_payroll_declaration_version t
           SET name = %s
          FROM ir_model_data d
         WHERE d.module = %s AND d.name = %s AND d.model = %s
           AND d.res_id = t.id AND t.name = %s
        """,
        (NEW, 'l10n_sk_hr_payroll_monthly_tax_overview', 'prehlad_version_2026', 'cssk.payroll.declaration.version', OLD),
    )
