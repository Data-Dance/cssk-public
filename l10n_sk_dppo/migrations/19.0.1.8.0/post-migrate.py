"""Rename the form version to the official title, in the national language.

The record is noupdate, so the new name in the data file does not reach an
installed database. Only a name nobody has edited is changed: the new one
follows the other vintages' DPPO <year>, with the vzor's opatrenie number.
"""

OLD = 'DPPO MF/014309/2026-721 (published form)'
NEW = 'DPPO 2026 (vzor MF/014309/2026-721)'


def migrate(cr, version):
    if not version:
        return
    cr.execute(
        """
        UPDATE cssk_income_tax_version t
           SET name = %s
          FROM ir_model_data d
         WHERE d.module = %s AND d.name = %s AND d.model = %s
           AND d.res_id = t.id AND t.name = %s
        """,
        (NEW, 'l10n_sk_dppo', 'dppo_version_2026', 'cssk.income.tax.version', OLD),
    )
