"""The kinds of the Slovak VAT return agree with "priznanie" (neuter).

The tlačivo DPHv25 reads "Druh priznania: riadne / opravné / dodatočné", and
so do the DPH vzory before it (dph2012 to dph2025: rdp / odp / ddp, "riadne,
opravné, dodatočné daňové priznanie"); the types said Riadny / Opravný /
Dodatočný, the gender of a výkaz.

The types hang off their version as inline rows (statement_type_ids), so a
re-load would append duplicates instead of renaming. They are renamed in
place, by the code within each version this module ships (by its xmlid),
and only where the name is still the one this module wrote: codes and XML
values do not change, and a version or type made by hand is not touched.
"""

RENAMES = (
    ("rdp", "Riadny", "Riadne"),
    ("odp", "Opravný", "Opravné"),
    ("ddp", "Dodatočný", "Dodatočné"),
)


def migrate(cr, version):
    if not version:
        return
    for code, old, new in RENAMES:
        cr.execute(
            """
            UPDATE cssk_vat_return_type t
               SET name = %s
              FROM ir_model_data d
             WHERE d.module = 'l10n_sk_vat_return'
               AND d.model = 'cssk.vat.return.version'
               AND d.res_id = t.version_id
               AND t.code = %s AND t.name = %s
            """,
            (new, code, old),
        )
