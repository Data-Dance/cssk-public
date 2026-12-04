# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import api, fields, models

SALE_TYPES = ("out_invoice", "out_refund")

EC_RULES = ("EC_NOT_IN_STATEMENT", "EC_ROW_WRONG")


class CsskEcSummaryStatement(models.Model):
    _name = "cssk.ec.summary.statement"
    _inherit = ["cssk.ec.summary.statement", "cssk.guardrail.filing.mixin"]

    #: The readiness panel lists the rules whose filing_keys name the EC
    #: sales list (l10n_cssk_guardrails.models.cssk_guardrail_filing).
    _cssk_guardrail_filing = "ec_summary"
    _cssk_guardrail_findings_action = (
        "l10n_cssk_guardrails_ec_summary."
        "action_cssk_ec_summary_guardrail_findings")

    cssk_guardrail_issue_count = fields.Integer(
        compute="_compute_cssk_guardrail_issue_count",
        string="Documents with issues",
        help="Documents of this period that look intra-EU but are missing "
        "from the statement, or are on a row that is wrong. Dismissed "
        "findings are not counted.")

    @api.depends("company_id", "date_from", "date_to")
    def _compute_cssk_guardrail_issue_count(self):
        engine = self.env["cssk.guardrail.engine"]
        for statement in self:
            if not (statement.company_id and statement.date_from
                    and statement.date_to):
                statement.cssk_guardrail_issue_count = 0
                continue
            results = engine.with_company(statement.company_id).live_results(
                EC_RULES, statement.company_id, statement.date_from,
                statement.date_to)
            statement.cssk_guardrail_issue_count = len(
                {res["record"] for _rule, res in results})

    def action_cssk_guardrail_issues(self):
        """Run the two rules for the period and open their findings."""
        self.ensure_one()
        company = self.company_id
        rules = self.env["cssk.guardrail.rule"].search([("code", "in", EC_RULES)])
        engine = self.env["cssk.guardrail.engine"].with_company(company)
        engine.run_sweep(company, self.date_from, self.date_to, rules)
        move_ids = self._cssk_period_move_ids(company, self.date_from,
                                              self.date_to)
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "l10n_cssk_guardrails.action_cssk_guardrail_finding")
        action["domain"] = [
            ("company_id", "=", company.id), ("rule_id", "in", rules.ids),
            ("res_model", "=", "account.move"), ("res_id", "in", move_ids)]
        action["context"] = {"search_default_open": 1,
                             "search_default_group_rule": 1}
        return action

    # ------------------------------------------------------------------
    # The readiness panel
    # ------------------------------------------------------------------
    def _cssk_readiness_issues(self):
        issues = super()._cssk_readiness_issues()
        return issues + self._cssk_guardrail_readiness_items(issues)

    @api.model
    def _cssk_readiness_url(self, item):
        return item.get("url") or super()._cssk_readiness_url(item)

    def _cssk_raise_readiness(self):
        return super(CsskEcSummaryStatement, self.with_context(
            cssk_readiness_no_guardrails=True))._cssk_raise_readiness()

    def _cssk_guardrail_partners(self):
        """The statement lists customers: a partner rule's result about a
        partner the period only BOUGHT from (an unconfirmed supplier VAT
        number) does not concern it. The period is the statement's own."""
        self.ensure_one()
        moves = self.env["account.move"].browse(self._cssk_period_move_ids(
            self.company_id, self.date_from, self.date_to))
        return moves.filtered(
            lambda m: m.move_type in SALE_TYPES).commercial_partner_id
