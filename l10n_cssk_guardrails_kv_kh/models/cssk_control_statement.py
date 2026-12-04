# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The statutory checks on the control statement's readiness panel (SK KV
DPH, CZ KH).

The rules whose ``filing_keys`` name ``control_statement`` are evaluated
live for the statement's company and period and listed one line per rule,
advisory ("Check"). ``l10n_cssk_guardrails.models.cssk_guardrail_filing``
holds the logic; this is the glue.
"""
from odoo import api, models


class CSSKControlStatement(models.Model):
    _name = "cssk.control.statement"
    _inherit = ["cssk.control.statement", "cssk.guardrail.filing.mixin"]

    _cssk_guardrail_filing = "control_statement"
    _cssk_guardrail_findings_action = (
        "l10n_cssk_guardrails_kv_kh.action_cssk_control_statement_guardrail_findings")

    def _cssk_readiness_issues(self):
        issues = super()._cssk_readiness_issues()
        return issues + self._cssk_guardrail_readiness_items(issues)

    @api.model
    def _cssk_readiness_url(self, item):
        return item.get("url") or super()._cssk_readiness_url(item)

    def _cssk_raise_readiness(self):
        return super(CSSKControlStatement, self.with_context(
            cssk_readiness_no_guardrails=True))._cssk_raise_readiness()
