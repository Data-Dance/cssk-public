# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .account_move_line import PERIOD_KINDS
from .statutory_payment_rule import cssk_normalize_iban, cssk_normalize_text

_logger = logging.getLogger(__name__)

#: The statement-line fields recognition reads (see ``_cssk_match_facts``).
CSSK_MATCH_FIELDS = frozenset({
    "variable_symbol", "constant_symbol", "specific_symbol",
    "account_number", "partner_bank_id", "partner_name", "partner_id", "payment_ref",
})


def cssk_period_label(date, kind):
    if not date:
        return ""
    if kind == "quarter":
        return "Q%d/%d" % ((date.month - 1) // 3 + 1, date.year)
    if kind == "year":
        return str(date.year)
    return "%02d/%d" % (date.month, date.year)


class AccountBankStatementLine(models.Model):
    _inherit = "account.bank.statement.line"

    cssk_payment_type_id = fields.Many2one(
        "cssk.statutory.payment.type", string="Statutory payment type",
        index="btree_not_null", copy=False,
        help="Set by the recognition rules when the line is imported, or by hand. "
             "A type set by hand is never overwritten by the rules.",
    )
    cssk_payment_period = fields.Date(
        string="Statutory period", copy=False,
        help="First day of the month, quarter or year the payment belongs to.",
    )
    cssk_payment_period_kind = fields.Selection(PERIOD_KINDS, string="Statutory period kind", copy=False)
    cssk_payment_period_label = fields.Char(
        string="Period", compute="_compute_cssk_payment_period_label",
    )
    cssk_payment_rule_id = fields.Many2one(
        "cssk.statutory.payment.rule", string="Recognised by", copy=False, readonly=True,
        ondelete="set null",
    )

    @api.depends("cssk_payment_period", "cssk_payment_period_kind")
    def _compute_cssk_payment_period_label(self):
        for line in self:
            line.cssk_payment_period_label = cssk_period_label(
                line.cssk_payment_period, line.cssk_payment_period_kind or "month",
            )

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        if self.env.context.get("cssk_skip_statutory_classification"):
            return lines
        lines._cssk_classify()
        to_book = lines.filtered(lambda line: line._cssk_auto_book_allowed())
        if to_book:
            to_book._cssk_book()
        return lines

    def write(self, vals):
        # A type chosen by hand is the user's decision: drop the rule so the
        # next classification leaves it alone.
        if "cssk_payment_type_id" in vals and "cssk_payment_rule_id" not in vals:
            vals = dict(vals, cssk_payment_rule_id=False)
            if "cssk_payment_period" not in vals:
                new_type = self.env["cssk.statutory.payment.type"].browse(vals["cssk_payment_type_id"])
                for line in self:
                    line._cssk_retype_period(new_type)
        result = super().write(vals)
        # What the rules read arrived later (a bank feed completing a line an
        # earlier feed imported without symbols): recognise the line again.
        # Not booked here: booking stays with the import and the explicit
        # action, so a later edit never posts an entry by itself.
        if (
            CSSK_MATCH_FIELDS.intersection(vals)
            and not self.env.context.get("cssk_skip_statutory_classification")
        ):
            self.filtered(lambda line: not line.is_reconciled)._cssk_classify()
        return result

    def _cssk_retype_period(self, new_type):
        """Replace a period that was only the old type's guess.

        A period read from a symbol is a fact about the payment and stays
        whatever the type; a period that merely equals the old type's
        fallback was a guess for that type, and the new type guesses its own
        (VAT, for one, guesses nothing).
        """
        self.ensure_one()
        old_type = self.cssk_payment_type_id
        if not self.cssk_payment_period or not old_type:
            return
        if (self.cssk_payment_period, self.cssk_payment_period_kind or False) != self._cssk_fallback_period(old_type):
            return
        period, kind = self._cssk_fallback_period(new_type) if new_type else (False, False)
        super(AccountBankStatementLine, self).write({
            "cssk_payment_period": period, "cssk_payment_period_kind": kind,
        })

    def _cssk_auto_book_allowed(self):
        """Whether this freshly classified line may be booked without a user.

        Country modules narrow it (SK: the tax account must be the company's own).
        """
        self.ensure_one()
        return bool(self.cssk_payment_rule_id.auto_book and self.company_id.cssk_statutory_auto_book)

    # ------------------------------------------------------------------
    # Recognition
    # ------------------------------------------------------------------

    def _cssk_match_facts(self):
        self.ensure_one()
        iban = cssk_normalize_iban(self.account_number or self.partner_bank_id.acc_number)
        text = cssk_normalize_text(" ".join(filter(None, (
            self.payment_ref, self.partner_name, self.partner_id.name,
        ))))
        employee_cache = {}

        def is_employee():
            if "value" not in employee_cache:
                employee_cache["value"] = self._cssk_counterpart_is_employee(iban)
            return employee_cache["value"]

        return {
            "amount": self.amount,
            "iban": iban,
            "vs": self.variable_symbol or "",
            "ks": self.constant_symbol or "",
            "ss": self.specific_symbol or "",
            "text": text,
            "is_employee": is_employee,
        }

    def _cssk_counterpart_is_employee(self, iban):
        if not iban or "hr.employee" not in self.env:
            return False
        banks = self.env["res.partner.bank"].sudo().search([("sanitized_acc_number", "=", iban)])
        if not banks:
            return False
        Employee = self.env["hr.employee"].sudo().with_context(active_test=False)
        if "bank_account_id" not in Employee._fields:
            return False
        return bool(Employee.search_count([
            ("bank_account_id", "in", banks.ids),
            ("company_id", "in", (self.company_id.id, False)),
        ], limit=1))

    def _cssk_classify(self):
        """Set type, period and rule from the first matching rule.

        Lines whose type was set by hand (a type without a rule) are left as
        they are. A line no rule recognises loses a type the rules gave it
        earlier, so editing a rule and classifying again is a clean redo.
        """
        rules = self.env["cssk.statutory.payment.rule"].sudo().search([])
        if not rules:
            return
        for line in self:
            if line.cssk_payment_type_id and not line.cssk_payment_rule_id:
                continue
            facts = line._cssk_match_facts()
            rule = next(
                (r for r in rules if r._cssk_applies_to_company(line.company_id) and r._cssk_matches(facts)),
                None,
            )
            if not rule:
                if line.cssk_payment_rule_id:
                    line.write({
                        "cssk_payment_type_id": False,
                        "cssk_payment_rule_id": False,
                        "cssk_payment_period": False,
                        "cssk_payment_period_kind": False,
                    })
                continue
            period, kind = rule._cssk_period(facts)
            if not period:
                period, kind = line._cssk_fallback_period(rule.type_id)
            line.write({
                "cssk_payment_type_id": rule.type_id.id,
                "cssk_payment_rule_id": rule.id,
                "cssk_payment_period": period,
                "cssk_payment_period_kind": kind,
            })

    def _cssk_fallback_period(self, payment_type):
        self.ensure_one()
        if not self.date or payment_type.period_fallback == "none":
            return False, False
        first = self.date.replace(day=1)
        if payment_type.period_fallback == "previous_month":
            first -= relativedelta(months=1)
        return first, "month"

    # ------------------------------------------------------------------
    # Booking
    # ------------------------------------------------------------------

    def _cssk_book(self):
        """Move each line's suspense leg to its type's account.

        Returns ``{"booked": lines, "skipped": [(line, reason), ...]}``. A line
        is skipped, never half-booked: each runs in its own savepoint, so a lock
        date or a missing account stops that line only.
        """
        booked = self.browse()
        skipped = []
        for line in self:
            reason = line._cssk_book_one()
            if reason:
                skipped.append((line, reason))
            else:
                booked |= line
        return {"booked": booked, "skipped": skipped}

    def _cssk_book_one(self):
        self.ensure_one()
        ptype = self.cssk_payment_type_id
        if not ptype:
            return _("no statutory payment type")
        if self.is_reconciled:
            return _("already reconciled")
        account = ptype._cssk_account(self.company_id)
        if not account:
            return _("no account for type %(type)s in %(company)s",
                     type=ptype.display_name, company=self.company_id.display_name)
        _liquidity, suspense, other = self._seek_for_lines()
        if len(suspense) != 1 or other:
            return _("the entry is already partly matched")
        period, kind = self.cssk_payment_period, self.cssk_payment_period_kind
        if not period:
            period, kind = self._cssk_fallback_period(ptype)
        label = " ".join(filter(None, (ptype.name, cssk_period_label(period, kind or "month"))))
        if self.payment_ref:
            label = "%s: %s" % (label, self.payment_ref)
        try:
            with self.env.cr.savepoint():
                suspense.with_context(skip_readonly_check=True).write({
                    "account_id": account.id,
                    "name": label,
                    "cssk_payment_type_id": ptype.id,
                    "cssk_payment_period": period,
                    "cssk_payment_period_kind": kind,
                })
                if account.reconcile:
                    self._cssk_reconcile_open_item(suspense)
        except UserError as error:
            _logger.info("Statutory payment %s not booked: %s", self.id, error)
            return str(error.args[0] if error.args else error)
        if not self.cssk_payment_period and period:
            self.write({"cssk_payment_period": period, "cssk_payment_period_kind": kind})
        return False

    def _cssk_reconcile_open_item(self, line):
        """Reconcile ``line`` with the one open item that it settles exactly, if there is one.

        Only with a partner on both sides and in company currency: an amount
        alone is not an identity, and on a shared account (336 carries social
        and health insurance for every insurer) a lone same-amount item is as
        likely someone else's.
        """
        if not line.partner_id or line.currency_id != line.company_id.currency_id:
            return
        domain = [
            ("account_id", "=", line.account_id.id),
            ("company_id", "=", line.company_id.id),
            ("parent_state", "=", "posted"),
            ("reconciled", "=", False),
            ("id", "!=", line.id),
            ("amount_residual", "=", -line.balance),
            ("currency_id", "=", line.company_id.currency_id.id),
            ("partner_id", "=", line.partner_id.id),
        ]
        candidates = self.env["account.move.line"].search(domain, limit=2)
        if len(candidates) == 1:
            (line | candidates).reconcile()

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def action_cssk_classify(self):
        self._cssk_classify()
        recognised = self.filtered("cssk_payment_type_id")
        return self._cssk_notify(
            _("Statutory payments"),
            _("%(found)s of %(total)s lines have a statutory payment type.",
              found=len(recognised), total=len(self)),
            "info",
        )

    def action_cssk_book(self):
        result = self.filtered("cssk_payment_type_id")._cssk_book()
        message = _("%(count)s lines booked.", count=len(result["booked"]))
        if result["skipped"]:
            details = "; ".join(
                "%s %s (%s)" % (line.date, line.payment_ref or "", reason)
                for line, reason in result["skipped"][:10]
            )
            message += " " + _("Not booked: %(details)s", details=details)
        return self._cssk_notify(
            _("Statutory payments"), message, "warning" if result["skipped"] else "success",
        )

    def _cssk_notify(self, title, message, kind):
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": title,
                "message": message,
                "type": kind,
                "sticky": kind == "warning",
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }
