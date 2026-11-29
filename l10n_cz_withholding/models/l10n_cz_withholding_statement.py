# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Vyúčtování daně vybírané srážkou podle zvláštní sazby daně (DPSVD2).

"Plátce daně je povinen podat místně příslušnému správci daně vyúčtování
daně z příjmů vybírané srážkou podle zvláštní sazby." (§ 38d odst. 9 zákona
č. 586/1992 Sb.) One statement per calendar year and per kind of income:
771 for income of legal persons, 772 for income of natural persons.

The form (tiskopis 25 5466 MFin 5466, vzor č. 19; EPO structure DPSVD2
09.04.01) is a table of the twelve months:

==========  ==========================================================
sl. 1       na dani mělo být sraženo podle § 38d odst. 1, 2 a 8
sl. 2       bylo sraženo
sl. 3       the part of sl. 1 due by the deadline of a return filed
            within the period (§ 38d odst. 3 věta druhá)
sl. 6       tax that goes with a declaration signed later (§ 38k);
            natural persons only
sl. 7       assessed by the tax office for direct payment, with its č. j.
sl. 8a      vyúčtovaná částka = sl. 1 − sl. 7
sl. 9       the difference of a dodatečné vyúčtování
sl. 10      actually paid for the month
==========  ==========================================================

and Part II: ř. 1 = Σ sl. 1, ř. 4 = Σ sl. 10, ř. 5 = ř. 4 − ř. 1.

