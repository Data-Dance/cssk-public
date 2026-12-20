# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    module_currency_rate_update_cz = fields.Boolean(
        string="ČNB exchange-rate sync"
    )
    module_l10n_cz_account_cutoff = fields.Boolean(
        string="Časové rozlišení (deferrals)"
    )
    module_l10n_cz_payment_reliability = fields.Boolean(
        string="Supplier reliability check (ADIS — verify before paying)"
    )
    module_l10n_cz_account_asset_tax = fields.Boolean(
        string="Dual tax/accounting depreciation"
    )
    module_l10n_cz_stock_account_method_a = fields.Boolean(
        string="Method A perpetual inventory"
    )
    module_l10n_cz_sale_order_advance_invoice = fields.Boolean(
        string="Advance invoices (zálohové faktury)"
    )

    # Published modules a company may or may not want. Toggles, not
    # dependencies: each brings its own engine that not every company
    # should get with the statutory core. Of the switches 19.0 has, the ones
    # whose module exists on this series.
    module_l10n_cz_fiscal_year_closing = fields.Boolean(
        string="Účetní závěrka (701/702/710)"
    )
    module_account_invoice_ai_extract = fields.Boolean(
        string="Vytěžování přijatých faktur (AI)"
    )
    module_l10n_cz_vehicle_expense = fields.Boolean(
        string="Vybraný osobní automobil (§ 72 odst. 3 ZDPH, § 30e ZDP)"
    )
    module_l10n_cz_vehicle_logbook = fields.Boolean(
        string="Kniha jízd a cestovní příkazy"
    )
    module_l10n_cz_withholding = fields.Boolean(
        string="Daň vybíraná srážkou (DPSVD2, DPSHL1, DPSZD1)"
    )
