"""Write the phone numbers of the seeded tax offices in international form.

They were seeded in the national form ("02/68272111"). The data is
``noupdate``, so the existing records are rewritten here, each only while its
number is still the seeded one; a number someone changed is left alone.
"""

#: xmlid name -> (seeded national number, the same number in international form)
PHONES = {
    "sk_du_ba": ("02/68272111", "+421 2/682 721 11"),
    "sk_du_tt": ("033/5900111", "+421 33/590 01 11"),
    "sk_du_tn": ("032/6574111", "+421 32/657 41 11"),
    "sk_du_nr": ("037/6945100", "+421 37/694 51 00"),
    "sk_du_za": ("041/5004111", "+421 41/500 41 11"),
    "sk_du_bb": ("048/4393111", "+421 48/439 31 11"),
    "sk_du_po": ("051/7088283", "+421 51/708 82 83"),
    "sk_du_ke": ("055/7830111", "+421 55/783 01 11"),
    "sk_du_vds": ("02/57378111", "+421 2/573 781 11"),
}


def migrate(cr, version):
    if not version:
        return
    for xmlid, (old, new) in PHONES.items():
        cr.execute(
            """
            UPDATE res_partner p
               SET phone = %s
              FROM cssk_tax_authority t
              JOIN ir_model_data d
                ON d.model = 'cssk.tax.authority' AND d.res_id = t.id
             WHERE t.partner_id = p.id
               AND d.module = 'l10n_sk_statutory' AND d.name = %s
               AND p.phone = %s
            """,
            (new, xmlid, old),
        )
