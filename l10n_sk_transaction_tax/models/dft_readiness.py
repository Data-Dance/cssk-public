# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Readiness of the financial transaction tax notice (OZNDFTv26).

The notice identifies the payer by its IČO and DIČ and prints its name and
registered office; ``wire.render`` refuses them when missing, and refuses a
submitting person who is not named. ``_sources`` refuses a company that is not
a Slovak euro payer. Those refusals used to surface at "Review sources" one at
a time, as "Review the corporate payer ICO and DIC". The same predicates now
feed the readiness panel (``l10n_cssk_core``), and the export raises the
blocking items from there before anything else (``_cssk_preflight_export``).

Advisory: bank entries of the month still in draft. A taxable transfer or
withdrawal is the posted credit of a bank journal's account
(``DftSource._source_values``), so one booked by a draft statement line cannot
be taken into the notice.
"""
from calendar import monthrange

from odoo import _, models
from odoo.tools.translate import LazyTranslate

from .. import wire

_lt = LazyTranslate(__name__)


class TransactionTax(models.Model):
    _inherit = "l10n.sk.transaction.tax"
    _cssk_readiness_enabled = True
    _cssk_form_label = _lt("financial transaction tax notice")

    def _cssk_filer_needs_company_vat(self):
        # The payer is identified by its IČO and DIČ, VAT registration or not.
        return False

    def _cssk_readiness_window(self):
        """The reported month, or the exact part of it when one is given."""
        self.ensure_one()
        if self.period_from and self.period_to:
            return self.period_from, self.period_to
        if self.period:
            last = monthrange(self.period.year, self.period.month)[1]
            return self.period, self.period.replace(day=last)
        return super()._cssk_readiness_window()

    def _cssk_readiness_issues(self):
        issues = super()._cssk_readiness_issues()
        company = self.company_id
        where = _("Settings → Users & Companies → Companies → %s",
                  company.display_name)
        if not self._l10n_sk_payer_in_scope():
            issues.append(self._cssk_readiness_item(
                "sk_dft_scope", _(
                    "Company '%(company)s' is not a Slovak company keeping its "
                    "books in euro (country: %(country)s, currency: "
                    "%(currency)s), and this financial transaction tax notice "
                    "is filed for such a payer only. Check the company's "
                    "country and currency (%(where)s).",
                    company=company.display_name,
                    country=company.country_id.display_name or _("not set"),
                    currency=company.currency_id.name or _("not set"),
                    where=where),
                company, blocking=True))
        payer = self._l10n_sk_payer_values()
        if not wire.payer_ico_ok(payer["ico"]):
            issues.append(self._cssk_readiness_item(
                "sk_dft_ico", _(
                    "Company '%(company)s' has no valid IČO ('%(ico)s'). The "
                    "notice identifies the payer by its eight-digit IČO. Fill "
                    "in 'Company ID' on the company (%(where)s).",
                    company=company.display_name, ico=payer["ico"],
                    where=where),
                company, blocking=True))
        if not wire.payer_dic_ok(payer["dic"]):
            issues.append(self._cssk_readiness_item(
                "sk_dft_dic", _(
                    "Company '%(company)s' has no valid DIČ ('%(dic)s'). The "
                    "notice identifies the payer by its ten-digit DIČ, also "
                    "when it has no IČ DPH. Fill in the DIČ on the company "
                    "(%(where)s).",
                    company=company.display_name, dic=payer["dic"],
                    where=where),
                company, blocking=True))
        labels = {"name": _("name"), "city": _("city"), "zip": _("ZIP"),
                  "country_name": _("country")}
        missing = [labels[key] for key in wire.PAYER_REQUIRED
                   if not wire.present(payer[key])]
        if missing:
            issues.append(self._cssk_readiness_item(
                "sk_dft_address", _(
                    "The registered office of company '%(company)s' lacks: "
                    "%(fields)s. The notice prints the payer's name and "
                    "address. Complete them on the company (%(where)s).",
                    company=company.display_name, fields=", ".join(missing),
                    where=where),
                company, blocking=True))
        if (self.representative_id and not wire.representative_identified(
                self._l10n_sk_representative_names())):
            issues.append(self._cssk_readiness_item(
                "sk_dft_representative", _(
                    "The submitting person '%(person)s' is a natural person, "
                    "and the notice names them by first name and surname. "
                    "Fill in both under 'Submitting person' on this notice.",
                    person=self.representative_id.display_name),
                self.representative_id, blocking=True))
        issues += self._l10n_sk_dft_draft_issues()
        return issues

    def _l10n_sk_dft_draft_issues(self):
        self.ensure_one()
        date_from, date_to = self._cssk_readiness_window()
        moves = self.env["account.move.line"].search([
            ("company_id", "=", self.company_id.id),
            ("parent_state", "=", "draft"),
            ("journal_id.type", "=", "bank"),
            ("account_id.account_type", "=", "asset_cash"),
            ("balance", "<", 0),
            ("date", ">=", date_from), ("date", "<=", date_to),
        ]).move_id
        if not moves:
            return []
        return [self._cssk_readiness_item(
            "sk_dft_draft_bank_entries", _(
                "%(count)d bank entries dated from %(date_from)s to "
                "%(date_to)s that pay money out are still in draft. A "
                "transfer or a cash withdrawal is taken into the notice from "
                "its posted bank entry only, so these cannot be reported. "
                "Post them, or delete those that are not real.",
                count=len(moves), date_from=date_from, date_to=date_to),
            moves.sorted(lambda m: (m.date, m.id))[:1])]
