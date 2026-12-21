# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Existing books keep the invoice date as their accounting date.

``cssk_accounting_date_from_supply`` defaults to on. Left to the ORM, the new
column would be filled with that default for every company, and one in the
middle of a year would start booking its invoices by another rule. The column
is therefore created here, off for each company that already has a posted
customer invoice or credit note.
"""


def migrate(cr, version):
    if not version:
        return
    cr.execute(
        """
        ALTER TABLE res_company
        ADD COLUMN IF NOT EXISTS cssk_accounting_date_from_supply boolean
        """
    )
    cr.execute(
        """
        UPDATE res_company c
           SET cssk_accounting_date_from_supply = NOT EXISTS (
                   SELECT 1 FROM account_move m
                    WHERE m.company_id = c.id
                      AND m.state = 'posted'
                      AND m.move_type IN ('out_invoice', 'out_refund'))
         WHERE c.cssk_accounting_date_from_supply IS NULL
        """
    )
