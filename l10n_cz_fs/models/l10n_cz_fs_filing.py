# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Účetní závěrka as one document: the statements and the příloha in a PDF.

The sbírka listin takes the závěrka as a PDF (through the corporate tax
return, ``l10n_cz_dppo``, or filed with the rejstříkový soud directly). This
model puts the parts § 18 odst. 1 and 2 zákona o účetnictví name into one
record and prints them:

* the heading every závěrka must carry, § 18 odst. 3 písm. a) to f): name
  and seat, IČO and the register entry, legal form, the business, the
  rozvahový den, the moment it was compiled, and the podpisový záznam;
* the rozvaha and the výkaz zisku a ztráty as computed by this module, and
  the přehled o peněžních tocích and o změnách vlastního kapitálu where the
  unit compiles them;
* the příloha, § 39 vyhlášky č. 500/2002 Sb.: the heading again, and the
  texts only the unit can write, one field per písmeno of § 39 odst. 1.

"Jednotlivé položky v účetní závěrce se vykazují v celých tisících" (§ 4
odst. 9 of the decree), in millions for a unit with assets of 10 mld. and
more; "způsob vykazování … a označení měny účetnictví musí být uveden ve
všech částech účetní závěrky", so every part is headed with it.
"""

from decimal import ROUND_HALF_UP, Decimal

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

#: § 4 odst. 9: millions only from this much in assets (netto).
MILLIONS_FROM = 10_000_000_000

UNITS = {"thousand": 1000, "million": 1000000}

#: statement field -> (statement kind, heading printed over the part)
PARTS = (
    ("balance_sheet_id", "balance_sheet", "Rozvaha"),
    ("profit_loss_id", "profit_loss", "Výkaz zisku a ztráty"),
    ("cash_flow_id", "cash_flow", "Přehled o peněžních tocích"),
    ("equity_changes_id", "equity_changes",
     "Přehled o změnách vlastního kapitálu"),
)


def _scaled(value, unit):
    """Whole units, a half away from zero. Decimal: a float ``round`` of
    2500.0 / 1000 goes to the even neighbour and prints 2 instead of 3."""
    return int((Decimal(repr(round(value or 0.0, 2))) / unit).quantize(
        Decimal(1), rounding=ROUND_HALF_UP))


class L10nCzFsFiling(models.Model):
    _name = "l10n.cz.fs.filing"
    _description = "Účetní závěrka (rozvaha, výkaz zisku a ztráty, příloha)"
    _inherit = ["mail.thread"]
    _order = "date_to desc, id desc"
    _check_company_auto = True

    name = fields.Char(compute="_compute_name", store=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    date_from = fields.Date(string="Účetní období od", required=True)
    date_to = fields.Date(
        string="Rozvahový den", required=True,
        help="§ 18 odst. 3 písm. e) zákona o účetnictví: the day the "
             "závěrka is compiled as of; the last day of the period.")
    category = fields.Selection(
        [("micro", "Mikro účetní jednotka"),
         ("small", "Malá účetní jednotka"),
         ("medium", "Střední účetní jednotka"),
         ("large", "Velká účetní jednotka")],
        string="Kategorie účetní jednotky", required=True, default="micro",
        help="§ 1b zákona o účetnictví. Printed in the příloha. It does not "
             "choose what is printed: a medium or large unit owes more "
             "notes (§ 39b, § 39c of the decree), which go into "
             "'Další informace'.")
    units = fields.Selection(
        [("thousand", "v celých tisících"),
         ("million", "v celých milionech")],
        string="Způsob vykazování", required=True, default="thousand",
        help="§ 4 odst. 9 vyhlášky č. 500/2002 Sb.: whole thousands; "
             "millions only where total assets (netto) reach "
             "10 000 000 000.")

    balance_sheet_id = fields.Many2one(
        "cssk.fs.statement", string="Rozvaha", check_company=True,
        domain="[('company_id', '=', company_id), "
               "('statement_kind', '=', 'balance_sheet'), "
               "('country_id.code', '=', 'CZ')]", tracking=True)
    profit_loss_id = fields.Many2one(
        "cssk.fs.statement", string="Výkaz zisku a ztráty",
        check_company=True,
        domain="[('company_id', '=', company_id), "
               "('statement_kind', '=', 'profit_loss'), "
               "('country_id.code', '=', 'CZ')]", tracking=True)
    cash_flow_id = fields.Many2one(
        "cssk.fs.statement", string="Přehled o peněžních tocích",
        check_company=True,
        domain="[('company_id', '=', company_id), "
               "('statement_kind', '=', 'cash_flow'), "
               "('country_id.code', '=', 'CZ')]")
    equity_changes_id = fields.Many2one(
        "cssk.fs.statement", string="Přehled o změnách vlastního kapitálu",
        check_company=True,
        domain="[('company_id', '=', company_id), "
               "('statement_kind', '=', 'equity_changes'), "
               "('country_id.code', '=', 'CZ')]")

    # § 18 odst. 3 -----------------------------------------------------
    register_entry = fields.Char(
        string="Zápis ve veřejném rejstříku",
        compute="_compute_register_entry", store=True, readonly=False,
        help="§ 18 odst. 3 písm. b): the entry as printed on business "
             "papers, e.g. 'C 12345 vedená u Městského soudu v Praze'. "
             "Proposed from the company's Trade registry.")
    legal_form = fields.Char(
        string="Právní forma", compute="_compute_legal_form", store=True,
        readonly=False,
        help="§ 18 odst. 3 písm. c), e.g. 'společnost s ručením omezeným'.")
    in_liquidation = fields.Boolean(string="V likvidaci")
    business = fields.Text(
        string="Předmět podnikání",
        help="§ 18 odst. 3 písm. d): the business or other activity, or the "
             "purpose the unit was set up for.")
    compiled_on = fields.Date(
        string="Okamžik sestavení", default=fields.Date.context_today,
        help="§ 18 odst. 3 písm. f). The závěrka counts as compiled when "
             "the podpisový záznam is attached.")
    signatory = fields.Char(
        string="Podpisový záznam: jméno", compute="_compute_signatory",
        store=True, readonly=False,
        help="The member of the statutory body who signs. The PDF prints "
             "the name over a signature line; the signature itself is put "
             "on the document outside Odoo.")
    signatory_position = fields.Char(
        string="Podpisový záznam: funkce",
        compute="_compute_signatory_position",
        store=True, readonly=False)

    # § 39 odst. 1 -----------------------------------------------------
    note_valuation = fields.Text(
        string="Oceňování majetku a závazků",
        help="§ 39 odst. 1 písm. b) bod 1.")
    note_depreciation = fields.Text(
        string="Odpisy a opravné položky",
        help="§ 39 odst. 1 písm. b) bod 2: how adjustments of the value of "
             "assets are set.")
    note_currency = fields.Text(
        string="Přepočet cizích měn",
        help="§ 39 odst. 1 písm. b) bod 3.")
    note_fair_value = fields.Text(
        string="Reálná hodnota",
        help="§ 39 odst. 1 písm. b) bod 4 and písm. c): how fair value is "
             "set, the model and technique, the changes and derivatives.")
    note_policies = fields.Text(
        string="Obecné účetní zásady a odchylky",
        help="§ 39 odst. 1 písm. b): the principles and methods used, and "
             "departures from them with their effect.")
    note_long_term = fields.Text(
        string="Pohledávky a dluhy se splatností nad 5 let",
        help="§ 39 odst. 1 písm. d).")
    note_secured = fields.Text(
        string="Pohledávky a dluhy kryté věcnými zárukami",
        help="§ 39 odst. 1 písm. e), with the nature and form of the "
             "security.")
    note_officers = fields.Text(
        string="Zálohy, zápůjčky a úvěry členům orgánů",
        help="§ 39 odst. 1 písm. f).")
    note_extraordinary = fields.Text(
        string="Mimořádné položky výnosů a nákladů",
        help="§ 39 odst. 1 písm. g): items exceptional in size or origin.")
    note_off_balance = fields.Text(
        string="Závazkové vztahy nevykázané v rozvaze",
        help="§ 39 odst. 1 písm. h).")
    average_employees = fields.Float(
        string="Průměrný počet zaměstnanců", digits=(16, 2),
        help="§ 39 odst. 1 písm. i): the average over the period.")
    note_own_shares = fields.Text(
        string="Nabytí vlastních akcií nebo podílů",
        help="§ 39 odst. 2: small and micro units without a mandatory "
             "audit.")
    note_subsequent = fields.Text(
        string="Události po rozvahovém dni",
        help="§ 19 odst. 5 zákona o účetnictví: significant events between "
             "the rozvahový den and the moment the závěrka is compiled.")
    note_other = fields.Text(
        string="Další informace",
        help="Anything else the příloha owes: § 39 odst. 3 to 5, § 39a, "
             "§ 39b, § 39c of the decree, the going concern (§ 7 odst. 3 "
             "zákona).")

    pdf_attachment_id = fields.Many2one(
        "ir.attachment", string="PDF", readonly=True, copy=False)

    @api.depends("company_id", "date_to")
    def _compute_name(self):
        for rec in self:
            rec.name = _(
                "Účetní závěrka %(company)s k %(day)s",
                company=rec.company_id.name or "",
                day=rec.date_to.strftime("%d.%m.%Y") if rec.date_to else "")

    # One method per proposal: fields computed together are skipped
    # together as soon as one of them is given at creation, and a record
    # created with its legal form typed would get no register entry.
    @api.depends("company_id")
    def _compute_register_entry(self):
        for rec in self:
            company = rec.company_id
            rec.register_entry = company._fields.get("trade_registry") \
                and company.trade_registry or False

    @api.depends("company_id")
    def _compute_legal_form(self):
        for rec in self:
            company = rec.company_id
            person = company._fields.get("l10n_cssk_person_type_id") \
                and company.l10n_cssk_person_type_id
            rec.legal_form = person.display_name if person else False

    @api.depends("company_id")
    def _compute_signatory(self):
        for rec in self:
            company = rec.company_id
            first = company._fields.get(
                "l10n_cz_epo_signatory_first_name") \
                and company.l10n_cz_epo_signatory_first_name or ""
            last = company._fields.get("l10n_cz_epo_signatory_last_name") \
                and company.l10n_cz_epo_signatory_last_name or ""
            rec.signatory = " ".join(part for part in (first, last) if part) \
                or False

    @api.depends("company_id")
    def _compute_signatory_position(self):
        for rec in self:
            company = rec.company_id
            rec.signatory_position = company._fields.get(
                "l10n_cz_epo_signatory_position") \
                and company.l10n_cz_epo_signatory_position or False

    @api.onchange("balance_sheet_id")
    def _onchange_balance_sheet(self):
        if self.balance_sheet_id:
            self.date_from = self.balance_sheet_id.date_from
            self.date_to = self.balance_sheet_id.date_to

    @api.constrains("date_from", "date_to")
    def _check_dates(self):
        for rec in self:
            if rec.date_from and rec.date_to and rec.date_from > rec.date_to:
                raise ValidationError(_(
                    "The period of the účetní závěrka ends before it "
                    "starts."))

    # ------------------------------------------------------------------
    # What the PDF prints
    # ------------------------------------------------------------------
    def _parts(self):
        """``[(statement, heading)]`` of the linked statements, in order."""
        self.ensure_one()
        return [(self[field], heading)
                for field, _kind, heading in PARTS if self[field]]

    def _units_label(self):
        """The heading every part carries (§ 4 odst. 9)."""
        self.ensure_one()
        return "%s %s" % (
            dict(self._fields["units"]._description_selection(self.env))[
                self.units], self.currency_id.name or "")

    def _rows(self, statement):
        """The rows of one statement, scaled, split where the form splits.

        ``[{"title", "columns", "rows": [{"name", "level", "values"}]}]``.
        The rozvaha is two tables: AKTIVA with Brutto, Korekce, Netto and
        the netto of the minulé období, PASIVA with the běžné and the minulé
        období. Every other statement is one table of two columns.
        """
        self.ensure_one()
        unit = UNITS[self.units]
        lines = statement.line_ids.sorted(lambda l: (l.sequence, l.id))

        def two(line):
            return [_scaled(line.current_value, unit),
                    _scaled(line.prior_value, unit)]

        if statement.statement_kind != "balance_sheet":
            return [{"title": False,
                     "columns": ["Běžné období", "Minulé období"],
                     "rows": [{"name": l.name, "level": l.level,
                               "values": two(l)} for l in lines]}]
        codes = lines.mapped("code")
        split = codes.index("PASIVA") if "PASIVA" in codes else len(codes)
        assets, liabilities = lines[:split], lines[split:]
        return [
            {"title": "AKTIVA",
             "columns": ["Brutto", "Korekce", "Netto", "Minulé období netto"],
             "rows": [{"name": l.name, "level": l.level, "values": [
                 _scaled(l.gross_value, unit),
                 _scaled(l.correction_value, unit),
                 _scaled(l.current_value, unit),
                 _scaled(l.prior_value, unit)]} for l in assets]},
            {"title": "PASIVA",
             "columns": ["Běžné období", "Minulé období"],
             "rows": [{"name": l.name, "level": l.level, "values": two(l)}
                      for l in liabilities]},
        ]

    def _notes(self):
        """``[(heading, text)]`` of the příloha texts that were written."""
        self.ensure_one()
        notes = []
        for name in ("note_policies", "note_valuation", "note_depreciation",
                     "note_currency", "note_fair_value", "note_long_term",
                     "note_secured", "note_officers", "note_extraordinary",
                     "note_off_balance", "note_own_shares", "note_subsequent",
                     "note_other"):
            if (self[name] or "").strip():
                notes.append((self._fields[name].string, self[name]))
        return notes

    # ------------------------------------------------------------------
    # Checks and the PDF
    # ------------------------------------------------------------------
    def _check_printable(self):
        """Refuse a document that is not a závěrka: § 18 odst. 1 makes the
        rozvaha, the výkaz zisku a ztráty and the příloha one whole, and
        odst. 3 lists what it must carry."""
        self.ensure_one()
        problems = []
        if self.company_id.account_fiscal_country_id.code != "CZ":
            problems.append(_("The company does not keep Czech accounts."))
        if not self.balance_sheet_id or not self.profit_loss_id:
            problems.append(_(
                "Link the Rozvaha and the Výkaz zisku a ztráty: the "
                "závěrka is one whole (§ 18 odst. 1)."))
        for statement, heading in self._parts():
            if statement.state == "draft" or not statement.line_ids:
                problems.append(_(
                    "%(part)s is not computed.", part=heading))
            if (statement.date_from, statement.date_to) != (
                    self.date_from, self.date_to):
                problems.append(_(
                    "%(part)s is for %(sfrom)s – %(sto)s, the závěrka for "
                    "%(dfrom)s – %(dto)s.", part=heading,
                    sfrom=statement.date_from, sto=statement.date_to,
                    dfrom=self.date_from, dto=self.date_to))
        company = self.company_id
        missing = [label for label, value in (
            (_("the seat (street, city)"), company.street and company.city),
            (_("the IČO"), company.company_registry),
            (_("Právní forma"), self.legal_form),
            (_("Předmět podnikání"), (self.business or "").strip()),
            (_("Okamžik sestavení"), self.compiled_on),
            (_("Podpisový záznam: jméno"), self.signatory),
        ) if not value]
        if missing:
            problems.append(_(
                "§ 18 odst. 3 zákona o účetnictví asks for: %(missing)s.",
                missing=", ".join(missing)))
        if self.compiled_on and self.date_to \
                and self.compiled_on < self.date_to:
            problems.append(_(
                "The závěrka cannot be compiled before the rozvahový den."))
        if self.units == "million" and self.balance_sheet_id:
            total = self.balance_sheet_id.line_ids.filtered(
                lambda l: l.code == "AKTIVA")[:1].current_value
            if total < MILLIONS_FROM:
                problems.append(_(
                    "Whole millions are for a unit with total assets "
                    "(netto) of at least 10 000 000 000 (§ 4 odst. 9 "
                    "vyhlášky č. 500/2002 Sb.)."))
        if problems:
            raise UserError("\n".join(problems))

    def _balance_difference(self):
        """AKTIVA − PASIVA of the linked rozvaha as printed, or 0."""
        self.ensure_one()
        unit = UNITS[self.units]
        by_code = {l.code: l for l in self.balance_sheet_id.line_ids}
        if "AKTIVA" not in by_code or "PASIVA" not in by_code:
            return 0
        return (_scaled(by_code["AKTIVA"].current_value, unit)
                - _scaled(by_code["PASIVA"].current_value, unit))

    def action_print_pdf(self):
        """Render the závěrka and keep the PDF on the record."""
        self.ensure_one()
        self._check_printable()
        if self._balance_difference():
            raise UserError(_(
                "AKTIVA and PASIVA of the linked Rozvaha differ. A závěrka "
                "that does not balance is not printed; see the Rozvaha."))
        report = self.env.ref("l10n_cz_fs.action_report_l10n_cz_fs_filing")
        pdf, _ext = report._render_qweb_pdf(report.report_name, self.ids)
        if self.pdf_attachment_id:
            self.pdf_attachment_id.unlink()
        self.pdf_attachment_id = self.env["ir.attachment"].create({
            "name": "ucetni_zaverka_%s_%s.pdf" % (
                self.company_id.company_registry or self.company_id.id,
                self.date_to.strftime("%Y%m%d")),
            "type": "binary", "raw": pdf, "mimetype": "application/pdf",
            "res_model": self._name, "res_id": self.id,
        })
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content/%d?download=true" % self.pdf_attachment_id.id,
            "target": "self",
        }
