"""advance_invoice_paid_date now comes from the payment's date.

It used to be the day the transaction turned done: the day someone
registered or matched the payment, which can be days after the money
arrived. The field is stored, so recompute it on every advance. Tax
documents already raised keep the date they were given.
"""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    orders = env["sale.order"].search([("is_advance_invoice", "=", True)])
    env.add_to_compute(orders._fields["advance_invoice_paid_date"], orders)
    orders.flush_recordset(["advance_invoice_paid_date"])
