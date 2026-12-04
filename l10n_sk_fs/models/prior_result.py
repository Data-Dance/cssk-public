# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Last years' result that has not been distributed yet, for Súvaha A.VII.

Until the valné zhromaždenie approves the závierka and the result is moved to
428 / 429, last year's result is in one of two places, depending on how the
ledger was kept:

* the year was closed and the closing counted in: the opening entry put it on
  431 (§ 7 ods. 3 opatrenia), and classes 5 and 6 start the year at zero;
* the year was not closed, or the closing journals are left out of the
  statements (``l10n_cssk_closing_journal_ids``): it is still in the
  cumulative balances of classes 5 and 6, and 431 is empty.

The distribution (431 / 428, or 429 / 431) moves it off 431 in the first case
and leaves a debit on 431 that offsets classes 5 and 6 in the second. So
``−(431 at the period end + classes 5 and 6 before the fiscal year)`` is the
undistributed result in every case, and nothing once it is distributed.

A.VIII (r100) reads only the period's movement of classes 5 and 6, so it never
overlaps this. The form has no row for a result awaiting approval: it is
reported with last years' results, on r098 (zisk) or r099 (strata) by sign,
as KROS Omega files 431.
"""

from dateutil.relativedelta import relativedelta

from odoo import fields

#: Account 431 — Výsledok hospodárenia v schvaľovaní.
APPROVAL_PREFIX = "431"
#: Súvaha rows for last years' result: (profit, loss).
PROFIT_ROW, LOSS_ROW = "s098", "s099"


def undistributed_prior_result(record, date_from, date_to):
    """Last years' result not yet distributed to 428 / 429, credit positive.

    ``record`` is any ``cssk.statutory.submission.mixin`` record: the balances
    come from the same query the statement reads, closing journals left out.
    """
    if not (date_from and date_to):
        return 0.0
    # Earlier YEARS only: a statement that starts inside the fiscal year
    # (priebežná) must not report this year's first months as last years'.
    year_start = record.company_id.compute_fiscalyear_dates(
        fields.Date.to_date(date_from))["date_from"]
    year_start = min(year_start, fields.Date.to_date(date_from))
    approval = sum(
        balance for code, balance
        in record._cssk_account_balance_map(None, date_to).items()
        if (code or "").startswith(APPROVAL_PREFIX))
    before = record._cssk_account_balance_map(
        None, year_start - relativedelta(days=1))
    results = sum(balance for code, balance in before.items()
                  if (code or "")[:1] in ("5", "6"))
    return -(approval + results)
