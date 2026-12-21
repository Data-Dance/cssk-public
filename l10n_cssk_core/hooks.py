# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


def post_init_hook(env):
    """Leave the accounting date alone in books that already exist.

    ``cssk_accounting_date_from_supply`` is on for a new company. Installing
    the module also gives the default to every company already in the
    database, and one with posted customer invoices would start booking them
    by another rule in the middle of a year. Those choose the switch
    themselves, with a start date.
    """
    env["res.company"].sudo().with_context(active_test=False).search(
        [])._cssk_keep_accounting_date_of_existing_books()
