# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Readiness of the control statement: a domestic reverse charge unflagged.

The section resolver routes a received domestic reverse charge (SK § 69
ods. 12, CZ § 92a) to B.1 / B1 on ``cssk_control_is_reverse_charge``. A tax
that self-assesses (its tax legs net to nothing) but is not flagged sends
those documents to the ordinary received-invoice section, or out of the
statement: nothing errors and the statement is wrong. Intra-EU acquisitions
self-assess too and are unflagged on purpose, so only DOMESTIC documents are
read. Advisory.
"""
from odoo import _, models


class CSSKControlStatement(models.Model):
    _inherit = "cssk.control.statement"
    _cssk_readiness_enabled = True

    def _cssk_readiness_follows_vat_period(self):
        return True

    def _cssk_readiness_issues(self):
        issues = super()._cssk_readiness_issues()
        home = self.company_id.account_fiscal_country_id
        if not home:
            return issues
        lines = self._cssk_readiness_period_lines([
            ("move_id.move_type", "in", ("in_invoice", "in_refund", "entry")),
            ("tax_ids", "!=", False),
        ])
        domestic = lines.filtered(
            lambda l: l.partner_id.commercial_partner_id.country_id == home)
        for tax, tax_lines in sorted(self._cssk_lines_taxes(domestic).items(),
                                     key=lambda kv: kv[0].name or ""):
            if (tax.cssk_control_is_reverse_charge
                    or tax.type_tax_use != "purchase"
                    or not tax._cssk_self_assesses()):
                continue
            issues.append(self._cssk_readiness_item(
                "kv_tax_reverse_charge_unflagged", _(
                    "Tax '%(tax)s' self-assesses the VAT on %(count)d "
                    "document(s) of this period from domestic suppliers, but "
                    "it is not marked 'Reverse charge', so the statement does "
                    "not report them as a domestic reverse charge. If it is "
                    "one, tick 'Reverse charge' on the tax; if it is an "
                    "acquisition from another EU state, the supplier's "
                    "country is wrong.",
                    tax=tax.display_name, count=len(tax_lines.move_id)),
                tax))
        return issues
