# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""§ 74b ZDPH: the debtor's deduction on an unpaid bill.

Two pairs of rules, kept as two ledgers on the bill. Odst. 3 and 4 are the
overdue bill, decided by the calendar and by payment, which the books know.
Odst. 1 and 2 follow the creditor's correction of the tax base of an
unrecoverable receivable (§ 46 to § 46d), which the books do not know: see
the second wizard at the end of this file.

"Není-li pohledávka ze zdanitelného plnění zcela uspokojena do posledního dne
šestého kalendářního měsíce bezprostředně následujícího po kalendářním
měsíci, v němž se stala splatnou, je dlužník, který je plátcem, povinen
uplatněný odpočet daně snížit ve výši vypočtené z neposkytnuté úplaty, a to
za zdaňovací období, do kterého náleží tento poslední den." (odst. 3)

The correction is a document of its own, not a credit note from the
supplier: the debt stays. It is built as a vendor credit note whose total is
zero, because that is the shape the rest of the localization already reads:

* its taxed line carries the bill's own purchase tax, so the ordinary row of
  the DPHDP3 (ř. 40 / 41) goes down by the base and the tax, which is what
  lowers the deduction (ř. 63 does not read ř. 34);
* it is flagged ``l10n_cz_bad_debt = "P"``, which puts its tax on ř. 34 and
  its row into B.2 of the kontrolní hlášení with ``zdph_44``, whatever the
  amount;
* an untaxed line takes the base back and another books the tax as a cost,
  so nothing moves on the supplier's account.

Paying later gives the deduction back (odst. 4), "ve výši vypočtené z
poskytnuté úplaty dlužníkem": the mirror document, a vendor bill of zero.