What the books know is what moved on the withholding account. A move that
touches cash is a payment to the tax office (or a refund from it); any
other move withholds tax (a credit) or corrects a withholding (a debit).
Which MONTH a payment is for the books do not know: the tax of a month is
due by the end of the next one (§ 38d odst. 3), so a payment is set against
the oldest tax not yet paid, starting with what the account owed when the
period began. The result is a proposal; every figure of a row can be typed
over and the row kept from recomputation.
"""

import base64
import hashlib
from datetime import date

from dateutil.relativedelta import relativedelta
from lxml import etree

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.misc import file_path
from odoo.tools.translate import LazyTranslate

_lt = LazyTranslate(__name__)

XSD_FILE = "l10n_cz_withholding/data/dpsvd2_epo2.xsd"
#: Pinned in data/SCHEMA_VERSION; a test compares the two.
VERZE_PIS = "09.04.01"

INCOME_KINDS = [
    ("771", "771 – příjmy právnických osob"),
    ("772", "772 – příjmy fyzických osob"),
]
FILING_TYPES = [
    ("B", "B – řádné"),
    ("O", "O – řádné-opravné"),
    ("D", "D – dodatečné"),
    ("E", "E – dodatečné-opravné"),
]
#: VetaP of DPSVD2: what the XSD has. The shared filer block also carries
#: attributes of the DPH forms (c_ufo, c_telef, email) that this one lacks.
VETA_P_ATTRIBUTES = frozenset((
    "c_obce", "c_orient", "c_pop", "c_pracufo", "dic", "jmeno", "naz_obce",
    "opr_jmeno", "opr_postaveni", "opr_prijmeni", "prijmeni", "psc",
    "sest_email", "sest_jmeno", "sest_prijmeni", "sest_telef", "sest_titul",
    "titul", "typ_ds", "ulice", "zast_dat_nar", "zast_ev_cislo", "zast_ic",
    "zast_jmeno", "zast_kod", "zast_nazev", "zast_prijmeni", "zast_typ",
    "zkrobchjm",
))
#: (line field, VetaO attribute, VetaS attribute)
COLUMNS = (
    ("should_withhold", "kc_dpsi01", "s_kc_dpsi01"),
    ("withheld", "kc_dpsi02", "s_kc_dpsi02"),
    ("early_due", "kc_dpsi03", "s_kc_dpsi03"),
    ("declaration", "kc_dpsi06", "s_kc_dpsi06"),
    ("assessed", "kc_dpsi07", "s_kc_dpsi07"),
    ("accounted", "kc_dpsi08a", "s_kc_dpsi08a"),
    ("additional_diff", "kc_dpsi09", "s_kc_dpsi09"),
    ("paid", "kc_dpsi10", "s_kc_dpsi10"),
)


def _money(value):
    """The XSD takes a decimal with two places."""
    return "%.2f" % (value or 0.0)


class L10nCzWithholdingStatement(models.Model):
    _name = "l10n.cz.withholding.statement"
    _description = "Vyúčtování daně vybírané srážkou (DPSVD2)"
    _inherit = ["mail.thread", "cssk.statutory.submission.mixin"]
    _order = "date_to desc, income_kind, id desc"
    _check_company_auto = True

    _cssk_form_label = _lt("Vyúčtování daně vybírané srážkou")
    _cssk_xml_name_fallback = "dpsvd2"

    name = fields.Char(compute="_compute_name", store=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    date_from = fields.Date(
        string="Zdaňovací období od", required=True,
        default=lambda self: date(fields.Date.context_today(self).year - 1, 1, 1))
    date_to = fields.Date(
        string="Zdaňovací období do", required=True,
        default=lambda self: date(fields.Date.context_today(self).year - 1, 12, 31))
    income_kind = fields.Selection(
        INCOME_KINDS, string="Druh příjmu", required=True, default="772",
        help="c_drp: one statement for the tax withheld from legal persons "
             "and one for the tax withheld from natural persons.")
    filing_type = fields.Selection(
        FILING_TYPES, string="Typ vyúčtování", required=True, default="B")
    discovery_date = fields.Date(
        string="Důvody zjištěny dne",
        help="d_zjist: for a dodatečné vyúčtování, the day the reasons for "
             "it were found (§ 141 odst. 5 daňového řádu).")
    reason_code = fields.Char(
        string="Kód rozlišení", size=2,
        help="k_rozl: only for the cases the form lists (insolvency, "
             "liquidation, death, dissolution…); empty for the ordinary "
             "statement of a calendar year.")
    event_date = fields.Date(
        string="Datum události",
        help="d_ins: the date that goes with the kód rozlišení.")
    return_deadline = fields.Date(
        string="Lhůta pro podání přiznání v průběhu období",
        help="lh_odv: where a tax return had to be filed within the period "
             "and the withheld tax was due by its deadline (§ 38d odst. 3 "
             "věta druhá).")
    account_ids = fields.Many2many(
        "account.account", string="Účty srážkové daně", check_company=True,
        domain="[('company_ids', 'in', company_id)]",
        help="The account, or accounts, on which the tax withheld from this "
             "kind of income is booked and paid, and nothing else: a "
             "sub-account of 342 for each kind. Advance tax on wages and "
             "the other kind of income must not share it.")
    payment_cutoff = fields.Date(
        string="Úhrady do",
        compute="_compute_payment_cutoff", store=True, readonly=False,
        help="Payments up to this day are set against the tax of the "
             "period. The tax of the last month is due by the end of the "
             "next one (§ 38d odst. 3), which is the default.")
    additional_reason = fields.Text(
        string="Důvody dodatečného vyúčtování",
        help="Filed as the text attachment of section D, in rows of 72 "
             "characters.")
    state = fields.Selection(
        [("draft", "Draft"), ("preview", "Computed"), ("exported", "Exported"),
         ("submitted", "Submitted"), ("legacy", "Historical filing")],
        default="draft", required=True, tracking=True, copy=False)
    xml_attachment_id = fields.Many2one(
        "ir.attachment", string="XML", readonly=True, copy=False)
    original_return_id = fields.Many2one(
        "l10n.cz.withholding.statement", string="Původní vyúčtování",
        copy=False, check_company=True,
        help="The statement a dodatečné one amends; sl. 9 is the difference "
             "of sl. 8a against it.")
    line_ids = fields.One2many(
        "l10n.cz.withholding.statement.line", "statement_id", string="Část I.")
    correction_ids = fields.One2many(
        "l10n.cz.withholding.correction", "statement_id", string="Příloha",
        help="Corrections under § 38d of tax withheld wrongly within the "
             "period; natural persons only.")
    opening_due = fields.Monetary(
        string="Dluh z minulých období", readonly=True, copy=False,
        help="What the withholding account owed when the period began. "
             "Payments are set against it first.")
    total_should_withhold = fields.Monetary(
        string="ř. 1 Na dani mělo být sraženo", compute="_compute_totals")
    total_paid = fields.Monetary(
        string="ř. 4 Na dani bylo odvedeno", compute="_compute_totals")
    balance = fields.Monetary(
        string="ř. 5 (ř. 4 − ř. 1)", compute="_compute_totals",
        help="Positive: more was paid. Negative: tax remains to be paid.")

    @api.depends("company_id", "date_to", "income_kind", "filing_type")
    def _compute_name(self):
        for rec in self:
            rec.name = "DPSVD2 %s %s%s" % (
                rec.income_kind or "",
                rec.date_to.year if rec.date_to else "",
                "" if rec.filing_type == "B" else " (%s)" % rec.filing_type)

    @api.depends("date_to")
    def _compute_payment_cutoff(self):
        for rec in self:
            rec.payment_cutoff = rec.date_to and (
                rec.date_to.replace(day=1) + relativedelta(months=2, days=-1))

    @api.depends("line_ids.should_withhold", "line_ids.paid")
    def _compute_totals(self):
        for rec in self:
            rec.total_should_withhold = sum(
                rec.line_ids.mapped("should_withhold"))
            rec.total_paid = sum(rec.line_ids.mapped("paid"))
            rec.balance = rec.total_paid - rec.total_should_withhold

    @api.constrains("date_from", "date_to")
    def _check_period(self):
        for rec in self:
            if rec.date_from > rec.date_to:
                raise ValidationError(_(
                    "The period ends before it starts."))
            if rec.date_from.year != rec.date_to.year:
                raise ValidationError(_(
                    "The statement is for one calendar year, or a part of "
                    "one: both dates must be in the same year."))

    # ------------------------------------------------------------------
    # From the ledger
    # ------------------------------------------------------------------
    def _months(self):
        """The calendar months the period touches, as numbers."""
        self.ensure_one()
        return list(range(self.date_from.month, self.date_to.month + 1))

    def _ledger_lines(self, date_from=None, date_to=None):
        domain = [
            ("company_id", "=", self.company_id.id),
            ("account_id", "in", self.account_ids.ids),
            ("parent_state", "=", "posted"),
        ]
        if date_from:
            domain.append(("date", ">=", date_from))
        if date_to:
            domain.append(("date", "<=", date_to))
        return self.env["account.move.line"].search(domain)

    def _is_settlement_line(self, line):
        """Whether ``line`` of the withholding account settles with the tax
        office: money moves the OTHER way in the same entry.

        A debit of the account against money going out is a payment; a
        credit against money coming in is a refund. A credit beside money
        going out is neither: that is tax withheld in the entry that pays
        the payee the rest (dividend 100, tax 15, bank 85), and it is
        withholding like any other credit.
        """
        self.ensure_one()
        journal = line.journal_id
        # Money: a bank or cash account, or the account a payment waits on
        # until the bank statement confirms it. NOT every line of a bank
        # journal: the payee's account in the entry that pays them is there
        # too.
        outstanding = (
            journal.inbound_payment_method_line_ids
            | journal.outbound_payment_method_line_ids
        ).payment_account_id if journal.type in ("bank", "cash") \
            else self.env["account.account"]
        money = line.move_id.line_ids.filtered(
            lambda l: l.account_id.account_type == "asset_cash"
            or l.account_id in outstanding)
        if line.balance > 0:
            return any(l.balance < 0 for l in money)
        if line.balance < 0:
            return any(l.balance > 0 for l in money)
        return False

    def _ledger_figures(self):
        """``(opening owed, {month: withheld}, [(date, paid)])``."""
        self.ensure_one()
        before = self._ledger_lines(date_to=self.date_from - relativedelta(days=1))
        opening = -sum(before.mapped("balance"))
        withheld = dict.fromkeys(self._months(), 0.0)
        payments = []
        lines = self._ledger_lines(self.date_from, self.payment_cutoff)
        for line in lines.sorted(lambda l: (l.date, l.id)):
            if self._is_settlement_line(line):
                payments.append((line.date, line.balance))
            elif line.date <= self.date_to:
                withheld[line.date.month] -= line.balance
        return opening, withheld, payments

    @api.model
    def _allocate_payments(self, opening, due_by_month, payments):
        """Set the payments against the oldest tax first: what was owed
        when the period began, then month by month. What is left over when
        every month is paid stays on the last month, as an overpayment.

        Returns ``{month: paid}``.
        """
        paid = dict.fromkeys(due_by_month, 0.0)
        months = sorted(due_by_month)
        pool = sum(amount for _day, amount in payments)
        if opening > 0:
            pool -= min(pool, opening) if pool > 0 else 0.0
        elif opening < 0:
            # The account was overpaid when the period began.
            pool += -opening
        for month in months:
            if pool <= 0:
                break
            take = min(pool, max(due_by_month[month], 0.0))
            paid[month] = take
            pool -= take
        if pool and months:
            paid[months[-1]] += pool
        return paid

    def action_compute(self):
        """Fill the rows from the withholding account. A row marked manual
        keeps what was typed."""
        Line = self.env["l10n.cz.withholding.statement.line"]
        for rec in self:
            rec._cssk_check_not_legacy(_("computed"))
            rec._ensure_not_submitted()
            if not rec.account_ids:
                raise UserError(_(
                    "Choose the account the tax withheld from this kind of "
                    "income is booked on."))
            opening, withheld, payments = rec._ledger_figures()
            rounding = rec.currency_id.round
            existing = {line.month: line for line in rec.line_ids}
            for month in set(existing) - set(withheld):
                existing[month].unlink()
            for month in sorted(withheld):
                line = existing.get(month) or Line.create({
                    "statement_id": rec.id, "month": month})
                if line.manual:
                    continue
                amount = rounding(withheld[month])
                line.write({"withheld": amount, "should_withhold": amount})
            rec.invalidate_recordset(["line_ids"])
            # A row kept as typed keeps its sl. 10 too: what it says was
            # paid is taken out of the payments before the rest is set
            # against the other months.
            typed = rec.line_ids.filtered("manual")
            fixed = sum(typed.mapped("paid"))
            due = {line.month: line.accounted
                   for line in rec.line_ids - typed}
            paid = rec._allocate_payments(
                opening, due, payments + [(rec.date_to, -fixed)])
            for line in rec.line_ids.filtered(lambda l: not l.manual):
                line.paid = rounding(paid.get(line.month, 0.0))
            rec._fill_additional_diff()
            rec.opening_due = rounding(opening)
            if rec.state == "draft":
                rec._cssk_workflow_write({"state": "preview"})
        return True

    def _fill_additional_diff(self):
        """sl. 9 of a dodatečné vyúčtování: what is accounted now less what
        the original statement accounted, month by month."""
        self.ensure_one()
        original = {
            line.month: line.accounted
            for line in self.original_return_id.line_ids}
        for line in self.line_ids.filtered(lambda l: not l.manual):
            line.additional_diff = (
                line.accounted - original.get(line.month, 0.0)
                if self.filing_type in ("D", "E") and self.original_return_id
                else 0.0)

    def action_open_ledger(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Withholding account, %s", self.name),
            "res_model": "account.move.line",
            "view_mode": "list,form",
            "domain": [("id", "in", self._ledger_lines(
                self.date_from, self.payment_cutoff).ids)],
            "context": {"create": False},
        }

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------
    def _cssk_export_draft_error(self):
        return _("Compute the statement before exporting it.")

    def _cssk_check_kontroly(self):
        """What the XSD cannot see and the structure description calls a
        critical check, named before anything is rendered."""
        self.ensure_one()
        problems = []
        today = fields.Date.context_today(self)
        if self.date_to > today:
            problems.append(_(
                "The period ends in the future (zdobd_do)."))
        legal = self.income_kind == "771"
        for line in self.line_ids:
            label = _("month %s", line.month)
            for field in ("should_withhold", "withheld", "early_due",
                          "declaration"):
                if self.currency_id.compare_amounts(line[field], 0.0) < 0:
                    problems.append(_(
                        "%(row)s: %(column)s must not be negative.",
                        row=label,
                        column=line._fields[field]._description_string(self.env)))
            if legal and not self.currency_id.is_zero(line.declaration):
                problems.append(_(
                    "%(row)s: sl. 6 is for natural persons only.", row=label))
            if self.currency_id.compare_amounts(line.assessed, 0.0) \
                    and not (line.assessed_ref or "").strip():
                problems.append(_(
                    "%(row)s: sl. 7 needs the č. j. of the decision.",
                    row=label))
        if legal and self.correction_ids:
            problems.append(_(
                "The příloha of corrections is for natural persons only."))
        additional = self.filing_type in ("D", "E")
        any_diff = any(
            not self.currency_id.is_zero(line.additional_diff)
            for line in self.line_ids)
        if additional and not self.discovery_date:
            problems.append(_(
                "A dodatečné vyúčtování needs the day its reasons were "
                "found (d_zjist)."))
        if additional and not any_diff:
            problems.append(_(
                "A dodatečné vyúčtování needs a difference in sl. 9."))
        if not additional and any_diff:
            problems.append(_(
                "sl. 9 is filled in a dodatečné vyúčtování only."))
        if self.return_deadline and not (
                self.date_from < self.return_deadline < self.date_to):
            problems.append(_(
                "The deadline of the return within the period (lh_odv) must "
                "lie inside the period."))
        for correction in self.correction_ids:
            if self.currency_id.is_zero(correction.amount):
                problems.append(_(
                    "A correction of the příloha has no amount."))
        if problems:
            raise UserError("\n".join(problems))
        return True

    def _veta_d(self):
        self.ensure_one()
        fmt = "%d.%m.%Y"
        attrs = {
            "dokument": "VD2", "k_uladis": "DPS",
            "dapdps_forma": self.filing_type,
            "c_drp": self.income_kind,
            "c_ufo_cil":
                self.company_id.l10n_cssk_tax_authority_id.submission_code,
            "zdobd_od": self.date_from.strftime(fmt),
            "zdobd_do": self.date_to.strftime(fmt),
            "k_rozl": (self.reason_code or "").strip() or None,
            "d_ins": self.event_date and self.event_date.strftime(fmt),
            "d_zjist": self.discovery_date
            and self.discovery_date.strftime(fmt),
            "lh_odv": self.return_deadline
            and self.return_deadline.strftime(fmt),
            "kc_dpsii01": _money(self.total_should_withhold),
            "kc_dpsii04": _money(self.total_paid),
            "kc_dpsii05": _money(self.balance),
        }
        return {k: v for k, v in attrs.items() if v not in (None, False, "")}

    def _veta_p(self):
        self.ensure_one()
        attrs = self.company_id._l10n_cz_epo_vetap()
        if attrs.get("email"):
            attrs.setdefault("sest_email", attrs["email"])
        return {k: v for k, v in attrs.items() if k in VETA_P_ATTRIBUTES}

    def _veta_o(self):
        """One row per month of the period; an empty cell is left out."""
        self.ensure_one()
        rows = []
        for line in self.line_ids.sorted("month"):
            row = {"mesic": str(line.month)}
            for field, attribute, _total in COLUMNS:
                if not self.currency_id.is_zero(line[field]):
                    row[attribute] = _money(line[field])
            if (line.assessed_ref or "").strip():
                row["cj_dpsi07"] = line.assessed_ref.strip()[:30]
            rows.append(row)
        return rows

    def _veta_s(self):
        self.ensure_one()
        # A total only for a column that has a cell: the portal's check
        # compares a written total with the sum of the written cells, and
        # reports "0.00" over twelve empty months as a difference (chyby
        # 2542, 2551, 2555, 2632).
        return {
            total: _money(sum(self.line_ids.mapped(field)))
            for field, _attribute, total in COLUMNS
            if any(not self.currency_id.is_zero(line[field])
                   for line in self.line_ids)}

    def _veta_r(self):
        """The reasons of a dodatečné vyúčtování, 72 characters a row."""
        self.ensure_one()
        text = " ".join((self.additional_reason or "").split())
        rows, order = [], 1
        while text:
            chunk, text = text[:72], text[72:]
            rows.append({"poradi": str(order), "kod_sekce": "D",
                         "t_prilohy": chunk})
            order += 1
        return rows

    def _veta_b(self):
        self.ensure_one()
        fmt = "%d.%m.%Y"
        rows = []
        for correction in self.correction_ids:
            row = {
                "rok_nespr": str(correction.wrong_year),
                "mesic_nespr": str(correction.wrong_month),
                "rok_opr": correction.fix_year and str(correction.fix_year),
                "mesic_opr": str(correction.fix_month),
                "kc_castka": _money(correction.amount),
                "d_dodsraz": correction.withheld_on
                and correction.withheld_on.strftime(fmt),
                "d_vracprepl": correction.refunded_on
                and correction.refunded_on.strftime(fmt),
            }
            rows.append({k: v for k, v in row.items() if v})
        return rows

    def _cssk_render_context(self):
        context = super()._cssk_render_context()
        context.update({
            "verze_pis": VERZE_PIS,
            "veta_d": self._veta_d(), "veta_p": self._veta_p(),
            "veta_o": self._veta_o(), "veta_s": self._veta_s(),
            "veta_r": self._veta_r() if self.filing_type in ("D", "E") else [],
            "veta_b": self._veta_b(),
        })
        return context

    def _render_xml(self):
        self.ensure_one()
        content = self.env["ir.qweb"]._render(
            "l10n_cz_withholding.dpsvd2", self._cssk_render_context())
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                + str(content).strip()).encode("utf-8")

    @api.model
    def _schema(self):
        return etree.XMLSchema(etree.parse(file_path(XSD_FILE)))

    def _validate_against_schema(self, xml_bytes):
        """The form has one structure for every period, so the schema is
        the module's file and not a record of a version."""
        self.ensure_one()
        try:
            self._schema().assertValid(etree.fromstring(xml_bytes))
        except etree.DocumentInvalid as exc:
            raise UserError(_(
                "The %(form)s XML failed schema validation:\n%(err)s",
                form=self.env._(self._cssk_form_label), err=exc)) from exc

    @api.model
    def _schema_digest(self):
        with open(file_path(XSD_FILE), "rb") as handle:
            return hashlib.md5(handle.read()).hexdigest()  # noqa: S324

    def action_download_xml(self):
        self.ensure_one()
        if not self.xml_attachment_id:
            raise UserError(_("Export the XML first."))
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content/%d?download=true" % self.xml_attachment_id.id,
            "target": "self",
        }

    def _xml_text(self):
        """The exported XML as text, for the tests."""
        self.ensure_one()
        return base64.b64decode(self.xml_attachment_id.datas).decode("utf-8")


