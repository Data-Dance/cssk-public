# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The Intra-Community fiscal position, for Czech companies that exist.

18.0's ``l10n_cz`` has none, so sales to and bills from VAT-registered EU
businesses were taxed as domestic. See
``res_company._cz_ensure_intra_community_position``. A company with such a
position made by hand keeps it.

Nothing posted is touched, and neither are partners or open documents: a
document takes the position when its partner is picked again, or with
"Update Taxes and Accounts" on a draft.
"""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env["res.company"].search(
        [("chart_template", "=", "cz")])._cz_ensure_intra_community_position()
