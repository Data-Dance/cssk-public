# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .account_tax import (
    PAR72_REPEALED_FROM,
    PAR72_TRANSITION_FROM,
    PAR72_VAT_LIMIT,
)


class AccountMove(models.Model):
    _inherit = "account.move"

    l10n_cz_selected_car_id = fields.Many2one(
        "l10n.cz.selected.car", string="Vybraný osobní automobil",
        check_company=True, copy=False, index="btree_not_null",
        help="The car this bill belongs to, where it carries a car tax "
             "(§ 72 odst. 3). The acquisition and every technical "
             "improvement of one car share one limit of 420 000 Kč of input "
             "VAT (odst. 4), so the later bills need the car to know what "
             "the earlier ones used. Without a car the bill is capped on "
             "its own.")
    l10n_cz_par72_usable_date = fields.Date(
        string="Uvedeno do stavu způsobilého k užívání", copy=False,
        help="The day the car, or the technical improvement this bill is "
             "for, was made fit for use. From 1. 1. 2027 the limit of "
             "420 000 Kč is repealed (zákon č. 180/2026 Sb.): it no longer "
             "applies to a bill whose car or improvement is made usable "
             "from that day, even where the bill is older (§ 33 odst. 5 of "
             "that act). Left empty, the bill is taken to be usable when "
             "it was made.")
    l10n_cz_par72_increase_due = fields.Boolean(
        string="Navýšení odpočtu (§ 33 odst. 6 zák. 180/2026)",
        compute="_compute_l10n_cz_par72_increase_due",
        search="_search_l10n_cz_par72_increase_due",
        help="This bill deducted VAT up to the limit of 420 000 Kč, but its "
             "car or improvement is made usable from 1. 1. 2027, where the "
             "limit does not apply. The deduction may be raised to the full "
             "VAT in a dodatečné přiznání for the period of the original "
             "deduction, by 31. 1. 2027.")

    def _l10n_cz_par72_arose(self):
        """The day the right to deduct arose: the supply was made."""
        self.ensure_one()
        return self.taxable_supply_date or self.invoice_date or self.date

    def _l10n_cz_par72_applies(self):
        """Whether the limit of § 72 odst. 3 and 4 applies to this document.

        * A right to deduct arising from 1. 1. 2027 has no limit: the
          paragraphs are repealed.
        * A right that arose from 1. 1. 2024, for a car or an improvement
          made usable from 1. 1. 2027, has none either (§ 33 odst. 5).
        * A credit note follows the bill it corrects, and one of a car whose
          documents were capped stays in the limit: a change of the
          deduction takes the amount of § 72 odst. 3 or 4 into account
          (§ 33 odst. 4).
        """
        self.ensure_one()
        if self.move_type == "in_refund":
            origin = self.reversed_entry_id
            if origin:
                return origin._l10n_cz_par72_applies()
            car = self.l10n_cz_selected_car_id
            if car and (car._l10n_cz_posted_moves() - self._origin - self
                        ).filtered(lambda m: m.move_type == "in_invoice"
                                   and m._l10n_cz_par72_applies()):
                return True
        arose = self._l10n_cz_par72_arose()
        if arose and arose >= PAR72_REPEALED_FROM:
            return False
        usable = self.l10n_cz_par72_usable_date
        if usable and usable >= PAR72_REPEALED_FROM and (
                not arose or arose >= PAR72_TRANSITION_FROM):
            return False
        return True

    @api.depends("state", "move_type", "l10n_cz_par72_usable_date",
                 "taxable_supply_date", "invoice_date", "date",
                 "line_ids.balance", "line_ids.tax_repartition_line_id")
    def _compute_l10n_cz_par72_increase_due(self):
        for move in self:
            move.l10n_cz_par72_increase_due = move._l10n_cz_par72_increase()

    def _l10n_cz_par72_increase(self):
        """§ 33 odst. 6: a deduction claimed under the limit for a car made
        usable from 1. 1. 2027. Only a bill that did lose VAT to the limit
        counts."""
        self.ensure_one()
        if self.state != "posted" or self.move_type != "in_invoice":
            return False
        arose = self._l10n_cz_par72_arose()
        usable = self.l10n_cz_par72_usable_date
        if not (arose and usable and usable >= PAR72_REPEALED_FROM
                and PAR72_TRANSITION_FROM <= arose < PAR72_REPEALED_FROM):
            return False
        undeducted = self._l10n_cz_par72_tax_lines().filtered(
            lambda l: not l.tax_repartition_line_id.factor)
        return not self.company_id.currency_id.is_zero(
            sum(undeducted.mapped("balance")))

    def _search_l10n_cz_par72_increase_due(self, operator, value):
        # 18.0 calls a boolean's search with "=" / "!=" and a bool, not the
        # "in" / "not in" and a set of 19.0.
        if operator not in ("=", "!=", "in", "not in"):
            raise NotImplementedError(operator)
        candidates = self.search([
            ("move_type", "=", "in_invoice"), ("state", "=", "posted"),
            ("l10n_cz_par72_usable_date", ">=", PAR72_REPEALED_FROM)])
        due = candidates.filtered(lambda m: m._l10n_cz_par72_increase())
        if operator in ("in", "not in"):
            positive = True in value
        else:
            positive = bool(value)
        if operator in ("!=", "not in"):
            positive = not positive
        return [("id", "in" if positive else "not in", due.ids)]

    def _l10n_cz_par72_tax_lines(self):
        """The car-tax lines of these documents: both legs of the input
        VAT, not the output leg of a self-assessed tax."""
        return self.line_ids.filtered(
            lambda l: l.tax_line_id.l10n_cz_par72
            and l.tax_repartition_line_id.factor >= 0)

    def _l10n_cz_par72_allowed(self, vat, reverse=False):
        """How much of ``vat`` (positive, the car-tax VAT of this document
        in the company currency) this document may put on its deducted leg.

        ``reverse`` is a document whose car-tax lines net the other way
        than its kind: a bill of negative lines takes VAT off the car like
        a credit note does.

        § 72 odst. 4 counts "součet daně na vstupu podle odstavce 2 u
        pořízení … a u předcházejících technických zhodnocení", the VAT of
        the documents as charged, not as deducted: a car bought with
        630 000 Kč of VAT has used the limit although it deducted 420 000.

        With ``F`` the VAT charged on the car's other posted documents and
        ``D`` what they deducted, the car may stand at ``min(420 000,
        F + vat)`` deducted, and this document takes the difference to
        ``D``. A credit note is the same sum with ``vat`` negative: it
        gives back deduction only as far as the car's VAT falls under the
        limit.

        Without a car nothing is known of the other documents and this one
        stands alone, a credit note as well: it gives back its VAT up to
        the limit. A credit note of a car bought OVER the limit needs the
        car, or it gives back deduction the car never had.
        """
        self.ensure_one()
        origin = self.l10n_cz_par74b_origin_id
        if origin:
            # A § 74b document corrects the deduction of its bill, and the
            # bill deducted a part of its VAT only. The correction moves
            # that same part of what it corrects: half of a bill that
            # deducted 420 000 of 630 000 gives up 210 000, not the 315 000
            # the VAT of half the base would be.
            # The bill as its credit notes left it: a credit note of a
            # car bought over the limit takes VAT off without giving any
            # deduction back, so what is still owed carries more deduction
            # per crown than the bill did.
            credit_notes = self.search([
                ("reversed_entry_id", "=", origin.id),
                ("move_type", "=", "in_refund"),
                ("state", "=", "posted")])
            lines = (origin | credit_notes)._l10n_cz_par72_tax_lines()
            charged = sum(lines.mapped("balance"))
            deducted = sum(lines.filtered(
                lambda l: l.tax_repartition_line_id.factor > 0
            ).mapped("balance"))
            currency = self.company_id.currency_id
            if currency.compare_amounts(charged, 0.0) <= 0 \
                    or currency.compare_amounts(deducted, 0.0) <= 0:
                return 0.0
            # Never more than the VAT of the document itself, whatever the
            # lines of the bill were made to say.
            return currency.round(min(vat, vat * deducted / charged))
        if not self._l10n_cz_par72_applies():
            return vat
        refund = (self.move_type == "in_refund") != bool(reverse)
        signed = -vat if refund else vat
        charged = deducted = 0.0
        car = self.l10n_cz_selected_car_id
        if not car:
            return min(vat, PAR72_VAT_LIMIT)
        if car:
            # Only what the limit applied to adds up (§ 72 odst. 4): a bill
            # outside it (zákon č. 180/2026 Sb.) used none of the limit.
            others = (car._l10n_cz_posted_moves() - self._origin - self
                      ).filtered(lambda m: m._l10n_cz_par72_applies())
            for line in others._l10n_cz_par72_tax_lines():
                charged += line.balance
                if line.tax_repartition_line_id.factor > 0:
                    deducted += line.balance
        target = min(PAR72_VAT_LIMIT, max(0.0, charged + signed))
        change = target - deducted
        if refund:
            return min(max(-change, 0.0), vat)
        return min(max(change, 0.0), vat)

    def _l10n_cz_par72_check(self):
        """Refuse to post a bill whose split no longer matches the car.

        The split is made when the bill is computed. A bill of the same
        car posted since, or a car set after the lines were entered, leaves
        it stale, and a stale split deducts VAT the law does not give.
        """
        for move in self:
            lines = move._l10n_cz_par72_tax_lines()
            if not lines:
                continue
            currency = move.company_id.currency_id
            net = sum(lines.mapped("balance"))
            vat = abs(net)
            deducted = abs(sum(lines.filtered(
                lambda l: l.tax_repartition_line_id.factor > 0
            ).mapped("balance")))
            # A bill debits its VAT and a credit note credits it; a
            # document netting the other way is the reverse of its kind.
            reverse = (net < 0) != (move.move_type == "in_refund")
            allowed = move._l10n_cz_par72_allowed(
                currency.round(vat), reverse=reverse)
            if currency.compare_amounts(deducted, allowed) != 0:
                raise UserError(_(
                    "%(bill)s deducts %(deducted).2f of the VAT of a "
                    "vybraný osobní automobil where %(allowed).2f is left "
                    "of the car's limit of 420 000 Kč (§ 72 odst. 3 a 4). "
                    "The car, or another bill of it, changed since the tax "
                    "was computed: use Přepočítat limit § 72 on the bill.",
                    bill=move.display_name, deducted=deducted,
                    allowed=allowed))

    def action_l10n_cz_par72_recompute(self):
        """Compute the tax lines again against the car as it stands."""
        for move in self.filtered(lambda m: m.state == "draft"):
            lines = move.invoice_line_ids.filtered(
                lambda l: l.tax_ids.filtered("l10n_cz_par72"))
            for line in lines:
                taxes = line.tax_ids
                line.tax_ids = [(5, 0, 0)]
                line.tax_ids = [(6, 0, taxes.ids)]
        return True

    def write(self, vals):
        res = super().write(vals)
        if {"l10n_cz_selected_car_id", "l10n_cz_par72_usable_date",
                "taxable_supply_date"} & set(vals):
            self.action_l10n_cz_par72_recompute()
        return res

    def _post(self, soft=True):
        self._l10n_cz_par72_check()
        return super()._post(soft=soft)

    def button_draft(self):
        """A posted bill of a car is what the later bills of that car were
        split against. Taking it away from under them would leave their
        deduction standing on VAT that is no longer there."""
        for move in self.filtered(
                lambda m: m.state == "posted" and m.l10n_cz_selected_car_id
                and m._l10n_cz_par72_tax_lines()):
            later = (move.l10n_cz_selected_car_id._l10n_cz_posted_moves()
                     - self).filtered(
                lambda other: (other.date, other.id) > (move.date, move.id)
                and other._l10n_cz_par72_tax_lines())
            if later:
                raise UserError(_(
                    "%(bill)s is a bill of the car %(car)s, and later bills "
                    "of the same car were split against it (§ 72 odst. 4): "
                    "%(later)s. Reset those first, the latest first.",
                    bill=move.display_name,
                    car=move.l10n_cz_selected_car_id.display_name,
                    later=", ".join(later.mapped("display_name"))))
        return super().button_draft()
