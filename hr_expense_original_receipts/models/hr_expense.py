# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from datetime import date

from odoo import models


class HrExpense(models.Model):
    _inherit = "hr.expense"

    def _original_receipts_sorted(self):
        """The order of the receipts' PDF, and of the list that goes with it."""
        return self.sorted(lambda e: (e.date or date.max, e.id))
