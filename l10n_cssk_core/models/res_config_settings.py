from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    # Domain repeated: Odoo drops a string domain on a related field.
    # ``country_code`` is account's settings mirror of the company's
    # account_fiscal_country_id.code, which the company field filters on.
    l10n_cssk_tax_authority_id = fields.Many2one(
        related="company_id.l10n_cssk_tax_authority_id",
        readonly=False,
        string="Default Tax Authority",
        domain="[('country_code', '=', country_code)]",
    )

    cssk_vat_deferral_account_id = fields.Many2one(
        related="company_id.cssk_vat_deferral_account_id", readonly=False)

    cssk_vat_claim_period_basis = fields.Selection(
        related="company_id.cssk_vat_claim_period_basis", readonly=False,
        required=True)

    cssk_accounting_date_from_supply = fields.Boolean(
        related="company_id.cssk_accounting_date_from_supply", readonly=False)
    cssk_accounting_date_from_supply_since = fields.Date(
        related="company_id.cssk_accounting_date_from_supply_since",
        readonly=False)
    cssk_footprint_on_drafts = fields.Boolean(
        related="company_id.cssk_footprint_on_drafts", readonly=False)

    # Read by every statutory statement, the income-tax return and the OCA
    # financial reports, and reachable from no screen until it was put here.
    # Domain repeated for the same reason as above; the company field's
    # ``id`` is ``company_id`` here.
    l10n_cssk_closing_journal_ids = fields.Many2many(
        related="company_id.l10n_cssk_closing_journal_ids",
        readonly=False,
        domain="[('company_id', '=', company_id)]",
    )

    # True on Enterprise (account_accountant / account_reports installed). Used
    # to hide Community-only options (e.g. account_usability) that are redundant
    # or duplicate Enterprise's own menus.
    l10n_cssk_is_enterprise = fields.Boolean(
        compute="_compute_l10n_cssk_is_enterprise",
    )

    @api.depends_context("uid")
    def _compute_l10n_cssk_is_enterprise(self):
        ee = bool(
            self.env["ir.module.module"]
            .sudo()
            .search_count(
                [
                    ("name", "in", ("account_accountant", "account_reports")),
                    ("state", "=", "installed"),
                ]
            )
        )
        for rec in self:
            rec.l10n_cssk_is_enterprise = ee

    # ``module_`` convention: ticking this installs the OCA account_usability
    # module, unticking uninstalls it (handled by res.config.settings.set_values).
    # Lets Community databases opt into the extra accounting menus Enterprise
    # ships, without a hard dependency that would clash on Enterprise.
    module_account_usability = fields.Boolean(
        string="Extra accounting menus (Community)",
        help="Install OCA account_usability — adds the accounting menus and "
        "report shortcuts Odoo Enterprise provides (general ledger, journals, "
        "aged balances, closing entries…). Recommended on Community editions.",
    )

    # OCA account_financial_report — the Community counterpart of Enterprise's
    # dynamic account_reports (General Ledger, Trial Balance, Partner Ledger,
    # Aged Balance, Journal Ledger). Hidden on EE (which ships its own).
    module_account_financial_report = fields.Boolean(
        string="Financial reports (Community)",
        help="Install OCA account_financial_report — General Ledger, Trial "
        "Balance, Partner Ledger, Aged Partner Balance and Journal Ledger, the "
        "reports Enterprise provides natively. Recommended on Community.",
    )

    # One line per installed filing form: what the company still lacks for
    # it, from the same checks the export enforces
    # (cssk.statutory.submission.mixin._cssk_readiness_issues).
    l10n_cssk_readiness_summary = fields.Html(
        compute="_compute_l10n_cssk_readiness_summary", sanitize=False,
        string="Filing readiness")

    @api.depends("company_id")
    def _compute_l10n_cssk_readiness_summary(self):
        Mixin = self.env["cssk.statutory.submission.mixin"]
        for rec in self:
            rec.l10n_cssk_readiness_summary = (
                Mixin._cssk_readiness_summary_html(rec.company_id)
                if rec.company_id else False)
