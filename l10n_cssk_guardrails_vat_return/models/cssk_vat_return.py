# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The statutory checks on the VAT return's readiness panel.

The rules whose ``filing_keys`` name ``vat_return`` are evaluated live for
the return's company and period and listed one line per rule, advisory
("Check"): the panel informs, the export decides, and nothing the export
accepted before refuses now. ``l10n_cssk_guardrails.models.
cssk_guardrail_filing`` holds the logic; this is the glue.
"""
from odoo import api, models


class CSSKVatReturn(models.Model):
    _name = "cssk.vat.return"
    _inherit = ["cssk.vat.return", "cssk.guardrail.filing.mixin"]

    _cssk_guardrail_filing = "vat_return"
    _cssk_guardrail_findings_action = (
        "l10n_cssk_guardrails_vat_return.action_cssk_vat_return_guardrail_findings")

    def _cssk_readiness_issues(self):
        issues = super()._cssk_readiness_issues()
        return issues + self._cssk_guardrail_readiness_items(issues)

    @api.model
    def _cssk_readiness_url(self, item):
        return item.get("url") or super()._cssk_readiness_url(item)

    def _cssk_raise_readiness(self):
        return super(CSSKVatReturn, self.with_context(
            cssk_readiness_no_guardrails=True))._cssk_raise_readiness()
