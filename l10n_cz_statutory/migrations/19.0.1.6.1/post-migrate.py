"""Write the phone number of the seeded tax offices in international form.

The regional offices were seeded with the tax administration's information
line in the national form ("225 092 392"). They are created by the install
hook, which leaves existing offices alone, so they are rewritten here, each
only while its number is still the seeded one.
"""

OLD = "225 092 392"
NEW = "+420 225 092 392"


def migrate(cr, version):
    if not version:
        return
    cr.execute(
        """
        UPDATE res_partner p
           SET phone = %s
          FROM cssk_tax_authority t
         WHERE t.partner_id = p.id
           AND t.country_code = 'CZ'
           AND p.phone = %s
        """,
        (NEW, OLD),
    )
