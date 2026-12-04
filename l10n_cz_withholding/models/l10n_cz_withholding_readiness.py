# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Readiness of the Czech withholding filings: DPSVD2, DPSHL1 and DPSZD1.

All three already refused to export without the competent finanční úřad
(``c_ufo_cil``) and the company's DIČ: the base ``_cssk_preflight_export``
raises the blocking items of ``l10n_cz_statutory``. They now show them on the
form as well, and the documents' own check (``_problems``) asks the same items
instead of a second test of the tax office.

All three carry the shared filer block (VetaP, ``res.company._l10n_cz_epo_vetap``)
that the DPH forms carry, so they get the same advisory items: who files (a
legal entity or a natural person) and its name or the person entitled to sign.

The vyúčtování adds two of its own, both about what its computation reads.
It sums the POSTED lines of its withholding accounts from the start of the
period to the payment cutoff (``_ledger_lines``), so an entry still in draft is
left out of it; and it reads everything on those accounts, so an account
shared with the statement of the other kind of income counts the same tax in
both.
"""
from odoo import _, models

from odoo.addons.l10n_cz_statutory.models.cssk_statutory_submission import (
    CsskStatutorySubmissionMixin as _CzMixin,
)


class L10nCzWithholdingStatement(models.Model):
    _inherit = "l10n.cz.withholding.statement"
    _cssk_readiness_enabled = True
    _CZ_VETAP_MODELS = _CzMixin._CZ_VETAP_MODELS + (
        "l10n.cz.withholding.statement",)

    def _cssk_readiness_issues(self):
        issues = super()._cssk_readiness_issues()
        if not self.account_ids:
            return issues
        issues += self._l10n_cz_wht_draft_issues()
        issues += self._l10n_cz_wht_shared_account_issues()
        return issues

    def _l10n_cz_wht_draft_issues(self):
        self.ensure_one()
        date_from = self.date_from
        date_to = self.payment_cutoff or self.date_to
        if not (date_from and date_to):
            return []
        moves = self.env["account.move.line"].search([
            ("company_id", "=", self.company_id.id),
            ("account_id", "in", self.account_ids.ids),
            ("parent_state", "=", "draft"),
            ("date", ">=", date_from), ("date", "<=", date_to),
        ]).move_id
        if not moves:
            return []
        return [self._cssk_readiness_item(
            "cz_wht_draft_entries", _(
                "%(count)d journal entries dated from %(date_from)s to "
                "%(date_to)s are still in draft on the withholding account(s) "
                "%(accounts)s. The statement reads posted entries only, so "
                "the tax withheld or paid by them is left out of it. Post "
                "them, or delete those that are not real, and compute again.",
                count=len(moves), date_from=date_from, date_to=date_to,
                accounts=", ".join(self.account_ids.mapped("code"))),
            moves.sorted(lambda m: (m.date, m.id))[:1])]

    def _l10n_cz_wht_shared_account_issues(self):
        self.ensure_one()
        if not (self.date_to and self.income_kind):
            return []
        year = self.date_to.year
        others = self.search([
            ("company_id", "=", self.company_id.id),
            ("id", "!=", self._origin.id or 0),
            ("income_kind", "!=", self.income_kind),
            ("account_ids", "in", self.account_ids.ids),
            ("date_to", ">=", "%d-01-01" % year),
            ("date_to", "<=", "%d-12-31" % year),
            ("state", "!=", "legacy"),
        ])
        issues = []
        for other in others:
            shared = self.account_ids & other.account_ids
            issues.append(self._cssk_readiness_item(
                "cz_wht_shared_account", _(
                    "The withholding account(s) %(accounts)s of this "
                    "statement are also those of %(other)s, which is for the "
                    "other kind of income. Each statement reads everything "
                    "on its accounts, so the same tax is counted in both. "
                    "Book each kind of income on its own sub-account of 342 "
                    "and choose it on its statement.",
                    accounts=", ".join(shared.mapped("code")),
                    other=other.display_name),
                other))
        return issues


class L10nCzWithholdingDocument(models.AbstractModel):
    _inherit = "l10n.cz.withholding.document"
    _CZ_VETAP_MODELS = _CzMixin._CZ_VETAP_MODELS + (
        "l10n.cz.withholding.notice", "l10n.cz.withholding.securing")


class L10nCzWithholdingNotice(models.Model):
    _inherit = "l10n.cz.withholding.notice"
    _cssk_readiness_enabled = True


class L10nCzWithholdingSecuring(models.Model):
    _inherit = "l10n.cz.withholding.securing"
    _cssk_readiness_enabled = True