A bill payable in instalments is several debts. The law counts the six
months from the month in which the "pohledávka … se stala splatnou", and an
instalment falls due on its own day, so each instalment is corrected by a
document of its own, on its own last day, for the part of that instalment
left unpaid. The document names the instalment by its due date
(``l10n_cz_par74b_maturity``); one without it covers the whole bill.
"""

from datetime import date as date_cls

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_is_zero

#: Zákon č. 461/2024 Sb., čl. II bod 17: "Na nárok na odpočet daně, který
#: vznikl přede dnem nabytí účinnosti tohoto zákona, se § 74b … nepoužije."
#: The act took effect on 1. 1. 2025.
PAR74B_FROM = date_cls(2025, 1, 1)

#: Zákon č. 180/2026 Sb., část třetí, bod 10, in force from 1. 1. 2027: "V
#: § 74b odst. 3 se slovo „šestého“ nahrazuje slovem „třetího“ a číslo „6“
#: se nahrazuje číslem „3“." The debtor's time limit and the quarterly
#: payer's limit in the second sentence both become three months.
#:
#: Which bills the shorter limit is for: the act's transitional provision
#: (§ 33 odst. 1) keeps the old law "pro daňové povinnosti u daně z přidané
#: hodnoty vzniklé přede dnem nabytí účinnosti tohoto zákona", and says no
#: more about § 74b. Read here by the day the supply was made, the day the
#: duty to pay the tax and the right to deduct it arose (§ 21, § 73), as the
#: rule of 461/2024 above is read by the day the right arose. A bill made
#: in 2026 and due in 2027 keeps its six months. This is an interpretation
#: waiting for the tax administration's: ``_l10n_cz_par74b_months`` is the
#: one place to change.
PAR74B_SHORT_FROM = date_cls(2027, 1, 1)
PAR74B_MONTHS_SHORT = 3
PAR74B_MONTHS = 6


class AccountMove(models.Model):
    _inherit = "account.move"

    l10n_cz_par74b_origin_id = fields.Many2one(
        "account.move", string="Opravovaný doklad (§ 74b)", copy=False,
        index="btree_not_null", check_company=True,
        help="The vendor bill whose deduction this document corrects under "
             "§ 74b odst. 3 or gives back under odst. 4.")
    l10n_cz_par74b_correction_ids = fields.One2many(
        "account.move", "l10n_cz_par74b_origin_id", string="Opravy § 74b")
    l10n_cz_par74b_is_reclaim = fields.Boolean(
        string="§ 74b odst. 4", copy=False,
        help="This document gives a corrected deduction back after payment.")
    l10n_cz_par74b_maturity = fields.Date(
        string="Splatnost splátky (§ 74b)", copy=False,
        help="On a correction of a bill payable in instalments: the due "
             "date of the instalment this document corrects. Empty on a "
             "correction that covers the whole bill.")
    l10n_cz_par74b_creditor = fields.Boolean(
        string="§ 74b odst. 1 a 2", copy=False,
        help="This document follows the creditor's correction of the tax "
             "base of an unrecoverable receivable: it reduces the deduction "
             "under § 74b odst. 1 or raises it again under odst. 2.")
    l10n_cz_par74b_state = fields.Selection(
        [("none", "—"),
         ("draft", "Oprava odpočtu připravena"),
         ("corrected", "Odpočet snížen (§ 74b)"),
         ("reclaimed", "Odpočet zčásti nebo zcela vrácen (§ 74b)")],
        string="Stav § 74b", compute="_compute_l10n_cz_par74b_state",
        store=True, default="none")
    l10n_cz_par74b_deadline = fields.Date(
        string="Lhůta § 74b odst. 3",
        compute="_compute_l10n_cz_par74b_deadline",
        help="The last day of the sixth calendar month after the month in "
             "which the bill fell due, or of the third for a supply made "
             "from 1. 1. 2027. On a bill payable in instalments: of the "
             "oldest instalment not corrected yet.")

    @api.depends("l10n_cz_par74b_correction_ids.state",
                 "l10n_cz_par74b_correction_ids.l10n_cz_par74b_is_reclaim")
    def _compute_l10n_cz_par74b_state(self):
        for move in self:
            live = move.l10n_cz_par74b_correction_ids.filtered(
                lambda c: c.state != "cancel")
            posted = live.filtered(lambda c: c.state == "posted")
            if posted.filtered("l10n_cz_par74b_is_reclaim"):
                move.l10n_cz_par74b_state = "reclaimed"
            elif posted:
                move.l10n_cz_par74b_state = "corrected"
            elif live:
                move.l10n_cz_par74b_state = "draft"
            else:
                move.l10n_cz_par74b_state = "none"

    @api.depends("invoice_date_due", "move_type", "line_ids.date_maturity",
                 "taxable_supply_date", "invoice_date", "date",
                 "l10n_cz_par74b_correction_ids.state",
                 "l10n_cz_par74b_correction_ids.l10n_cz_par74b_is_reclaim",
                 "l10n_cz_par74b_correction_ids.l10n_cz_par74b_maturity")
    def _compute_l10n_cz_par74b_deadline(self):
        for move in self:
            if move.move_type != "in_invoice":
                move.l10n_cz_par74b_deadline = False
                continue
            due = move.invoice_date_due
            if move._l10n_cz_par74b_has_instalments():
                open_debts = move._l10n_cz_par74b_open_debts()
                if open_debts:
                    due = open_debts[0][2]
            move.l10n_cz_par74b_deadline = \
                move._l10n_cz_par74b_deadline_of(
                    due, move._l10n_cz_par74b_months())

    def _l10n_cz_par74b_arose(self):
        """The day the supply was made, which the right to deduct follows."""
        self.ensure_one()
        return self.taxable_supply_date or self.invoice_date or self.date

    def _l10n_cz_par74b_months(self):
        """The time limit of § 74b odst. 3 for this bill, in months: three
        for a supply made from 1. 1. 2027, six before (see
        ``PAR74B_SHORT_FROM``)."""
        self.ensure_one()
        arose = self._l10n_cz_par74b_arose()
        if arose and arose >= PAR74B_SHORT_FROM:
            return PAR74B_MONTHS_SHORT
        return PAR74B_MONTHS

    @api.model
    def _l10n_cz_par74b_deadline_of(self, due, months=PAR74B_MONTHS):
        """Last day of the ``months``-th month after the month ``due``
        falls in."""
        if not due:
            return False
        return due.replace(day=1) + relativedelta(months=months + 1, days=-1)

    # ------------------------------------------------------------------
    # What was deducted, and how much of the bill is unpaid
    # ------------------------------------------------------------------
    def _l10n_cz_par74b_deducted(self):
        """``{tax: (base, vat)}`` of the deduction this bill claimed.

        Only a tax that left a net deduction on the bill. A reverse-charge
        tax books its input and its output line on the same bill and nets to
        nothing: no VAT is owed to the supplier there, so no part of the
        unpaid consideration is VAT and nothing is corrected.
        """
        self.ensure_one()
        result = {}
        tax_lines = self.line_ids.filtered(
            lambda l: l.tax_line_id
            and l.tax_line_id.type_tax_use == "purchase")
        currency = self.company_id.currency_id
        for tax in tax_lines.tax_line_id:
            lines = tax_lines.filtered(lambda l: l.tax_line_id == tax)
            net = sum(lines.mapped("balance"))
            reported = sum(lines.filtered("tax_tag_ids").mapped("balance"))
            if currency.compare_amounts(net, 0.0) <= 0 \
                    or currency.compare_amounts(reported, 0.0) <= 0:
                continue
            base = sum(self.line_ids.filtered(
                lambda l: tax in l.tax_ids).mapped("balance"))
            result[tax] = (base, reported)
        return result

    def _l10n_cz_par74b_payable_lines(self):
        self.ensure_one()
        return self.line_ids.filtered(
            lambda l: l.account_id.account_type == "liability_payable")

    def _l10n_cz_par74b_has_instalments(self):
        """Whether the bill falls due in parts. Each part is then a debt
        with its own six months."""
        self.ensure_one()
        return len(set(self._l10n_cz_par74b_payable_lines().filtered(
            "date_maturity").mapped("date_maturity"))) > 1

    def _l10n_cz_par74b_debts(self):
        """``[(maturity, payable lines)]``, the oldest first.

        One debt, keyed ``False`` and due on the bill's due date, unless the
        bill falls due in parts; then one per due date. A payable line with
        no due date of its own goes with the last instalment.
        """
        self.ensure_one()
        payable = self._l10n_cz_par74b_payable_lines()
        if not self._l10n_cz_par74b_has_instalments():
            return [(False, payable)]
        dates = sorted(set(payable.filtered("date_maturity").mapped(
            "date_maturity")))
        debts = [(day, payable.filtered(
            lambda l, day=day: l.date_maturity == day)) for day in dates]
        undated = payable.filtered(lambda l: not l.date_maturity)
        if undated:
            debts[-1] = (debts[-1][0], debts[-1][1] | undated)
        return debts

    def _l10n_cz_par74b_corrections(self, states=("draft", "posted")):
        """The documents of odst. 3 made for this bill: not the reclaims,
        and not what followed a creditor's correction, which is no debt of
        the bill falling due."""
        self.ensure_one()
        return self.l10n_cz_par74b_correction_ids.filtered(
            lambda c: c.state in states and not c.l10n_cz_par74b_is_reclaim
            and not c.l10n_cz_par74b_creditor)

    def _l10n_cz_par74b_covered_lines(self, states=("posted",)):
        """Payable lines of the debts a correction was already made for."""
        self.ensure_one()
        corrections = self._l10n_cz_par74b_corrections(states)
        if not corrections:
            return self.env["account.move.line"]
        if corrections.filtered(lambda c: not c.l10n_cz_par74b_maturity):
            return self._l10n_cz_par74b_payable_lines()
        covered = set(corrections.mapped("l10n_cz_par74b_maturity"))
        debts = self._l10n_cz_par74b_debts()
        if covered - {maturity for maturity, _lines in debts}:
            # A correction names an instalment the bill no longer has (its
            # due dates were changed since). Which debt it stood for cannot
            # be told, so nothing more is corrected by itself.
            return self._l10n_cz_par74b_payable_lines()
        lines = self.env["account.move.line"]
        for maturity, debt_lines in debts:
            if maturity in covered:
                lines |= debt_lines
        return lines

    def _l10n_cz_par74b_open_debts(self):
        """``[(maturity, lines, due)]`` of the debts no live correction
        (a draft counts) was made for."""
        self.ensure_one()
        covered = self._l10n_cz_par74b_covered_lines(("draft", "posted"))
        return [
            (maturity, lines, maturity or self.invoice_date_due)
            for maturity, lines in self._l10n_cz_par74b_debts()
            if not lines & covered]

    def _l10n_cz_par74b_settlements(self, on_date=None, lines=None):
        """Reconciliations of the bill's payable (or of ``lines`` of it),
        up to ``on_date``."""
        self.ensure_one()
        payable = self._l10n_cz_par74b_payable_lines() \
            if lines is None else lines
        partials = payable.matched_debit_ids | payable.matched_credit_ids
        if on_date:
            partials = partials.filtered(lambda p: p.max_date <= on_date)
        return partials

    def _l10n_cz_par74b_unpaid_fraction(self, on_date=None, lines=None):
        """Share of the bill still owed on ``on_date`` (today when empty).

        With ``lines`` (the payable lines of one instalment, or of the
        debts already corrected) only what is owed on those lines counts,
        still as a share of the whole bill: the deduction was claimed on
        the whole bill.

        What was settled later than that day does not count: the duty of
        odst. 3 arose on the day the six months ran out, and a payment after
        it is the business of odst. 4. Measured in the currency of the bill,
        so that the share of a foreign bill does not move with the rate. A
        supplier's credit note set against the bill counts as settlement: it
        lowers the consideration, and its own tax lowers the deduction.
        """
        self.ensure_one()
        payable = self._l10n_cz_par74b_payable_lines()
        total = abs(sum(payable.mapped("amount_currency")))
        if self.currency_id.is_zero(total):
            return 0.0
        if lines is None:
            lines = payable
        owed = abs(sum(lines.mapped("amount_currency")))
        settled = 0.0
        for partial in self._l10n_cz_par74b_settlements(on_date, lines):
            settled += (partial.credit_amount_currency
                        if partial.credit_move_id in lines
                        else partial.debit_amount_currency)
        unpaid = max(owed - settled, 0.0)
        if self.currency_id.is_zero(unpaid):
            return 0.0
        return min(unpaid / total, 1.0)

    def _l10n_cz_par74b_vat(self, reclaim, states=("posted",),
                            creditor=False):
        """Σ tax of this bill's § 74b documents of one kind, positive.

        ``creditor`` picks the ledger: odst. 3 and 4 (False) or odst. 1
        and 2 (True).
        """
        self.ensure_one()
        moves = self.l10n_cz_par74b_correction_ids.filtered(
            lambda c: c.state in states
            and c.l10n_cz_par74b_is_reclaim == reclaim
            and c.l10n_cz_par74b_creditor == creditor)
        return abs(sum(moves.line_ids.filtered("tax_line_id").mapped(
            "balance")))

    def _l10n_cz_par74b_net_corrected(self):
        """By how much the bill's deduction stands reduced, over both
        ledgers: odst. 6 has every correction count all the earlier ones.

        Read for the room left to reduce, so on the careful side: a draft
        reduction counts, being about to be made, and a draft give-back
        does not, since it may never be posted.
        """
        self.ensure_one()
        return sum(
            self._l10n_cz_par74b_vat(False, ("draft", "posted"), creditor)
            - self._l10n_cz_par74b_vat(True, ("posted",), creditor)
            for creditor in (False, True))

    def button_draft(self):
        """A reduction that was already given back cannot be withdrawn
        from under its give-back: the bill would end with more deduction
        than it claimed."""
        for move in self.filtered(
                lambda m: m.state == "posted" and m.l10n_cz_par74b_origin_id
                and not m.l10n_cz_par74b_is_reclaim):
            bill = move.l10n_cz_par74b_origin_id
            creditor = move.l10n_cz_par74b_creditor
            others = bill.l10n_cz_par74b_correction_ids.filtered(
                lambda c: c.state == "posted" and c not in self
                and c.l10n_cz_par74b_creditor == creditor)
            vat = lambda moves: abs(sum(moves.line_ids.filtered(
                "tax_line_id").mapped("balance")))
            given_back = vat(others.filtered("l10n_cz_par74b_is_reclaim"))
            reduced = vat(others.filtered(
                lambda c: not c.l10n_cz_par74b_is_reclaim))
            if bill.company_id.currency_id.compare_amounts(
                    given_back, reduced) > 0:
                raise UserError(_(
                    "%(move)s reduced the deduction of %(bill)s and "
                    "%(amount)s of it was given back since. Reset the "
                    "document that gave it back first.",
                    move=move.display_name, bill=bill.display_name,
                    amount=given_back - reduced))
        return super().button_draft()

    def _l10n_cz_par74b_posted_vat(self, reclaim):
        return self._l10n_cz_par74b_vat(reclaim)

    # ------------------------------------------------------------------
    # The documents
    # ------------------------------------------------------------------
    def _l10n_cz_par74b_make_move(self, on_date, account, share,
                                  reclaim=False, maturity=False,
                                  creditor=False, ref=None):
        """The draft correction (or, with ``reclaim``, its reverse).

        ``share`` is the part of the bill's deduction the document moves;
        ``maturity`` the due date of the instalment a correction is for.
        ``creditor`` makes it a document of odst. 1 (or, with ``reclaim``,
        of odst. 2), numbered ``ref`` after the creditor's opravný daňový
        doklad when there is one.
        """
        self.ensure_one()
        currency = self.company_id.currency_id
        number = self.ref or self.name or ""
        if creditor and reclaim:
            label = _("§ 74b odst. 2: zvýšení opraveného odpočtu po opravě "
                      "věřitele, doklad %s", number)
        elif creditor:
            label = _("§ 74b odst. 1: snížení odpočtu po opravě věřitele, "
                      "doklad %s", number)
        elif reclaim:
            label = _("§ 74b odst. 4: oprava odpočtu po úhradě, doklad %s",
                      number)
        else:
            label = _("§ 74b odst. 3: snížení odpočtu, doklad %s", number)
        if maturity:
            label = _("%(label)s, splátka splatná %(due)s", label=label,
                      due=maturity.strftime("%d.%m.%Y"))
        lines = []
        for tax, (base, vat) in self._l10n_cz_par74b_deducted().items():
            amount = currency.round(
                (base + vat if tax.price_include else base) * share)
            if currency.is_zero(amount):
                continue
            lines.append({"name": label, "account_id": account.id,
                          "quantity": 1, "price_unit": amount,
                          "tax_ids": [(6, 0, tax.ids)]})
            lines.append({"name": label, "account_id": account.id,
                          "quantity": 1,
                          "price_unit": -currency.round(base * share),
                          "tax_ids": [(5, 0, 0)]})
        if not lines:
            raise UserError(_(
                "%s claimed no deduction that § 74b could correct.",
                self.display_name))
        move = self.env["account.move"].with_company(self.company_id).create({
            "move_type": "in_invoice" if reclaim else "in_refund",
            "partner_id": self.partner_id.id,
            "journal_id": self.journal_id.id,
            "currency_id": currency.id,
            # The supplier's number of the bill, or of the creditor's
            # opravný daňový doklad: what B.2 of the kontrolní hlášení
            # identifies the correction by.
            "ref": ref or self.ref or self.name,
            "invoice_date": on_date,
            "date": on_date,
            "taxable_supply_date": on_date,
            "l10n_cz_bad_debt": "P",
            "l10n_cz_par74b_origin_id": self.id,
            "l10n_cz_par74b_is_reclaim": reclaim,
            "l10n_cz_par74b_maturity": maturity,
            "l10n_cz_par74b_creditor": creditor,
            "invoice_line_ids": [(0, 0, vals) for vals in lines],
        })
        # The tax as the engine computed it goes to the cost account, so the
        # document owes the supplier nothing.
        if not currency.is_zero(move.amount_tax):
            move.invoice_line_ids = [(0, 0, {
                "name": label, "account_id": account.id, "quantity": 1,
                "price_unit": -move.amount_tax, "tax_ids": [(5, 0, 0)]})]
        if not currency.is_zero(move.amount_total):
            raise UserError(_(
                "The § 74b document for %(bill)s does not come to zero "
                "(%(total)s). Check the taxes of the bill.",
                bill=self.display_name, total=move.amount_total))
        return move

    def _l10n_cz_par74b_cost_account(self):
        """The account the earlier correction booked the tax to."""
        self.ensure_one()
        correction = self.l10n_cz_par74b_correction_ids.filtered(
            lambda c: c.state == "posted"
            and not c.l10n_cz_par74b_is_reclaim)[:1]
        return correction.invoice_line_ids.filtered(
            lambda l: not l.tax_ids)[:1].account_id

    def action_l10n_cz_par74b_creditor(self):
        """Open the wizard of odst. 1 and 2 for this bill."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Oprava odpočtu po opravě věřitele (§ 74b odst. 1 a 2)"),
            "res_model": "l10n.cz.par74b.creditor.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_bill_id": self.id},
        }

    def action_l10n_cz_par74b_reclaim(self):
        """§ 74b odst. 4: the deduction comes back with the payment.

        Up to the tax of the payments made since the correction, counting
        what was already given back (odst. 6).
        """
        moves = self.env["account.move"]
        for bill in self:
            corrected = bill._l10n_cz_par74b_posted_vat(reclaim=False)
            if not corrected:
                raise UserError(_(
                    "%s has no posted correction under § 74b odst. 3.",
                    bill.display_name))
            deducted = sum(
                vat for _base, vat in bill._l10n_cz_par74b_deducted().values())
            # Never more than was deducted, whatever documents exist (odst. 6).
            corrected = min(corrected, deducted)
            # Only what is still owed on the corrected debts holds the
            # deduction back: an instalment whose six months have not run
            # out was never corrected, so its being unpaid takes nothing.
            still_owed = deducted * bill._l10n_cz_par74b_unpaid_fraction(
                lines=bill._l10n_cz_par74b_covered_lines())
            # A draft waiting to be posted counts: two drafts for one
            # payment would give the deduction back twice.
            amount = (corrected - min(still_owed, corrected)
                      - bill._l10n_cz_par74b_vat(
                          reclaim=True, states=("draft", "posted")))
            currency = bill.company_id.currency_id
            if currency.compare_amounts(amount, 0.0) <= 0 or not deducted:
                raise UserError(_(
                    "%s has nothing to give back under § 74b odst. 4: it was "
                    "not paid any further since the correction, or the "
                    "deduction was already given back for what was paid "
                    "(a draft counts).",
                    bill.display_name))
            today = fields.Date.context_today(bill)
            # An exchange difference is reconciled too, with nothing in the
            # currency of the bill: it is not a payment and sets no limit.
            settlements = bill._l10n_cz_par74b_settlements(
                lines=bill._l10n_cz_par74b_covered_lines()).filtered(
                    lambda p: not bill.currency_id.is_zero(
                        max(p.debit_amount_currency,
                            p.credit_amount_currency)))
            last_paid = max(settlements.mapped("max_date"), default=today)
            limit = date_cls(last_paid.year + 2, 12, 31)
            if today > limit:
                raise UserError(_(
                    "%(bill)s was last paid on %(paid)s; the deduction could "
                    "be given back until %(limit)s (§ 74b odst. 9: the end "
                    "of the second calendar year after the period of the "
                    "payment).",
                    bill=bill.display_name, paid=last_paid, limit=limit))
            moves |= bill._l10n_cz_par74b_make_move(
                fields.Date.context_today(bill),
                bill._l10n_cz_par74b_cost_account(),
                amount / deducted, reclaim=True)
        return moves._l10n_cz_par74b_action()

    def _l10n_cz_par74b_action(self):
        action = {
            "type": "ir.actions.act_window",
            "name": _("Opravy odpočtu (§ 74b)"),
            "res_model": "account.move",
            "context": {"create": False},
        }
        if len(self) == 1:
            action.update(view_mode="form", res_id=self.id)
        else:
            action.update(view_mode="list,form",
                          domain=[("id", "in", self.ids)])
        return action