class L10nCzWithholdingStatementLine(models.Model):
    _name = "l10n.cz.withholding.statement.line"
    _description = "Vyúčtování daně vybírané srážkou: měsíc"
    _order = "month"

    statement_id = fields.Many2one(
        "l10n.cz.withholding.statement", required=True, ondelete="cascade")
    currency_id = fields.Many2one(related="statement_id.currency_id")
    month = fields.Integer(string="Měsíc", required=True)
    month_name = fields.Char(compute="_compute_month_name")
    manual = fields.Boolean(
        string="Ručně",
        help="Keep this row as typed when the statement is computed again.")
    should_withhold = fields.Monetary(
        string="sl. 1 Mělo být sraženo",
        help="The tax that should have been withheld in the month under "
             "§ 38d odst. 1, 2 a 8, also where the tax office has already "
             "assessed it for direct payment. Proposed as what was "
             "withheld.")
    withheld = fields.Monetary(string="sl. 2 Bylo sraženo")
    early_due = fields.Monetary(
        string="sl. 3 Splatno ve lhůtě přiznání",
        help="The part of sl. 1 due by the deadline of a tax return filed "
             "within the period (§ 38d odst. 3 věta druhá).")
    declaration = fields.Monetary(
        string="sl. 6 Dodatečné prohlášení",
        help="Tax in sl. 1 that goes with a declaration made later "
             "(§ 38d odst. 4 písm. a), § 38k); natural persons only.")
    assessed_ref = fields.Char(string="sl. 7 č. j.", size=30)
    assessed = fields.Monetary(
        string="sl. 7 Předepsáno k přímé úhradě",
        help="Assessed by the tax office for direct payment for the period.")
    accounted = fields.Monetary(
        string="sl. 8a Vyúčtovaná částka", compute="_compute_accounted",
        store=True, help="sl. 1 − sl. 7.")
    additional_diff = fields.Monetary(
        string="sl. 9 Dodatečné vyúčtování",
        help="The difference against the statement filed before; a "
             "dodatečné vyúčtování only.")
    paid = fields.Monetary(
        string="sl. 10 Odvedeno",
        help="Actually paid for the month. Proposed by setting the "
             "payments on the account against the oldest tax first.")

    _month_uniq = models.Constraint(
        "UNIQUE (statement_id, month)", "One row per month.")
    _month_range = models.Constraint(
        "CHECK (month BETWEEN 1 AND 12)", "The month is 1 to 12.")

    @api.depends("month")
    def _compute_month_name(self):
        names = ("leden", "únor", "březen", "duben", "květen", "červen",
                 "červenec", "srpen", "září", "říjen", "listopad", "prosinec")
        for line in self:
            line.month_name = names[line.month - 1] \
                if 1 <= line.month <= 12 else ""

    @api.depends("should_withhold", "assessed")
    def _compute_accounted(self):
        for line in self:
            line.accounted = line.should_withhold - line.assessed

    def write(self, vals):
        locked = self.filtered(
            lambda l: l.statement_id.state in ("submitted", "legacy"))
        if locked:
            raise UserError(_(
                "%s is filed; reset it to draft to change its rows.",
                locked[0].statement_id.display_name))
        return super().write(vals)


