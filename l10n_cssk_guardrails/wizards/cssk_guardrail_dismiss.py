# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import fields, models


class CsskGuardrailDismiss(models.TransientModel):
    _name = "cssk.guardrail.dismiss"
    _description = "Dismiss statutory check findings"

    finding_ids = fields.Many2many("cssk.guardrail.finding", required=True)
    reason = fields.Text(
        required=True,
        help="Why the finding is acceptable. It is kept on the finding, with "
        "your name and the date, and the finding re-opens if the data it "
        "judged changes.")

    def action_dismiss(self):
        self.finding_ids._dismiss(self.reason)
        return {"type": "ir.actions.act_window_close"}
