from odoo import fields, models


class AccountTax(models.Model):
    _inherit = "account.tax"

    cssk_ec_summary_code = fields.Char(
        string="EC sales list code",
        help="If set, supplies using this tax are reported on the EC sales "
        "list (Súhrnný výkaz / Souhrnné hlášení) with this transaction code "
        "(SK: 0 = goods, 1 = triangulation, 2 = services).",
    )

    def _cssk_on_no_vat_return_row(self):
        """Whether supplies under this tax belong on NO row of the VAT
        return, only on the EC sales list.

        One answer for every check that asks "does this tax reach the
        return?" — the VAT return's readiness panel and the guardrail rule
        TAX_NO_TAGS — so an untagged tax is not reported by one as missing
        from the return and accepted by the other. False here; a country
        whose return leaves such supplies out says which (l10n_sk_ec_sales).
        """
        self.ensure_one()
        return False