class L10nCzWithholdingCorrection(models.Model):
    _name = "l10n.cz.withholding.correction"
    _description = "Vyúčtování daně vybírané srážkou: příloha oprav"
    _order = "wrong_year, wrong_month, id"

    statement_id = fields.Many2one(
        "l10n.cz.withholding.statement", required=True, ondelete="cascade")
    currency_id = fields.Many2one(related="statement_id.currency_id")
    wrong_year = fields.Integer(string="Rok chybné srážky", required=True)
    wrong_month = fields.Integer(string="Měsíc chybné srážky", required=True)
    fix_year = fields.Integer(string="Rok opravy")
    fix_month = fields.Integer(string="Měsíc opravy", required=True)
    amount = fields.Monetary(
        string="Částka opravy", required=True,
        help="The correction; with a minus the overpayment of tax withheld "
             "too high that was returned.")
    withheld_on = fields.Date(string="Dodatečně sraženo dne")
    refunded_on = fields.Date(string="Přeplatek vrácen dne")

    @api.constrains("wrong_month", "fix_month", "wrong_year", "fix_year")
    def _check_months(self):
        for rec in self:
            if not (1 <= rec.wrong_month <= 12 and 1 <= rec.fix_month <= 12):
                raise ValidationError(_("A month is 1 to 12."))
            if rec.fix_year and rec.fix_year < rec.wrong_year:
                raise ValidationError(_(
                    "The year of the correction cannot be before the year "
                    "of the wrong withholding."))
