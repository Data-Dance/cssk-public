"""Rename the form version to the official title, in the national language.

The record is noupdate, so the new name in the data file does not reach an
installed database. Only a name nobody has edited is changed: the new one
follows the title of HLASENIEv23, Hlásenie o vyúčtovaní dane a o úhrne
príjmov zo závislej činnosti.
"""

OLD = 'Annual tax reconciliation statement 2023+'
NEW = 'Hlásenie o vyúčtovaní dane a o úhrne príjmov (vzor od 2023)'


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
        (NEW, 'l10n_sk_hr_payroll_annual_tax_report', 'hlasenie_version_2023', 'cssk.payroll.declaration.version', OLD),
    )
