# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import _, models
from odoo.exceptions import UserError


class HrExpenseSheet(models.Model):
    """Odoo 18 only: the advance and the settlement of a travel order are
    expense reports, and a report has buttons of its own."""
    _inherit = "hr.expense.sheet"

    def _check_can_reset_approval(self):
        # Odoo 18 lets an employee reset their own report whatever its
        # state. The report of a travel order was approved with the order:
        # reset, its amounts could be changed and sent to a manager again
        # outside the order. (On 19.0 an employee resets a draft or a
        # submitted expense only.)
        if not self.env.su and not self.env.user.has_group(
                "hr_expense.group_hr_expense_user"):
            linked = self.filtered(
                lambda s: s.expense_line_ids.l10n_cz_travel_order_id)
            if linked:
                raise UserError(_(
                    "%(reports)s belong to a travel order; only an expense "
                    "officer can reset them.",
                    reports=", ".join(linked.mapped("name")),
                ))
        return super()._check_can_reset_approval()
