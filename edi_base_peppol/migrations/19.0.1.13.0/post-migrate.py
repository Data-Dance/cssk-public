"""Name the supplier on received messages that have their bill.

Until 1.13.0 only an exact match of the Peppol endpoint filled the partner in,
so the message stayed without one although its bill had found the supplier.
"""


def migrate(cr, version):
    if not version:
        return
    cr.execute("""
        UPDATE edi_message m
           SET partner_id = b.partner_id
          FROM account_move b
         WHERE b.id = m.peppol_move_id
           AND m.direction = 'in'
           AND m.partner_id IS NULL
           AND b.move_type IN ('in_invoice', 'in_refund')
           AND b.partner_id IS NOT NULL
    """)
