# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Readiness of the VAT return: taxes whose amounts reach no row.

A row of the return is a sum of move lines carrying given tax tags. A tax
whose repartition carries none of those tags is simply left out, and the
return still computes, validates and exports — with zeros where the tax was
(prod's untagged legacy taxes, November 2026). Advisory, not blocking: a tax
outside the scope of VAT legitimately reaches no row.
"""
from odoo import _, models
from odoo.tools import float_is_zero


class CSSKVatReturn(models.Model):
    _inherit = "cssk.vat.return"
    _cssk_readiness_enabled = True

    def _cssk_readiness_follows_vat_period(self):
        return True

    def _cssk_readiness_version(self):
        """The version whose rows the check reads: the return's own, or for
        a return not yet given one (Settings), the newest of its country."""
        self.ensure_one()
        if self.version_id:
            return self.version_id
        country = self.company_id.account_fiscal_country_id
        return self.env["cssk.vat.return.version"].search(
            [("country_id", "=", country.id)],
            order="valid_from desc, id desc", limit=1)

    def _cssk_readiness_form_tags(self, version):
        Tag = self.env["account.account.tag"]
        tags = Tag.browse()
        country = version.country_id.id
        for ldef in version.line_def_ids.filtered(lambda d: d.kind == "tags"):
            for _sign, term in self._iter_tag_terms(ldef.tag_formula):
                tags |= Tag._get_tax_tags(term, country)
        return tags

    def _cssk_readiness_out_of_scope_purchase(self, tax, reps):
        """Whether ``tax`` is an untagged 0 % purchase tax — outside the
        scope of VAT, and so legitimately on no row of the return."""
        return (tax.type_tax_use == "purchase"
                and tax.amount_type in ("percent", "division", "fixed")
                and float_is_zero(tax.amount, precision_digits=4)
                and not reps.tag_ids)

    def _cssk_readiness_issues(self):
        issues = super()._cssk_readiness_issues()
        version = self._cssk_readiness_version()
        if not version:
            return issues
        form_tags = self._cssk_readiness_form_tags(version)
        if not form_tags:
            return issues
        lines = self._cssk_readiness_period_lines()
        for tax, tax_lines in sorted(self._cssk_lines_taxes(lines).items(),
                                     key=lambda kv: kv[0].name or ""):
            reps = (tax.invoice_repartition_line_ids
                    | tax.refund_repartition_line_ids)
            if reps.tag_ids & form_tags:
                continue
            # A 0 % purchase tax carrying no tag at all is a purchase outside
            # the scope of VAT (a flight, a foreign toll, the Czech "0% NA"):
            # on no row by design, not left out by mistake. The guardrail
            # rule TAX_NO_TAGS leaves the same taxes alone.
            if self._cssk_readiness_out_of_scope_purchase(tax, reps):
                continue
            # A supply that belongs on no row of the return (an EU service
            # on the Slovak return) is not missing from it. Asked of the EC
            # sales list's helper where that is installed, the one TAX_NO_TAGS
            # asks as well.
            off_the_return = getattr(tax, "_cssk_on_no_vat_return_row", None)
            if off_the_return and off_the_return():
                continue
            issues.append(self._cssk_readiness_item(
                "vat_tax_untagged", _(
                    "Tax '%(tax)s' is used on %(count)d document(s) of this "
                    "period, but none of its tax grids is a row of the VAT "
                    "return (%(version)s), so its amounts are left out of "
                    "it. Set the tax grids on the tax, or ignore this if the "
                    "supply is outside the scope of VAT.",
                    tax=tax.display_name, count=len(tax_lines.move_id),
                    version=version.display_name),
                tax))
        return issues
