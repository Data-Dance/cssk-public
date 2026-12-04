# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import models

#: Súhrnný výkaz codes of supplies that are on no row of the Slovak DPH
#: return. Poučenie k DP DPH (vzor 2021; rows 13 to 15 unchanged in the 2025
#: vzor): r13 is supplies EXEMPT under § 28 to 43, 46, 47 and § 48 ods. 8,
#: r14 GOODS under § 43 ods. 1 and 4 only, r15 transport and export. A B2B
#: service with its place of supply in another member state (§ 15 ods. 1) is
#: not exempt but outside Slovak VAT (code 2), and the first buyer of a
#: trojstranný obchod "neuvádza do riadkov 13 a 14 hodnotu tovaru fakturovanú
#: druhému odberateľovi" (code 1). Both go on the súhrnný výkaz alone, which
#: is also why the chart hook of l10n_sk_vat_return takes tag 14 off Odoo's
#: "0% EU S" and "0% EU T". Goods (code 0) do belong on r13 / r14.
SK_EC_CODES_OFF_THE_RETURN = ("1", "2")


class AccountTax(models.Model):
    _inherit = "account.tax"

    def _cssk_on_no_vat_return_row(self):
        self.ensure_one()
        if (self.country_id.code == "SK" and self.type_tax_use == "sale"
                and self.amount_type == "percent" and not self.amount
                and (self.cssk_ec_summary_code or "").strip()
                in SK_EC_CODES_OFF_THE_RETURN):
            return True
        return super()._cssk_on_no_vat_return_row()
