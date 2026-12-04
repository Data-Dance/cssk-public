# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class AccountJournal(models.Model):
    _inherit = "account.journal"

    def _fill_sale_purchase_dashboard_data(self, dashboard_data):
        """Add the number of bills still to check to a purchase journal's card."""
        res = super()._fill_sale_purchase_dashboard_data(dashboard_data)
        purchase_journals = self.filtered(lambda j: j.type == "purchase")
        if not purchase_journals:
            return res
        counts = dict(
            self.env["account.move"]._read_group(
                [
                    ("journal_id", "in", purchase_journals.ids),
                    ("incoming_to_check", "=", True),
                ],
                ["journal_id"],
                ["__count"],
            )
        )
        for journal in purchase_journals:
            dashboard_data[journal.id]["number_incoming_to_check"] = counts.get(
                journal, 0
            )
        return res
