"""Rename the form version to the official title, in the national language.

The record is noupdate, so the new name in the data file does not reach an
installed database. Only a name nobody has edited is changed: the new one
follows the title of tiskopis 25 5460, Vyúčtování daně z příjmů fyzických
osob ze závislé činnosti.
"""

OLD = 'Annual Tax Settlement Statement (DPZVD6)'
NEW = 'Vyúčtování daně z příjmů ze závislé činnosti (DPZVD6)'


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
        (NEW, 'l10n_cz_hr_payroll_annual_tax_settlement', 'vyuctovani_version_dpzvd6', 'cssk.payroll.declaration.version', OLD),
    )
