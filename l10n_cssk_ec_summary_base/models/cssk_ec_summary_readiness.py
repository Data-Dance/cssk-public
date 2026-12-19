# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Readiness of the EC sales list: zero-rated EU sales on an uncoded tax.

The statement reads only lines whose tax carries ``cssk_ec_summary_code``. A
supply to a VAT-registered customer in another member state, invoiced with
no VAT on a tax that has no code, is silently left out: the list comes out
empty while dozens of documents belong on it (the Facebook case of the design
note). Advisory: a customer's VAT number can be wrong, and that is a
different check.
"""
from odoo import _, models


class CSSKEcSummaryStatement(models.Model):
    _inherit = "cssk.ec.summary.statement"
    _cssk_readiness_enabled = True

    def _cssk_readiness_issues(self):
        issues = super()._cssk_readiness_issues()
        company = self.company_id
        europe = self.env.ref("base.europe", raise_if_not_found=False)
        if not europe:
            return issues
        # VAT-registered customers in the other member states, asked of the
        # database: filtering a year of lines in Python took seconds.
        other_states = europe.country_ids - company.account_fiscal_country_id
        eu_lines = self._cssk_readiness_period_lines([
            ("move_id.move_type", "in", ("out_invoice", "out_refund")),
            ("tax_ids", "!=", False),
            ("partner_id.commercial_partner_id.country_id", "in",
             other_states.ids),
            ("partner_id.commercial_partner_id.vat", "!=", False),
        ])
        for tax, tax_lines in sorted(self._cssk_lines_taxes(eu_lines).items(),
                                     key=lambda kv: kv[0].name or ""):
            if tax.cssk_ec_summary_code or tax.type_tax_use != "sale":
                continue
            if tax.amount_type != "percent" or tax.amount:
                # It charges VAT, so it is not an intra-EU supply.
                continue
            issues.append(self._cssk_readiness_item(
                "ec_tax_uncoded", _(
                    "Tax '%(tax)s' is used without VAT on %(count)d invoice(s) "
                    "of this period to VAT-registered customers in other EU "
                    "states, but it has no EC sales list code, so those "
                    "supplies are left out of this statement. Set 'EC sales "
                    "list code' on the tax.",
                    tax=tax.display_name, count=len(tax_lines.move_id)),
                tax))
        return issues
