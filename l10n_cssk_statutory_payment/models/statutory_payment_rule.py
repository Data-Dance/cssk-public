# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
import functools
import re
import unicodedata

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


def cssk_normalize_text(text):
    """Lower-case, accents stripped, whitespace collapsed.

    Bank labels arrive with and without diacritics ("Sociálna poisťovňa",
    "Socialna poistovna"), so rule patterns are written against this form.
    """
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", text).strip().lower()


def cssk_normalize_iban(value):
    return re.sub(r"[^0-9A-Za-z]", "", value or "").upper()


@functools.lru_cache(maxsize=512)
def _compiled(pattern):
    return re.compile(pattern)


class CsskStatutoryPaymentRule(models.Model):
    _name = "cssk.statutory.payment.rule"
    _description = "Statutory payment recognition rule"
    _order = "sequence, id"

    name = fields.Char(required=True)
    sequence = fields.Integer(
        default=10, help="Rules are tried in this order; the first that matches wins.",
    )
    active = fields.Boolean(default=True)
    type_id = fields.Many2one(
        "cssk.statutory.payment.type", string="Payment type", required=True, ondelete="cascade",
    )
    country_id = fields.Many2one(
        "res.country",
        help="Applies only to companies of this country (their fiscal "
             "country). Empty: every company.",
    )
    company_id = fields.Many2one("res.company", help="Empty: every company.")
    direction = fields.Selection(
        [("outgoing", "Outgoing"), ("incoming", "Incoming"), ("any", "Any")],
        required=True,
        default="outgoing",
    )
    iban_pattern = fields.Char(
        string="Counterparty IBAN (regex)",
        help="Regular expression searched in the counterparty account, "
             "upper-case without spaces, e.g. ^SK\\d{2}8180500259",
    )
    require_no_iban = fields.Boolean(
        string="No counterparty account",
        help="Match only lines that carry no counterparty account (bank "
             "fees, taxes the bank withholds itself).",
    )
    constant_symbols = fields.Char(
        help="Comma-separated constant symbols, any of which matches; "
             "leading zeros are ignored.",
    )
    variable_symbol_pattern = fields.Char(string="Variable symbol (regex)")
    specific_symbol_pattern = fields.Char(string="Specific symbol (regex)")
    label_pattern = fields.Char(
        string="Label (regex)",
        help="Regular expression searched in the label and the counterparty "
             "name, lower-case and without accents.",
    )
    counterpart_employee = fields.Boolean(
        string="Payee is an employee",
        help="The counterparty account is the bank account of an employee "
             "(requires the Employees app).",
    )
    period_source = fields.Selection(
        [
            ("variable_symbol", "Variable symbol"),
            ("specific_symbol", "Specific symbol"),
            ("none", "Not stated"),
        ],
        required=True,
        default="none",
    )
    period_pattern = fields.Char(
        help="Regular expression with named groups yyyy and, optionally, mm. "
             "mm 01-12 is a month, 41-44 a quarter, 00 or 99 the whole year.",
    )
    auto_book = fields.Boolean(
        string="Book automatically",
        help="Lines recognised by this rule are booked on import when the "
             "company allows it. Leave off for rules that only suggest a type "
             "(a payee name alone, a generic label).",
    )

    @api.constrains(
        "iban_pattern", "variable_symbol_pattern", "specific_symbol_pattern",
        "label_pattern", "period_pattern",
    )
    def _check_patterns(self):
        for rule in self:
            for fname in ("iban_pattern", "variable_symbol_pattern", "specific_symbol_pattern",
                          "label_pattern", "period_pattern"):
                pattern = rule[fname]
                if not pattern:
                    continue
                try:
                    compiled = re.compile(pattern)
                except re.error as error:
                    raise ValidationError(_(
                        "Rule %(rule)s: %(field)s is not a valid regular expression (%(error)s).",
                        rule=rule.name, field=rule._fields[fname].string, error=error,
                    )) from error
                if fname == "period_pattern" and "yyyy" not in compiled.groupindex:
                    raise ValidationError(_(
                        "Rule %(rule)s: the period pattern needs a named group yyyy.", rule=rule.name,
                    ))
            if rule.period_source != "none" and not rule.period_pattern:
                raise ValidationError(_(
                    "Rule %(rule)s: say how to read the period from the symbol.", rule=rule.name,
                ))

    # "name" and "type_id" are listed because they are always written on
    # create: a constraint only runs for the fields a create or write names,
    # and a rule without conditions names none of the others.
    @api.constrains("name", "type_id", "iban_pattern", "require_no_iban", "constant_symbols",
                    "variable_symbol_pattern", "specific_symbol_pattern", "label_pattern",
                    "counterpart_employee")
    def _check_has_criterion(self):
        for rule in self:
            if not any((rule.iban_pattern, rule.require_no_iban, rule.constant_symbols,
                        rule.variable_symbol_pattern, rule.specific_symbol_pattern,
                        rule.label_pattern, rule.counterpart_employee)):
                raise ValidationError(_(
                    "Rule %(rule)s matches every payment: give it at least one condition.",
                    rule=rule.name,
                ))

    # ------------------------------------------------------------------
    # Matching
    # ------------------------------------------------------------------

    def _cssk_applies_to_company(self, company):
        self.ensure_one()
        if self.company_id and self.company_id != company:
            return False
        if self.country_id and self.country_id != (company.account_fiscal_country_id or company.country_id):
            return False
        return True

    def _cssk_matches(self, facts):
        """Whether every condition this rule sets holds for ``facts``.

        ``facts`` is the dict built by
        ``account.bank.statement.line._cssk_match_facts``; ``is_employee`` is
        a callable so the employee lookup runs only for rules that ask.
        """
        self.ensure_one()
        amount = facts["amount"]
        if self.direction == "outgoing" and amount >= 0:
            return False
        if self.direction == "incoming" and amount <= 0:
            return False
        if self.require_no_iban and facts["iban"]:
            return False
        if self.iban_pattern and not (facts["iban"] and _compiled(self.iban_pattern).search(facts["iban"])):
            return False
        if self.constant_symbols:
            wanted = {s.strip().lstrip("0") for s in self.constant_symbols.split(",") if s.strip()}
            if (facts["ks"] or "").lstrip("0") not in wanted:
                return False
        if self.variable_symbol_pattern and not (
                facts["vs"] and _compiled(self.variable_symbol_pattern).search(facts["vs"])):
            return False
        if self.specific_symbol_pattern and not (
                facts["ss"] and _compiled(self.specific_symbol_pattern).search(facts["ss"])):
            return False
        if self.label_pattern and not _compiled(self.label_pattern).search(facts["text"]):
            return False
        if self.counterpart_employee and not facts["is_employee"]():
            return False
        return True

    def _cssk_period(self, facts):
        """``(date, kind)`` for the period the payment states, else ``(False, False)``.

        ``date`` is the first day of the month, quarter or year; ``kind`` is
        ``month`` / ``quarter`` / ``year``.
        """
        self.ensure_one()
        source = {"variable_symbol": facts["vs"], "specific_symbol": facts["ss"]}.get(self.period_source)
        if not source or not self.period_pattern:
            return False, False
        return cssk_parse_period(_compiled(self.period_pattern), source)


def cssk_parse_period(compiled, value):
    match = compiled.search(value or "")
    if not match:
        return False, False
    groups = match.groupdict()
    try:
        year = int(groups["yyyy"])
    except (TypeError, ValueError):
        return False, False
    if not 2000 <= year <= 2099:
        return False, False
    mm = groups.get("mm")
    if mm is None or mm in ("00", "99"):
        return datetime.date(year, 1, 1), "year"
    month = int(mm)
    if 1 <= month <= 12:
        return datetime.date(year, month, 1), "month"
    if 41 <= month <= 44:
        return datetime.date(year, (month - 41) * 3 + 1, 1), "quarter"
    return False, False