class L10nCzPar74bWizard(models.TransientModel):
    _name = "l10n.cz.par74b.wizard"
    _description = "Oprava odpočtu daně u pohledávky po splatnosti (§ 74b)"

    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company)
    date = fields.Date(
        string="Ke dni", required=True, default=fields.Date.context_today,
        help="Bills whose time limit ran out by this day are offered: six "
             "months after the month the bill fell due, three for a supply "
             "made from 1. 1. 2027.")
    period_type = fields.Selection(
        [("month", "Měsíc"), ("quarter", "Čtvrtletí")],
        string="Zdaňovací období", required=True,
        default=lambda self: self._default_period_type(),
        help="A quarterly payer owes no correction for a bill paid in full "
             "by the end of the quarter in which the time limit ran out "
             "(§ 74b odst. 3, second sentence).")
    book_on = fields.Selection(
        [("deadline", "Poslední den lhůty (§ 74b odst. 3)"),
         ("date", "Den uvedený výše")],
        string="Datum opravy", required=True, default="deadline",
        help="The law puts the correction in the tax period the last day of "
             "the time limit belongs to. Use the other choice only where "
             "that period is closed and you decide to report the correction "
             "now instead of in a dodatečné přiznání.")
    correction_account_id = fields.Many2one(
        "account.account", string="Účet nákladu", required=True,
        domain="[('company_ids', 'in', company_id)]",
        default=lambda self: self._default_correction_account(),
        help="Where the tax that is no longer deductible is booked, for "
             "example 538.")
    bill_ids = fields.Many2many(
        "account.move", compute="_compute_bills", string="Faktury")
    bill_count = fields.Integer(
        compute="_compute_bills", string="Počet faktur")
    instalment_bill_ids = fields.Many2many(
        "account.move", compute="_compute_bills",
        string="Faktury se splátkami",
        help="Bills in the list that are payable in instalments. Each "
             "instalment is a debt with its own time limit (§ 74b odst. 3) "
             "and gets a document of its own.")

    @api.model
    def _default_period_type(self):
        last = self.env["cssk.vat.return"].search([
            ("company_id", "=", self.env.company.id),
            ("country_id.code", "=", "CZ"),
        ], order="date_to desc", limit=1)
        return last.period_type if last.period_type in (
            "month", "quarter") else "month"

    @api.model
    def _default_correction_account(self):
        return self.env["account.account"].with_company(
            self.env.company).search([
                ("company_ids", "in", self.env.company.id),
                ("code", "=like", "538%"),
            ], order="code", limit=1)

    @api.depends("company_id", "date", "period_type")
    def _compute_bills(self):
        for wiz in self:
            bills = wiz._qualifying_bills()
            wiz.bill_ids = bills
            wiz.bill_count = len(bills)
            wiz.instalment_bill_ids = bills.filtered(
                lambda b: b._l10n_cz_par74b_has_instalments())

    def _decision_day(self, deadline):
        """The day the bill must be paid by to escape the correction."""
        self.ensure_one()
        if self.period_type != "quarter":
            return deadline
        quarter_start = deadline.replace(
            month=3 * ((deadline.month - 1) // 3) + 1, day=1)
        return quarter_start + relativedelta(months=3, days=-1)

    def _due_debts(self, bill):
        """``[(maturity, deadline, share)]``: the debts of ``bill`` to
        correct now. The six months ran out, the deciding day has come,
        something of the debt was unpaid on it and no correction exists."""
        self.ensure_one()
        arose = bill._l10n_cz_par74b_arose()
        if arose < PAR74B_FROM or not bill._l10n_cz_par74b_deducted():
            return []
        result = []
        for maturity, lines, due in bill._l10n_cz_par74b_open_debts():
            deadline = bill._l10n_cz_par74b_deadline_of(
                due, bill._l10n_cz_par74b_months())
            if not deadline:
                continue
            decision = self._decision_day(deadline)
            if decision > self.date:
                continue
            share = bill._l10n_cz_par74b_unpaid_fraction(decision, lines)
            if share:
                result.append((maturity, deadline, share))
        if result and bill.l10n_cz_par74b_correction_ids.filtered(
                lambda c: c.l10n_cz_par74b_creditor and c.state != "cancel"):
            result = self._after_creditor_correction(bill, result)
        return result

    def _after_creditor_correction(self, bill, debts):
        """§ 74b odst. 6 where the deduction was already reduced after the
        creditor's correction: the overdue bill takes only what the unpaid
        consideration still holds beyond that. Without it the same unpaid
        tax would be given up twice, once on each ground."""
        deducted = sum(
            vat for _base, vat in bill._l10n_cz_par74b_deducted().values())
        if not deducted:
            return []
        room = (deducted * bill._l10n_cz_par74b_unpaid_fraction(
            max(self._decision_day(deadline)
                for _maturity, deadline, _share in debts))
            - bill._l10n_cz_par74b_net_corrected())
        result = []
        for maturity, deadline, share in debts:
            share = min(share, max(room, 0.0) / deducted)
            if bill.company_id.currency_id.compare_amounts(
                    share * deducted, 0.0) <= 0:
                continue
            room -= share * deducted
            result.append((maturity, deadline, share))
        return result

    def _qualifying_bills(self):
        self.ensure_one()
        Move = self.env["account.move"]
        if not self.date or not self.company_id:
            return Move
        if self.company_id.account_fiscal_country_id.code != "CZ":
            return Move
        # No debt due later than this can have its time limit run out by
        # the day asked: the last day of the third month back, the shorter
        # of the two limits; each bill is then measured by its own. (Months
        # back to the day would lose a bill due on the 31st when the day
        # asked is the 28th of February.) The bill's own due date is that of
        # its LAST instalment, so the lines are asked; a bill corrected for
        # one instalment stays a candidate for the next.
        limit = self.date.replace(day=1) + relativedelta(
            months=-(PAR74B_MONTHS_SHORT - 1), days=-1)
        candidates = Move.search([
            ("company_id", "=", self.company_id.id),
            ("move_type", "=", "in_invoice"),
            ("state", "=", "posted"),
            "|", ("invoice_date_due", "<=", limit),
            ("line_ids.date_maturity", "<=", limit),
        ], order="invoice_date_due, id")
        return candidates.filtered(self._due_debts)

    def _check_period_open(self, todo):
        """Odoo moves a document dated in a locked period past the lock
        instead of refusing it; the correction would then sit in a period
        the law does not put it in, without anybody having decided so."""
        self.ensure_one()
        locked = [
            (bill, deadline) for bill, _maturity, deadline, _share in todo
            if self.company_id._get_violated_lock_dates(
                deadline, True, bill.journal_id)]
        if locked:
            raise UserError(_(
                "The correction belongs to a closed period for: %(bills)s. "
                "Reopen the period and file a dodatečné přiznání, or choose "
                "to date the corrections on the day entered above.",
                bills=", ".join("%s (%s)" % (bill.name, deadline)
                                for bill, deadline in locked[:20])))

    def action_generate(self):
        self.ensure_one()
        bills = self._qualifying_bills()
        if not bills:
            raise UserError(_(
                "No bill meets the conditions of § 74b odst. 3 on %s.",
                self.date))
        todo = [(bill, maturity, deadline, share)
                for bill in bills
                for maturity, deadline, share in self._due_debts(bill)]
        if self.book_on == "deadline":
            self._check_period_open(todo)
        moves = self.env["account.move"]
        for bill, maturity, deadline, share in todo:
            moves |= bill._l10n_cz_par74b_make_move(
                deadline if self.book_on == "deadline" else self.date,
                self.correction_account_id, share, maturity=maturity)
        return moves._l10n_cz_par74b_action()


class L10nCzPar74bCreditorWizard(models.TransientModel):
    """§ 74b odst. 1 a 2: the deduction after the creditor's correction.

    "Pokud se dlužník, který je plátcem, dozvěděl nebo dozvědět měl a mohl,
    že nastaly skutečnosti rozhodné pro provedení opravy základu daně v
    případě nedobytné pohledávky, změny výše opravy základu daně určené
    kvalifikovaným odhadem nebo dodatečné opravy základu daně, na základě
    kterých dojde ke snížení uplatněného odpočtu daně, … je povinen uplatněný
    odpočet daně snížit, a to za zdaňovací období, ve kterém se o těchto
    skutečnostech dozvěděl nebo dozvědět měl a mohl." (odst. 1)

    What starts it happens outside the books: an opravný daňový doklad
    arrives from the creditor (§ 46e), or the debtor learns of the facts
    another way. Nothing here can be found by a search, so nothing is: the
    accountant opens the wizard on the bill and enters the three facts only
    they know, the creditor's document, the day and the tax. What the module
    does is the part that is arithmetic and form:

    * the document, in the shape of odst. 3 and with the same flag, so
      ř. 40 / 41, ř. 34 and B.2 of the kontrolní hlášení follow;
    * odst. 6, "se přihlédne ke všem předchozím opravám odpočtu daně podle
      odstavců 1 až 4": the deduction is never reduced by more than was
      claimed less what stands corrected, and never raised by more than the
      creditor's corrections took;
    * odst. 8, the end of the second calendar year for raising it again.

    Not done, and said so in the form: odst. 5 (after an assignment only up
    to the base of what the debtor paid the assignee), and telling whether
    the creditor's document is right.
    """

    _name = "l10n.cz.par74b.creditor.wizard"
    _description = "Oprava odpočtu daně po opravě věřitele (§ 74b odst. 1 a 2)"

    bill_id = fields.Many2one(
        "account.move", string="Faktura", required=True, readonly=True,
        domain="[('move_type', '=', 'in_invoice'), ('state', '=', 'posted')]")
    company_id = fields.Many2one(related="bill_id.company_id")
    currency_id = fields.Many2one(related="bill_id.company_currency_id")
    direction = fields.Selection(
        [("decrease", "Snížení odpočtu (§ 74b odst. 1)"),
         ("increase", "Zvýšení opraveného odpočtu (§ 74b odst. 2)")],
        string="Oprava", required=True, default="decrease",
        help="Odst. 1: the creditor corrected the tax base of the "
             "unrecoverable receivable (or changed or added to the "
             "correction) so that your deduction goes down. Odst. 2: a later "
             "change, additional correction or cancellation by the creditor "
             "raises a deduction you reduced under odst. 1.")
    creditor_document = fields.Char(
        string="Evidenční číslo opravného daňového dokladu",
        help="The number of the creditor's opravný daňový doklad (§ 46e). "
             "The correction is reported under it in B.2 of the kontrolní "
             "hlášení. Leave empty where the creditor had no duty to issue "
             "one; the number of the bill is then used.")
    date = fields.Date(
        string="Den opravy věřitele", required=True,
        default=fields.Date.context_today,
        help="Odst. 1: the day you learnt, or should and could have learnt, "
             "of the creditor's correction; as a rule the day its opravný "
             "daňový doklad was delivered. The reduction goes into the tax "
             "period of this day. Odst. 2: the day the opravný daňový "
             "doklad was delivered or, without one, the day the facts "
             "occurred; the earliest period the deduction can be raised "
             "in, and the day the two calendar years of odst. 8 count "
             "from.")
    book_date = fields.Date(
        string="Uplatnit ke dni",
        help="Odst. 2 only: the day the raised deduction is claimed on, "
             "where it is claimed later than in the period of the "
             "creditor's correction. Empty means that day.")
    tax_amount = fields.Monetary(
        string="Daň podle opravy věřitele", required=True,
        currency_field="currency_id",
        help="The tax by which the creditor's document changes the tax of "
             "this bill, as a positive amount in Czech crowns (§ 46g: at "
             "the rate and the exchange rate of the original supply).")
    correction_account_id = fields.Many2one(
        "account.account", string="Účet nákladu", required=True,
        domain="[('company_ids', 'in', company_id)]",
        compute="_compute_correction_account", store=True, readonly=False)
    deducted = fields.Monetary(
        string="Uplatněný odpočet", compute="_compute_amounts",
        currency_field="currency_id")
    net_corrected = fields.Monetary(
        string="Dosud sníženo (§ 74b odst. 1 až 4)",
        compute="_compute_amounts", currency_field="currency_id",
        help="By how much the deduction of this bill stands reduced by the "
             "documents made so far, drafts included.")
    limit = fields.Monetary(
        string="Nejvýše lze opravit", compute="_compute_amounts",
        currency_field="currency_id")
    before_2025 = fields.Boolean(compute="_compute_amounts")

    @api.depends("bill_id")
    def _compute_correction_account(self):
        for wiz in self:
            account = wiz.bill_id._l10n_cz_par74b_cost_account() \
                if wiz.bill_id else self.env["account.account"]
            wiz.correction_account_id = account or self.env[
                "l10n.cz.par74b.wizard"].with_company(
                    wiz.bill_id.company_id or self.env.company
                )._default_correction_account()

    def _limit(self):
        """The most this correction may move (odst. 6)."""
        self.ensure_one()
        bill = self.bill_id
        if self.direction == "decrease":
            deducted = sum(
                vat for _b, vat in bill._l10n_cz_par74b_deducted().values())
            return max(deducted - bill._l10n_cz_par74b_net_corrected(), 0.0)
        # Raising gives back what the creditor's corrections took and was
        # not raised again; what odst. 3 took comes back by odst. 4.
        return max(
            bill._l10n_cz_par74b_vat(False, creditor=True)
            - bill._l10n_cz_par74b_vat(
                True, states=("draft", "posted"), creditor=True), 0.0)

    @api.depends("bill_id", "direction")
    def _compute_amounts(self):
        for wiz in self:
            bill = wiz.bill_id
            if not bill:
                wiz.deducted = wiz.net_corrected = wiz.limit = 0.0
                wiz.before_2025 = False
                continue
            wiz.deducted = sum(
                vat for _b, vat in bill._l10n_cz_par74b_deducted().values())
            wiz.net_corrected = bill._l10n_cz_par74b_net_corrected()
            wiz.limit = wiz._limit()
            arose = bill.taxable_supply_date or bill.invoice_date or bill.date
            wiz.before_2025 = arose < PAR74B_FROM

    def action_generate(self):
        self.ensure_one()
        bill = self.bill_id
        currency = bill.company_id.currency_id
        if bill.move_type != "in_invoice" or bill.state != "posted" \
                or bill.company_id.account_fiscal_country_id.code != "CZ":
            raise UserError(_(
                "§ 74b corrects the deduction of a posted vendor bill of a "
                "company that files Czech VAT."))
        deducted = sum(
            vat for _b, vat in bill._l10n_cz_par74b_deducted().values())
        if not deducted:
            raise UserError(_(
                "%s claimed no deduction that § 74b could correct.",
                bill.display_name))
        if currency.compare_amounts(self.tax_amount, 0.0) <= 0:
            raise UserError(_(
                "Enter the tax of the creditor's correction as a positive "
                "amount."))
        limit = self._limit()
        if currency.compare_amounts(self.tax_amount, limit) > 0:
            if self.direction == "decrease":
                raise UserError(_(
                    "The deduction of %(bill)s was %(deducted)s and stands "
                    "reduced by %(corrected)s, so at most %(limit)s is left "
                    "to reduce (§ 74b odst. 6). If an earlier correction for "
                    "the overdue bill (odst. 3) already took this tax, the "
                    "creditor's correction changes nothing.",
                    bill=bill.display_name, deducted=deducted,
                    corrected=bill._l10n_cz_par74b_net_corrected(),
                    limit=limit))
            raise UserError(_(
                "The deduction of %(bill)s was reduced after the creditor's "
                "correction (§ 74b odst. 1) by %(limit)s more than was "
                "raised again; no more than that can be raised under "
                "odst. 2. What was reduced for the overdue bill comes back "
                "with the payment, by the button of odst. 4.",
                bill=bill.display_name, limit=limit))
        on_date = self.date
        if self.direction == "increase":
            on_date = self.book_date or self.date
            last = date_cls(self.date.year + 2, 12, 31)
            if on_date < self.date:
                raise UserError(_(
                    "The deduction can be raised at the earliest in the "
                    "period of the creditor's correction (§ 74b odst. 2): "
                    "%(book)s is before %(day)s.",
                    book=on_date, day=self.date))
            if on_date > last:
                raise UserError(_(
                    "The creditor's correction is of %(day)s; the deduction "
                    "could be raised until %(limit)s (§ 74b odst. 8: the "
                    "end of the second calendar year after the tax period "
                    "of the correction).", day=self.date, limit=last))
        if bill.company_id._get_violated_lock_dates(
                on_date, True, bill.journal_id):
            raise UserError(_(
                "%s falls in a closed period. Reopen the period and file a "
                "dodatečné přiznání; Odoo would otherwise move the document "
                "to a later period by itself.", on_date))
        move = bill._l10n_cz_par74b_make_move(
            on_date, self.correction_account_id,
            self.tax_amount / deducted,
            reclaim=self.direction == "increase", creditor=True,
            ref=(self.creditor_document or "").strip() or None)
        return move._l10n_cz_par74b_action()
