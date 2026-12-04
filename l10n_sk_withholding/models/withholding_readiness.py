# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Readiness of the withholding notice 4311: what the company lacks for it.

The notice identifies the payer by its DIČ and IČO and prints its registered
office; ``wire4311.render`` refuses each of them when it is missing, and
``_sources`` refuses a company that is not a Slovak euro payer and a
withholding account outside 342. Those refusals used to surface at "Review
sources" as one terse message at a time. The same predicates now feed the
readiness panel (``l10n_cssk_core``), and the export raises the blocking items
from there before anything else (``_cssk_preflight_export``).

Advisory: entries still in draft in the month on the accounts the notice reads.
The sources are posted lines only, so a dividend paid by a draft entry cannot be
reported until it is posted.
"""
from odoo import _, models
from odoo.tools.translate import LazyTranslate

from .. import wire4311

_lt = LazyTranslate(__name__)


class Withholding(models.Model):
    _inherit = "l10n.sk.withholding"
    _cssk_readiness_enabled = True
    _cssk_form_label = _lt("withholding notice 4311")

    def _cssk_filer_needs_company_vat(self):
        # The payer is identified by its DIČ, VAT registration or not.
        return False

    def _cssk_readiness_issues(self):
        issues = super()._cssk_readiness_issues()
        company = self.company_id
        where = _("Settings → Users & Companies → Companies → %s",
                  company.display_name)
        if not self._l10n_sk_payer_in_scope():
            issues.append(self._cssk_readiness_item(
                "sk_wht_scope", _(
                    "Company '%(company)s' is not a Slovak company keeping its "
                    "books in euro (country: %(country)s, currency: "
                    "%(currency)s), and the withholding notice 4311 is filed "
                    "for such a payer only. Check the company's country and "
                    "currency (%(where)s).",
                    company=company.display_name,
                    country=company.country_id.display_name or _("not set"),
                    currency=company.currency_id.name or _("not set"),
                    where=where),
                company, blocking=True))
        payer = self._l10n_sk_payer_values()
        if not wire4311.payer_dic_ok(payer["dic"]):
            issues.append(self._cssk_readiness_item(
                "sk_wht_dic", _(
                    "Company '%(company)s' has no valid DIČ ('%(dic)s'). The "
                    "notice identifies the payer by its ten-digit DIČ, also "
                    "when it has no IČ DPH. Fill in the DIČ on the company "
                    "(%(where)s).",
                    company=company.display_name, dic=payer["dic"],
                    where=where),
                company, blocking=True))
        if not wire4311.payer_ico_ok(payer["ico"]):
            issues.append(self._cssk_readiness_item(
                "sk_wht_ico", _(
                    "Company '%(company)s' has no valid IČO ('%(ico)s'). The "
                    "notice carries the payer's eight-digit IČO. Fill in "
                    "'Company ID' on the company (%(where)s).",
                    company=company.display_name, ico=payer["ico"],
                    where=where),
                company, blocking=True))
        labels = {"name": _("name"), "city": _("city"), "zip": _("ZIP"),
                  "country_name": _("country")}
        missing = [labels[key] for key in wire4311.PAYER_REQUIRED
                   if key in labels and not wire4311.present(payer[key])]
        if missing:
            issues.append(self._cssk_readiness_item(
                "sk_wht_address", _(
                    "The registered office of company '%(company)s' lacks: "
                    "%(fields)s. The notice prints the payer's name and "
                    "address. Complete them on the company (%(where)s).",
                    company=company.display_name, fields=", ".join(missing),
                    where=where),
                company, blocking=True))
        if self.tax_account_id and not self._l10n_sk_tax_account_ok():
            issues.append(self._cssk_readiness_item(
                "sk_wht_tax_account", _(
                    "The tax account of this notice, '%(account)s', is not a "
                    "342 account. The notice reads the withheld tax from "
                    "account 342 or an analytical sub-account of it only; "
                    "choose one in 'Tax Account'.",
                    account=self.tax_account_id.display_name),
                self.tax_account_id, blocking=True))
        issues += self._l10n_sk_wht_draft_issues()
        return issues

    def _l10n_sk_wht_accounts(self):
        """The accounts the notice reads: its own, or for a notice not yet
        given them (Settings), the company's 342 and 364 accounts."""
        self.ensure_one()
        accounts = self.tax_account_id | self.dividend_account_id
        if accounts:
            return accounts
        Account = self.env["account.account"]
        return Account.search([
            ("company_ids", "in", self.company_id.id),
            "|", ("code", "=like", "342%"), ("code", "=like", "364%"),
        ])

    def _l10n_sk_wht_draft_issues(self):
        self.ensure_one()
        accounts = self._l10n_sk_wht_accounts()
        if not accounts:
            return []
        date_from, date_to = self._cssk_readiness_window()
        moves = self.env["account.move.line"].search([
            ("company_id", "=", self.company_id.id),
            ("parent_state", "=", "draft"),
            ("account_id", "in", accounts.ids),
            ("date", ">=", date_from), ("date", "<=", date_to),
        ]).move_id
        if not moves:
            return []
        return [self._cssk_readiness_item(
            "sk_wht_draft_entries", _(
                "%(count)d journal entries dated from %(date_from)s to "
                "%(date_to)s are still in draft on the account(s) "
                "%(accounts)s. The notice takes only posted entries as its "
                "sources, so a dividend or a withholding booked by one of "
                "them cannot be reported. Post them, or delete those that "
                "are not real.",
                count=len(moves), date_from=date_from, date_to=date_to,
                accounts=", ".join(accounts.mapped("code"))),
            moves.sorted(lambda m: (m.date, m.id))[:1])]
