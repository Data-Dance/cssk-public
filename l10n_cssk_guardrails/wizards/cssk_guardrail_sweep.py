# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from ..models.cssk_guardrail_rule import CATEGORIES


def _last_month(today):
    first = today.replace(day=1) - relativedelta(months=1)
    return first, today.replace(day=1) - relativedelta(days=1)


class CsskGuardrailSweep(models.TransientModel):
    _name = "cssk.guardrail.sweep"
    _description = "Run the statutory checks over a period"

    company_id = fields.Many2one(
        "res.company", required=True, default=lambda s: s.env.company)
    date_from = fields.Date(
        required=True,
        default=lambda s: _last_month(fields.Date.context_today(s))[0])
    date_to = fields.Date(
        required=True,
        default=lambda s: _last_month(fields.Date.context_today(s))[1])
    rule_ids = fields.Many2many(
        "cssk.guardrail.rule", string="Rules",
        help="Empty: every rule switched on for the company.")
    category = fields.Selection(
        CATEGORIES, string="Only",
        help="Run only the VAT checks, or only the accounting checks. "
        "Empty: both. Ignored when rules are picked.")

    @api.constrains("date_from", "date_to")
    def _check_dates(self):
        for sweep in self:
            if sweep.date_from > sweep.date_to:
                raise UserError(_("The period ends before it starts."))

    def action_run(self):
        self.ensure_one()
        rules = self.rule_ids or None
        if rules is None and self.category:
            rules = self.env["cssk.guardrail.rule"].search(
                [("category", "=", self.category)])
        engine = self.env["cssk.guardrail.engine"].with_company(self.company_id)
        engine.run_sweep(self.company_id, self.date_from, self.date_to, rules)
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "l10n_cssk_guardrails.action_cssk_guardrail_finding")
        action["context"] = {
            "search_default_open": 1,
            "search_default_group_rule": 1,
        }
        action["domain"] = [("company_id", "=", self.company_id.id)]
        return action
