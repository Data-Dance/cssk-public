# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""§ 46 ZDPH: the creditor's correction of the tax base of an
unrecoverable receivable, and the conditions of the small receivable.

The correction itself is the customer credit note flagged
``l10n_cz_bad_debt = "P"`` (``l10n_cz_statutory``), which puts it on ř. 1/2
and ř. 33 of the return and into A.4 of the kontrolní hlášení. This file
adds the ground the creditor relies on, and for the one ground the books can
check, the small receivable of § 46 odst. 1 písm. i), refuses to post a
credit note that does not meet it.

Písm. i), in force to 31. 12. 2026: the creditor "alespoň dvakrát písemně
vyzval" the debtor to pay, and

1. "jde o pohledávku nepřesahující 10000 Kč včetně daně",
2. "jde o pohledávku, která je alespoň 6 měsíců po splatnosti",
3. the creditor's corrections under písm. i) against one debtor do not
   exceed 20 000 Kč including tax in a calendar year,
4. none of the grounds a) to h) has occurred;

and odst. 9 puts the correction in the last tax period of the calendar
year in which the conditions are met.

Zákon č. 180/2026 Sb., část třetí, body 3 až 7, from 1. 1. 2027: 20 000 Kč
in bod 1, three months in bod 2, a new bod 3 capping the receivables
corrected under písm. i) against one debtor at 100 000 Kč including tax
"za zdaňovací období příslušného kalendářního roku", and odst. 9 repealed.
Its § 33 odst. 2 applies the new wording to a supply made from 1. 1. 2025
whose correction is claimed in a tax period beginning on or after
1. 1. 2027; anything else stays under the old one.
"""

from datetime import date as date_cls

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError

#: Zákon č. 180/2026 Sb.: the new wording of písm. i) and its scope (§ 33
#: odst. 2).
PAR46_NEW_FROM = date_cls(2027, 1, 1)
PAR46_NEW_SUPPLIES_FROM = date_cls(2025, 1, 1)

#: (amount limit per receivable, months past due, cap per debtor and year)
PAR46_SMALL_OLD = (10000.0, 6, 20000.0)
PAR46_SMALL_NEW = (20000.0, 3, 100000.0)

PAR46_GROUNDS = [
    ("a", "a) exekuce trvá alespoň 1 rok"),
    ("b", "b) exekuce zastavena pro nemajetnost"),
    ("c", "c) insolvence: konkurs, oddlužení nebo zastavení pro nemajetnost"),
    ("d", "d) dědictví: pohledávka nebude uspokojena"),
    ("e", "e) řízení trvá a od plnění uplynuly 3 roky"),
    ("f", "f) insolvence: pohledávka nepřihlášena včas"),
    ("g", "g) jiná pohledávka: exekuce zastavena pro nemajetnost"),
    ("h", "h) jiná pohledávka: exekuce trvá alespoň 1 rok"),
    ("i", "i) malá pohledávka"),
]


class AccountMove(models.Model):
    _inherit = "account.move"

    l10n_cz_par46_ground = fields.Selection(
        PAR46_GROUNDS, string="Důvod opravy (§ 46 odst. 1)", copy=False,
        tracking=True,
        help="The ground of § 46 odst. 1 the correction relies on. For the "
             "small receivable (písm. i) the credit note is checked against "
             "the conditions before it is posted: the amount, the time past "
             "due, the yearly cap per debtor and the two written demands.")
    l10n_cz_par46_demand1_date = fields.Date(
        string="1. písemná výzva", copy=False,
        help="The day of the first written demand to pay (§ 46 odst. 1 "
             "písm. i)).")
    l10n_cz_par46_demand2_date = fields.Date(
        string="2. písemná výzva", copy=False,
        help="The day of the second written demand to pay (§ 46 odst. 1 "
             "písm. i)).")

    # ------------------------------------------------------------------
    def _l10n_cz_correction_kind(self):
        """S for the small receivable of § 46 odst. 1 písm. i), and in B.2
        for the overdue bill of § 74b odst. 3 and 4. What followed the
        creditor's correction (odst. 1 and 2) stays P, whatever ground the
        creditor relied on."""
        kind = super()._l10n_cz_correction_kind()
        if kind == "P" and (
                (self.move_type == "out_refund"
                 and self.l10n_cz_par46_ground == "i")
                or (self.l10n_cz_par74b_origin_id
                    and not self.l10n_cz_par74b_creditor)):
            return "S"
        return kind

    def _l10n_cz_par46_is_small(self):
        """Písm. i), said by the ground or by the flag itself."""
        self.ensure_one()
        return self.l10n_cz_bad_debt == "S" or self.l10n_cz_par46_ground == "i"

    def _l10n_cz_par46_is_correction(self):
        """A creditor's correction this file speaks for: a Czech customer
        credit note flagged as a bad-debt correction."""
        self.ensure_one()
        return (self.move_type == "out_refund"
                and self.l10n_cz_bad_debt in ("P", "S")
                and self.country_code == "CZ")

    def _l10n_cz_par46_receivable(self):
        """The invoice the credit note corrects."""
        self.ensure_one()
        return self.reversed_entry_id

    def _l10n_cz_par46_supply_date(self, invoice):
        return invoice.taxable_supply_date or invoice.invoice_date \
            or invoice.date

    def _l10n_cz_par46_new_wording(self, invoice):
        """§ 33 odst. 2 of zákon č. 180/2026 Sb."""
        self.ensure_one()
        supplied = self._l10n_cz_par46_supply_date(invoice)
        return bool(self.date and self.date >= PAR46_NEW_FROM
                    and supplied and supplied >= PAR46_NEW_SUPPLIES_FROM)

    @api.model
    def _l10n_cz_par46_period_type(self, company):
        last = self.env["cssk.vat.return"].search([
            ("company_id", "=", company.id),
            ("country_id.code", "=", "CZ"),
        ], order="date_to desc", limit=1)
        return "quarter" if last.period_type == "quarter" else "month"

    @api.model
    def _l10n_cz_par46_period_end(self, day, period_type):
        if period_type == "quarter":
            start = day.replace(month=3 * ((day.month - 1) // 3) + 1, day=1)
            return start + relativedelta(months=3, days=-1)
        return day.replace(day=1) + relativedelta(months=1, days=-1)

    def _l10n_cz_par46_corrected_invoices(self, partner, year):
        """The invoices corrected under písm. i) against ``partner`` by the
        other posted credit notes dated in ``year``. An invoice corrected
        twice counts once: the cap is on receivables, not on documents.

        Old- and new-wording corrections dated in one year are counted
        together, the conservative reading of both caps."""
        self.ensure_one()
        others = self.search([
            ("id", "not in", self.ids),
            ("company_id", "=", self.company_id.id),
            ("move_type", "=", "out_refund"),
            ("state", "=", "posted"),
            "|", ("l10n_cz_bad_debt", "=", "S"),
            "&", ("l10n_cz_bad_debt", "=", "P"),
            ("l10n_cz_par46_ground", "=", "i"),
            ("commercial_partner_id", "=", partner.id),
            ("date", ">=", date_cls(year, 1, 1)),
            ("date", "<=", date_cls(year, 12, 31)),
        ])
        return others.reversed_entry_id

    def _l10n_cz_par46_problems(self, batch_invoices=None):
        """What keeps this correction from being posted, in words.

        ``batch_invoices``: the invoices corrected under písm. i) by the
        credit notes posted before this one in the same call, which are not
        yet posted and so not found by the search."""
        self.ensure_one()
        if not self._l10n_cz_par46_is_small():
            return []
        invoice = self._l10n_cz_par46_receivable()
        if not invoice:
            return [_(
                "The credit note names no invoice (Reversal of): the small "
                "receivable is judged on the invoice it corrects.")]
        problems = []
        currency = self.company_id.currency_id
        period_type = self._l10n_cz_par46_period_type(self.company_id)
        new = self._l10n_cz_par46_new_wording(invoice)
        amount_limit, months, cap = PAR46_SMALL_NEW if new else PAR46_SMALL_OLD
        wording = (_("as amended by zákon č. 180/2026 Sb.") if new
                   else _("as in force until 31. 12. 2026"))
        receivable = abs(invoice.amount_total_signed)
        if currency.compare_amounts(receivable, amount_limit) > 0:
            problems.append(_(
                "The receivable is %(amount)s Kč including tax; § 46 odst. 1 "
                "písm. i) bod 1 (%(wording)s) allows at most %(limit)s Kč.",
                amount=receivable, limit=amount_limit, wording=wording))
        due = invoice.invoice_date_due
        if not due:
            problems.append(_("The invoice %s has no due date.",
                              invoice.display_name))
        elif due + relativedelta(months=months) > self.date:
            problems.append(_(
                "The invoice fell due on %(due)s: it must be at least "
                "%(months)s months past due, that is from %(since)s (§ 46 "
                "odst. 1 písm. i) bod 2, %(wording)s).",
                due=due, months=months,
                since=due + relativedelta(months=months), wording=wording))
        demands = [d for d in (self.l10n_cz_par46_demand1_date,
                               self.l10n_cz_par46_demand2_date) if d]
        if len(demands) < 2:
            problems.append(_(
                "Enter the days of the two written demands to pay: písm. i) "
                "asks that the creditor demanded payment in writing at least "
                "twice."))
        elif demands[0] == demands[1] or max(demands) > self.date:
            problems.append(_(
                "The two written demands must be on different days, both "
                "before the correction."))
        partner = self.commercial_partner_id
        corrected = (self._l10n_cz_par46_corrected_invoices(
            partner, self.date.year) | (batch_invoices or invoice.browse())
        ).filtered(lambda inv: inv.commercial_partner_id == partner
                   and inv != invoice)
        total = sum(abs(inv.amount_total_signed) for inv in corrected) \
            + receivable
        if currency.compare_amounts(total, cap) > 0:
            problems.append(_(
                "With this one, the receivables corrected under písm. i) "
                "against %(partner)s in %(year)s come to %(total)s Kč; the "
                "cap is %(cap)s Kč including tax (%(wording)s).",
                partner=partner.display_name, year=self.date.year,
                total=total, cap=cap, wording=wording))
        if self.date < PAR46_NEW_FROM:
            # odst. 9, repealed from 2027: it cannot place a correction in
            # a period after its repeal, whatever the supply.
            last = self._l10n_cz_par46_period_end(
                date_cls(self.date.year, 12, 1), period_type)
            first = (date_cls(self.date.year, 10, 1)
                     if period_type == "quarter"
                     else date_cls(self.date.year, 12, 1))
            if not first <= self.date <= last:
                problems.append(_(
                    "Under the wording in force until 31. 12. 2026 the "
                    "correction of a small receivable belongs to the last "
                    "tax period of the calendar year (§ 46 odst. 9): date it "
                    "between %(first)s and %(last)s.",
                    first=first, last=last))
        return problems

    def _l10n_cz_par46_check(self, soft=False):
        today = fields.Date.context_today(self)
        seen = {}
        for move in self:
            if not move._l10n_cz_par46_is_correction():
                continue
            if soft and move.date > today:
                continue  # _post leaves it for auto-post; checked then
            year_seen = seen.setdefault(move.date.year, move.browse())
            problems = move._l10n_cz_par46_problems(
                batch_invoices=year_seen)
            if move._l10n_cz_par46_is_small():
                seen[move.date.year] |= move.reversed_entry_id
            if problems:
                raise UserError(_(
                    "%(move)s cannot be posted as a correction under § 46:"
                    "\n\n%(problems)s",
                    move=move.display_name,
                    problems="\n".join("• " + p for p in problems)))

    def _post(self, soft=True):
        self._l10n_cz_par46_check(soft=soft)
        return super()._post(soft=soft)
