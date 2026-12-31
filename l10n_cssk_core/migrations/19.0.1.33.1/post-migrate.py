"""Make the address book entry of every tax office a company.

The offices were created with the partner's default, an individual. New ones
are created as companies; the ones already there are set here. A tax office
is never a person, so this does not ask whether someone changed the entry.
"""


def migrate(cr, version):
    if not version:
        return
    cr.execute(
        """
        UPDATE res_partner p
           SET is_company = TRUE
          FROM cssk_tax_authority t
         WHERE t.partner_id = p.id
           AND p.is_company IS NOT TRUE
        """
    )
