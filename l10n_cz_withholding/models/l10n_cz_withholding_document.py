# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The two forms a payer files for ONE payee and ONE payment.

``DPSHL1`` Oznámení o příjmech plynoucích do zahraničí (§ 38da zákona
č. 586/1992 Sb., tiskopis 25 5478): income from Czech sources paid to a
tax non-resident from which tax is withheld at the special rate, and a
licence fee, dividend or interest that is exempt or that a treaty leaves to
the other state. Due "ve lhůtě pro odvedení daně" for taxed income and by
31 January of the next year for the exempt (odst. 2).

``DPSZD1`` Hlášení plátce daně o provedení srážky zajištění daně (§ 38e
odst. 6, tiskopis 25 5477): tax secured from income of a non-resident
outside the EU and the EEA that is NOT taxed by withholding. Filed
"současně s platbou zajištění daně", by the end of the month after the one
the securing was due in.

Neither has a period or a table: the věta of the form IS the payment. So
there is nothing to compute from the ledger; the document is filled from
the payee's contact, optionally from a vendor bill, and the amounts the
act derives from each other are proposed and can be typed over.
"""

import base64
import hashlib
import math

from lxml import etree

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import file_path
from odoo.tools.translate import LazyTranslate

from odoo.addons.l10n_cssk_core.public_holidays import next_working_day

_lt = LazyTranslate(__name__)

DATE_FORMAT = "%d.%m.%Y"

#: VetaP of DPSHL1 and DPSZD1, the same list in both XSDs. The shared filer
#: block also carries attributes of other forms (c_ufo, c_telef, email,
#: titul) that these two lack.
VETA_P_ATTRIBUTES = frozenset((
    "c_obce", "c_orient", "c_pop", "c_pracufo", "dic", "jmeno", "naz_obce",
    "opr_jmeno", "opr_postaveni", "opr_prijmeni", "prijmeni", "psc",
    "sest_email", "sest_jmeno", "sest_prijmeni", "sest_telef", "sest_titul",
    "typ_ds", "ulice", "zast_dat_nar", "zast_ev_cislo", "zast_ic",
    "zast_jmeno", "zast_kod", "zast_nazev", "zast_prijmeni", "zast_typ",
    "zkrobchjm",
))

NOTICE_TYPES = [("R", "R – řádné"), ("N", "N – následné")]

#: Číselník EPO ``k_rozl_prij`` (DPS - kódy rozlišení příjmů dle § 22
#: odst. 1), read 2026-11-26: c_druh_prij -> (label, k_rozl_prij). Codes 14
#: to 16 are valid from 1. 4. 2019.
INCOME_TYPES = {
    "1": ("příjmy ze služeb (§ 22 odst. 1 písm. c)", "7"),
    "2": ("příjmy z nezávislé činnosti (písm. f) bod 1)", "7"),
    "3": ("příjmy sportovců a umělců (písm. f) bod 2)", "17"),
    "4": ("odměny člena orgánů PO (písm. g) bod 6)", "16"),
    "5": ("licenční poplatky – průmyslové (písm. g) bod 1)", "12"),
    "6": ("licenční poplatky – kulturní (písm. g) bod 2)", "12"),
    "7": ("licenční poplatky – užívání movité věci (písm. g) bod 5)", "12"),
    "8": ("dividendy (písm. g) bod 3)", "10"),
    "9": ("úroky (písm. g) bod 4)", "11"),
    "10": ("výhry (písm. g) bod 8)", "21"),
    "11": ("sankce ze závazkových vztahů (písm. g) bod 12)", "21"),
    "12": ("příjmy ze svěřenského fondu (písm. g) bod 13)", "21"),
    "13": ("bezúplatné příjmy (písm. g) bod 14)", "21"),
    "14": ("bezúplatný převod nemovitých věcí (písm. d)", "13"),
    "15": ("bezúplatný převod podílů v obchodních korporacích (písm. h)",
           "13"),
    "16": ("bezúplatný převod obchodního závodu (písm. i)", "13"),
}
#: § 38da odst. 1: the exempt income that is notified all the same.
EXEMPT_NOTIFIED_TYPES = frozenset(("5", "6", "7", "8", "9"))
#: § 38da odst. 5 písm. a): exempt interest of a month up to this is not
#: notified.
EXEMPT_INTEREST_LIMIT = 300000.0

PAYEE_TYPES = [
    ("01", "01 – fyzická osoba"),
    ("02", "02 – obchodní společnost"),
    ("03", "03 – sdružení"),
    ("04", "04 – jiná právnická osoba"),
    ("05", "05 – státní nebo mezinárodní organizace"),
    ("06", "06 – ostatní"),
]

#: § 38e odst. 1 a 2: no securing from a resident of a member state of the
#: European Union or of another state of the European Economic Area.
EEA_COUNTRY_CODES = frozenset((
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR",
    "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK",
    "SI", "ES", "SE", "IS", "LI", "NO",
))
#: Sazba zajištění daně: the code of the form -> the rate, where it is one.
SECURING_RATES = {"A": 1.0, "B": 10.0, "E": 0.0}


def _money(value):
    return "%.2f" % (value or 0.0)


def _whole(value):
    return "%d" % round(value or 0.0)


def _day(value):
    return value.strftime(DATE_FORMAT) if value else None


def _is_whole(value):
    """Whether an amount the form takes in whole crowns is one. The export
    must not round what the act has rounded one way only."""
    return abs((value or 0.0) - round(value or 0.0)) < 1e-6


def _filled(attrs):
    return {k: v for k, v in attrs.items() if v not in (None, False, "")}


class L10nCzWithholdingDocument(models.AbstractModel):
    _name = "l10n.cz.withholding.document"
    _description = "Podání plátce daně za jednoho poplatníka"
    _inherit = ["mail.thread", "cssk.statutory.submission.mixin"]
    _check_company_auto = True

    #: Set by the form: the XSD in data/, the QWeb template, the structure
    #: version pinned in data/SCHEMA_VERSION and the prefix of the name.
    _l10n_cz_xsd_file = None
    _l10n_cz_template = None
    _l10n_cz_verze_pis = None
    _l10n_cz_form_code = None

    name = fields.Char(compute="_compute_name", store=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        related="company_id.currency_id", string="Company Currency")
    state = fields.Selection(
        [("draft", "Draft"), ("preview", "Checked"), ("exported", "Exported"),
         ("submitted", "Submitted"), ("legacy", "Historical filing")],
        default="draft", required=True, tracking=True, copy=False)
    xml_attachment_id = fields.Many2one(
        "ir.attachment", string="XML", readonly=True, copy=False)
    notice_type = fields.Selection(
        NOTICE_TYPES, string="Typ", required=True, default="R")
    discovery_date = fields.Date(
        string="Důvody zjištěny dne",
        help="For a následné podání: the day the reasons for it were found.")
    note = fields.Char(
        string="Poznámka", size=75,
        help="A následné podání names the one it follows (for instance by "
             "its date) and why.")
    move_id = fields.Many2one(
        "account.move", string="Vendor Bill", check_company=True,
        domain="[('move_type', 'in', ('in_invoice', 'in_refund')), "
               "('state', '=', 'posted')]",
        help="The bill the income was booked by. Choosing it fills the "
             "payee, the currency and the amounts as a proposal.")
    partner_id = fields.Many2one(
        "res.partner", string="Poplatník", check_company=True,
        help="Choosing a contact fills the payee's name, address and "
             "identification below; what the form files is what is below.")
    payee_is_person = fields.Boolean(string="Fyzická osoba")
    payee_last_name = fields.Char(string="Příjmení", size=36)
    payee_first_name = fields.Char(string="Jméno", size=20)
    payee_company_name = fields.Char(string="Název právnické osoby", size=45)
    payee_birth_date = fields.Date(string="Datum narození")
    payee_tax_id = fields.Char(
        string="Daňová identifikace ve státě rezidence", size=20)
    payee_city = fields.Char(string="Obec", size=45)
    payee_zip = fields.Char(string="PSČ (ZIP)", size=10)
    payee_street = fields.Char(string="Ulice, č. p. / č. o.", size=38)
    residence_country_id = fields.Many2one(
        "res.country", string="Stát daňové rezidence")

    # ------------------------------------------------------------------
    def _payee_label(self):
        self.ensure_one()
        if self.payee_is_person:
            return " ".join(filter(None, (
                self.payee_first_name, self.payee_last_name)))
        return self.payee_company_name or ""

    def _name_date(self):
        """The date the name of the document carries."""
        return False

    def _name_depends(self):
        return ()

    @api.depends(lambda self: (
        "payee_is_person", "payee_first_name", "payee_last_name",
        "payee_company_name", "notice_type") + tuple(self._name_depends()))
    def _compute_name(self):
        for rec in self:
            day = rec._name_date()
            rec.name = " ".join(filter(None, (
                rec._l10n_cz_form_code,
                rec._payee_label(),
                day and day.strftime("%Y-%m-%d"),
                "(N)" if rec.notice_type == "N" else "")))

    @api.onchange("partner_id")
    def _onchange_partner_id(self):
        for rec in self:
            partner = rec.partner_id
            if not partner:
                continue
            rec.update(rec._payee_values(partner))

    def _payee_values(self, partner):
        """What a contact gives the form. Clipped to what the XSD takes."""
        person = not partner.is_company
        first, _sep, last = (partner.name or "").strip().rpartition(" ")
        street = " ".join(filter(None, (partner.street, partner.street2)))
        return {
            "payee_is_person": person,
            "payee_first_name": first[:20] if person else False,
            "payee_last_name": (last or partner.name or "")[:36]
            if person else False,
            "payee_company_name":
                False if person else (partner.name or "")[:45],
            "payee_tax_id": (partner.vat or "")[:20] or False,
            "payee_city": (partner.city or "")[:45] or False,
            "payee_zip": (partner.zip or "")[:10] or False,
            "payee_street": street[:38] or False,
            "residence_country_id": partner.country_id.id,
        }

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------
    def _problems(self):
        """The critical checks of the structure description that the XSD
        cannot see, as a list of messages."""
        self.ensure_one()
        # The company's master data (the tax office this form files with as
        # c_ufo_cil, the DIČ) are the blocking items of the readiness panel,
        # asked here so the check names them before the payee's data.
        problems = [item["message"] for item in self._cssk_readiness_issues()
                    if item["blocking"]]
        if self.payee_is_person:
            if not (self.payee_last_name and self.payee_first_name):
                problems.append(_(
                    "A natural person needs both the first name and the "
                    "surname."))
        elif not self.payee_company_name:
            problems.append(_("The payee has no name."))
        if not self.residence_country_id:
            problems.append(_(
                "The state of tax residence is missing (k_stat_dr)."))
        if not self.payee_city:
            problems.append(_("The payee's address has no town."))
        if self.notice_type == "N" and not (self.note or "").strip():
            problems.append(_(
                "A následné podání says in the poznámka which filing it "
                "follows and why."))
        return problems

    def _cssk_check_kontroly(self):
        self.ensure_one()
        problems = self._problems()
        if problems:
            raise UserError("\n".join(problems))
        return True

    def action_check(self):
        """Run the checks without exporting; a document that passes is
        ready for export."""
        for rec in self:
            rec._cssk_check_not_legacy(_("checked"))
            rec._ensure_not_submitted()
            rec._cssk_check_kontroly()
            if rec.state == "draft":
                rec._cssk_workflow_write({"state": "preview"})
        return True

    def action_export_xml(self):
        self.ensure_one()
        if self.state == "draft":
            # Nothing is computed here, so there is no step a draft waits
            # for: the checks of the export are the same ones.
            self.action_check()
        return super().action_export_xml()

    def _veta_p(self):
        self.ensure_one()
        attrs = self.company_id._l10n_cz_epo_vetap()
        if attrs.get("email"):
            attrs.setdefault("sest_email", attrs["email"])
        return {k: v for k, v in attrs.items() if k in VETA_P_ATTRIBUTES}

    def _payee_name_attrs(self):
        self.ensure_one()
        if self.payee_is_person:
            return {"prijmeni_popl": self.payee_last_name,
                    "jmeno_popl": self.payee_first_name}
        return {"obch_jm_popl": self.payee_company_name}

    def _payee_address_attrs(self):
        self.ensure_one()
        return {
            "naz_obce_popl": self.payee_city, "psc_popl": self.payee_zip,
            "ulice_c_popl": self.payee_street,
            "k_stat_dr": self.residence_country_id.code,
        }

    def _cssk_render_context(self):
        context = super()._cssk_render_context()
        context.update({
            "verze_pis": self._l10n_cz_verze_pis,
            "veta_p": self._veta_p(),
        })
        return context

    def _render_xml(self):
        self.ensure_one()
        content = self.env["ir.qweb"]._render(
            self._l10n_cz_template, self._cssk_render_context())
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                + str(content).strip()).encode("utf-8")

    @api.model
    def _schema(self):
        return etree.XMLSchema(etree.parse(file_path(self._l10n_cz_xsd_file)))

    def _validate_against_schema(self, xml_bytes):
        """One structure for every period, as with the other EPO forms: the
        schema is the module's file and not a record of a version."""
        self.ensure_one()
        try:
            self._schema().assertValid(etree.fromstring(xml_bytes))
        except etree.DocumentInvalid as exc:
            raise UserError(_(
                "The %(form)s XML failed schema validation:\n%(err)s",
                form=self.env._(self._cssk_form_label), err=exc)) from exc

    @api.model
    def _schema_digest(self):
        with open(file_path(self._l10n_cz_xsd_file), "rb") as handle:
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

    def action_create_amendment(self):
        """A následné podání: a copy that says so."""
        action = super().action_create_amendment()
        self.browse(action["res_id"]).notice_type = "N"
        return action

    def write(self, vals):
        locked = self.filtered(lambda r: r.state == "submitted")
        business = set(vals) - self._workflow_fields()
        if locked and business:
            raise UserError(_(
                "%s is filed; reset it to draft to change it.",
                locked[0].display_name))
        return super().write(vals)

    @api.model
    def _workflow_fields(self):
        """What the workflow, the chatter and the stored computes write on a
        filed document."""
        return {
            "state", "xml_attachment_id", "submitted_attachment_id",
            "filed_history_ids", "submitted_date", "submission_reference",
            "cssk_export_warnings", "name", "legacy",
            "message_main_attachment_id", "message_follower_ids",
            "message_ids", "activity_ids",
        }


class L10nCzWithholdingNotice(models.Model):
    _name = "l10n.cz.withholding.notice"
    _description = "Oznámení o příjmech plynoucích do zahraničí (DPSHL1)"
    _inherit = "l10n.cz.withholding.document"
    _order = "payment_date desc, id desc"

    _cssk_form_label = _lt("Oznámení o příjmech plynoucích do zahraničí")
    _cssk_xml_name_fallback = "dpshl1"
    _l10n_cz_xsd_file = "l10n_cz_withholding/data/dpshl1_epo2.xsd"
    _l10n_cz_template = "l10n_cz_withholding.dpshl1"
    #: Pinned in data/SCHEMA_VERSION; a test compares the two.
    _l10n_cz_verze_pis = "02.02.02"
    _l10n_cz_form_code = "DPSHL1"

    original_return_id = fields.Many2one(
        "l10n.cz.withholding.notice", string="Původní oznámení",
        copy=False, check_company=True)
    payee_type = fields.Selection(
        PAYEE_TYPES, string="Typ poplatníka", required=True, default="02")
    birth_place = fields.Char(string="Místo narození", size=35)
    birth_country_id = fields.Many2one("res.country", string="Stát narození")
    tax_id_type = fields.Selection(
        [("D", "D – DIČ"), ("R", "R – RČ"), ("S", "S – sociální pojištění"),
         ("J", "J – jiné")], string="Typ daňové identifikace")
    tax_id_country_id = fields.Many2one(
        "res.country", string="Stát vydávající daňovou identifikaci")
    address_type = fields.Selection(
        [("01", "01 – bydliště"), ("02", "02 – sídlo"),
         ("03", "03 – nespecifikováno")],
        string="Typ adresy", required=True, default="02")
    income_type = fields.Selection(
        [(code, "%s – %s" % (code, label))
         for code, (label, _kind) in INCOME_TYPES.items()],
        string="Druh příjmu", required=True, default="1",
        help="ř. 20: the source of the income under § 22 odst. 1. One "
             "oznámení for each kind of income.")
    income_kind_code = fields.Char(
        string="Kód rozlišení příjmu", compute="_compute_income_kind_code",
        help="ř. 21, given by the druh příjmu.")
    tax_rate = fields.Float(
        string="Sazba daně (%)", digits=(5, 1), default=15.0,
        help="ř. 22: the rate of § 36 as a treaty changes it. 0 for a "
             "dividend, interest or licence fee that is exempt or that a "
             "treaty leaves to the other state; the form then calls the "
             "income osvobozený.")
    is_exempt = fields.Boolean(compute="_compute_is_exempt")
    payment_way = fields.Selection(
        [("U", "U – úhrada poplatníkovi"), ("Z", "Z – zaúčtování závazku")],
        string="Způsob úhrady", required=True, default="U")
    payment_date = fields.Date(
        string="Datum úhrady / zaúčtování", required=True,
        default=fields.Date.context_today,
        help="ř. 23. For exempt income the form takes the year alone; it "
             "is taken from this date.")
    income_currency_id = fields.Many2one(
        "res.currency", string="Měna", required=True,
        default=lambda self: self.env.company.currency_id,
        help="ř. 25: the currency the payee was paid in.")
    income_amount = fields.Float(
        string="Hrubý příjem", digits=(16, 2),
        help="The income before the tax, in the currency of the payment "
             "(ř. 31 where that is not the crown).")
    exchange_rate = fields.Float(
        string="Kurz", digits=(7, 3),
        compute="_compute_exchange_rate", store=True, readonly=False,
        help="ř. 26: crowns for one unit of the currency (§ 38). Proposed "
             "from the rates kept in Odoo for the date.")
    tax_base = fields.Monetary(
        string="ř. 27 Základ daně",
        compute="_compute_tax_base", store=True, readonly=False,
        help="In crowns, rounded down to whole crowns (§ 36 odst. 3). For "
             "exempt income the gross amount. Type it over where the act "
             "rounds otherwise: a dividend of a share that is a security "
             "is rounded to haléře.")
    gross_income = fields.Monetary(
        string="ř. 27a Zdanitelný příjem",
        help="Only for income whose base is raised by povinné pojistné "
             "(§ 6 odst. 12 a 15).")
    insurance = fields.Monetary(string="ř. 27b Povinné pojistné")
    tax_withheld = fields.Monetary(
        string="ř. 28 Daň",
        compute="_compute_tax_withheld", store=True, readonly=False,
        help="In whole crowns, rounded down (§ 36 odst. 3).")
    amount_paid = fields.Float(
        string="ř. 24 Částka", digits=(16, 2),
        compute="_compute_amount_paid", store=True, readonly=False,
        help="In the currency of the payment: what was paid to the "
             "non-resident after the tax, or the liability booked, tax "
             "included.")
    withholding_date = fields.Date(
        string="ř. 29 Datum povinnosti daň srazit",
        compute="_compute_withholding_date", store=True, readonly=False,
        help="§ 38d odst. 1 a 2: at the payment, at the latest the day the "
             "payer has to book the debt. Proposed as the date of the "
             "payment or of the booking.")
    due_date = fields.Date(
        string="ř. 29a Datum splatnosti",
        compute="_compute_due_date", store=True, readonly=False,
        help="§ 38d odst. 3: the end of the month after the one the tax "
             "was to be withheld in. Also the deadline of this oznámení "
             "(§ 38da odst. 2).")
    filing_deadline = fields.Date(
        string="Lhůta oznámení", compute="_compute_filing_deadline",
        help="§ 38da odst. 2: with the tax for taxed income; 31 January of "
             "the next year for exempt income. A Saturday, a Sunday or a "
             "svátek moves it to the next working day (§ 33 odst. 4 "
             "daňového řádu).")
    payment_ids = fields.One2many(
        "l10n.cz.withholding.notice.payment", "notice_id",
        string="Informace o úhradě",
        help="ř. 32 to 34: the payments of the tax to the tax office. Not "
             "filled for exempt income.")

    def _name_date(self):
        return self.payment_date

    def _name_depends(self):
        return ("payment_date",)

    @api.depends("income_type")
    def _compute_income_kind_code(self):
        for rec in self:
            rec.income_kind_code = INCOME_TYPES.get(
                rec.income_type, ("", ""))[1]

    @api.depends("tax_rate")
    def _compute_is_exempt(self):
        for rec in self:
            rec.is_exempt = not rec.tax_rate

    @api.depends("income_currency_id", "payment_date", "company_id")
    def _compute_exchange_rate(self):
        for rec in self:
            currency = rec.income_currency_id
            company = rec.company_id
            if not currency or currency == company.currency_id:
                rec.exchange_rate = 1.0
                continue
            rec.exchange_rate = currency._convert(
                1.0, company.currency_id, company,
                rec.payment_date or fields.Date.context_today(rec),
                round=False)

    def _income_in_crowns(self):
        self.ensure_one()
        return (self.income_amount or 0.0) * (self.exchange_rate or 0.0)

    @api.depends("income_amount", "exchange_rate")
    def _compute_tax_base(self):
        for rec in self:
            rec.tax_base = math.floor(rec._income_in_crowns() + 1e-6)

    @api.depends("tax_base", "tax_rate")
    def _compute_tax_withheld(self):
        for rec in self:
            rec.tax_withheld = math.floor(
                (rec.tax_base or 0.0) * (rec.tax_rate or 0.0) / 100.0 + 1e-6)

    @api.depends("income_amount", "tax_withheld", "exchange_rate",
                 "payment_way")
    def _compute_amount_paid(self):
        for rec in self:
            amount = rec.income_amount or 0.0
            if rec.payment_way == "U" and rec.exchange_rate:
                amount -= (rec.tax_withheld or 0.0) / rec.exchange_rate
            rec.amount_paid = round(amount, 2)

    @api.depends("payment_date")
    def _compute_withholding_date(self):
        for rec in self:
            rec.withholding_date = rec.payment_date

    @api.depends("withholding_date", "payment_date")
    def _compute_due_date(self):
        for rec in self:
            day = rec.withholding_date or rec.payment_date
            rec.due_date = day and fields.Date.end_of(
                fields.Date.add(day, months=1), "month")

    @api.depends("due_date", "payment_date", "tax_rate")
    def _compute_filing_deadline(self):
        # The last day of the lhůta moves off a Saturday, a Sunday or a
        # svátek (§ 33 odst. 4 daňového řádu). ř. 29a keeps the statutory
        # splatnost as § 38d odst. 3 states it; only the deadline shown moves.
        for rec in self:
            if rec.tax_rate or not rec.payment_date:
                deadline = rec.due_date
            else:
                deadline = rec.payment_date.replace(
                    year=rec.payment_date.year + 1, month=1, day=31)
            rec.filing_deadline = next_working_day(deadline, "CZ")

    def _payee_values(self, partner):
        values = super()._payee_values(partner)
        person = values["payee_is_person"]
        values.update({
            "payee_type": "01" if person else "02",
            "address_type": "01" if person else "02",
            "tax_id_type": "D" if values["payee_tax_id"] else False,
            "tax_id_country_id":
                partner.country_id.id if values["payee_tax_id"] else False,
        })
        return values

    @api.onchange("payee_type")
    def _onchange_payee_type(self):
        for rec in self:
            rec.payee_is_person = rec.payee_type == "01"

    @api.model_create_multi
    def create(self, vals_list):
        # The typ poplatníka says whether the payee is a natural person;
        # the flag the shared fields hang on follows it.
        vals_list = [
            dict(vals, payee_is_person=vals["payee_type"] == "01")
            if "payee_type" in vals else vals for vals in vals_list]
        return super().create(vals_list)

    def write(self, vals):
        if "payee_type" in vals:
            vals = dict(vals, payee_is_person=vals["payee_type"] == "01")
        return super().write(vals)

    @api.onchange("move_id")
    def _onchange_move_id(self):
        for rec in self:
            move = rec.move_id
            if not move:
                continue
            partner = move.partner_id.commercial_partner_id
            rec.partner_id = partner
            rec.update(rec._payee_values(partner))
            rec.update({
                "payment_way": "Z",
                "payment_date": move.date,
                "income_currency_id": move.currency_id.id,
                "income_amount": move.amount_untaxed,
            })

    def _problems(self):
        problems = super()._problems()
        currency = self.currency_id
        today = fields.Date.context_today(self)
        if self.payee_is_person != (self.payee_type == "01"):
            problems.append(_(
                "The typ poplatníka and the name disagree on whether the "
                "payee is a natural person."))
        if self.payee_is_person and not (
                self.payee_birth_date or self.payee_tax_id):
            problems.append(_(
                "A natural person needs the date of birth or the tax "
                "identification of the state of residence."))
        if not 0.0 <= self.tax_rate <= 100.0:
            problems.append(_("The rate is between 0 and 100."))
        year = self.payment_date.year
        if year < (2021 if self.is_exempt else 2014):
            problems.append(_(
                "The form takes a date from 2014 on, and a year alone from "
                "2021 on."))
        if self.payment_date > today:
            problems.append(_("The date of the payment is in the future."))
        if self.is_exempt and self.income_type not in EXEMPT_NOTIFIED_TYPES:
            problems.append(_(
                "Exempt income is notified only where it is a licence fee, "
                "a dividend or interest (§ 38da odst. 1)."))
        if self.is_exempt and not currency.is_zero(self.tax_withheld):
            problems.append(_("Exempt income carries no tax."))
        if self.is_exempt and self.payment_ids:
            problems.append(_(
                "The payments to the tax office (ř. 32 to 34) are not "
                "filled for exempt income."))
        for label, value in (
                (_("ř. 24"), self.amount_paid),
                (_("ř. 27"), self.tax_base),
                (_("ř. 27a"), self.gross_income),
                (_("ř. 27b"), self.insurance),
                (_("ř. 28"), self.tax_withheld),
                (_("the income"), self.income_amount)):
            if currency.compare_amounts(value or 0.0, 0.0) < 0:
                problems.append(_(
                    "%(row)s must not be negative.", row=label))
        if currency.is_zero(self.tax_base):
            problems.append(_("The tax base (ř. 27) is empty."))
        for label, value in ((_("ř. 27b"), self.insurance),
                             (_("ř. 28"), self.tax_withheld)):
            if not _is_whole(value):
                problems.append(_(
                    "%(row)s is in whole crowns.", row=label))
        if not self.is_exempt and not self.withholding_date:
            problems.append(_(
                "The day the tax was to be withheld (ř. 29) is missing."))
        foreign = self.income_currency_id != currency
        if foreign and not self.exchange_rate:
            problems.append(_(
                "A payment in a foreign currency needs its rate (ř. 26)."))
        if self.exchange_rate >= 10000.0:
            problems.append(_(
                "The rate (ř. 26) is for ONE unit of the currency and the "
                "form takes four digits before the decimal point."))
        if self.notice_type == "N" and not self.discovery_date:
            problems.append(_(
                "A následné oznámení needs the day its reasons were found "
                "(d_zjist)."))
        for payment in self.payment_ids:
            if currency.compare_amounts(payment.amount, 0.0) <= 0:
                problems.append(_(
                    "A payment to the tax office has no amount."))
            elif not _is_whole(payment.amount):
                problems.append(_(
                    "A payment to the tax office (ř. 33) is in whole "
                    "crowns."))
        return problems

    def _exempt_interest_note(self):
        """§ 38da odst. 5 písm. a), for the form's warning: exempt interest
        of a month up to 300 000 Kč is not notified at all."""
        self.ensure_one()
        return (
            self.is_exempt and self.income_type == "9"
            and self.currency_id.compare_amounts(
                self.tax_base, EXEMPT_INTEREST_LIMIT) <= 0)

    def _veta_d(self):
        self.ensure_one()
        return _filled({
            "k_uladis": "DPS", "dokument": "HL1",
            "c_ufo_cil":
                self.company_id.l10n_cssk_tax_authority_id.submission_code,
            "hl_typ": self.notice_type,
            "d_zjist": _day(self.discovery_date)
            if self.notice_type == "N" else None,
        })

    def _veta_h(self):
        self.ensure_one()
        currency = self.currency_id
        foreign = self.income_currency_id != currency
        person = self.payee_is_person
        attrs = dict(self._payee_name_attrs(), **self._payee_address_attrs())
        attrs.update({
            "typ_popl": self.payee_type,
            "d_narozeni": _day(self.payee_birth_date) if person else None,
            "misto_nar": self.birth_place if person else None,
            "k_stat_nar": self.birth_country_id.code if person else None,
            "dic_popl": self.payee_tax_id,
            "typ_dic": self.tax_id_type if self.payee_tax_id else None,
            "k_stat_dic": self.tax_id_country_id.code
            if self.payee_tax_id else None,
            "typ_adr": self.address_type,
            "druh_prij": self.income_type,
            "k_rozl_prij": self.income_kind_code,
            "sazba": "%.1f" % self.tax_rate,
            "zp_uhrady": self.payment_way,
            # "V případě, že předmětem oznámení je osvobozený příjem,
            # vyplňte pouze rok": one of the two, never both.
            "d_uhrady": None if self.is_exempt else _day(self.payment_date),
            "r_uhrady": str(self.payment_date.year)
            if self.is_exempt else None,
            "kc_uhrady": _money(self.amount_paid),
            "k_meny": self.income_currency_id.name,
            "kurz": "%.3f" % self.exchange_rate if foreign else None,
            "kc_zakldane": _money(self.tax_base),
            "kc_hrubprij": _money(self.gross_income)
            if not currency.is_zero(self.gross_income) else None,
            "kc_pojistne": _whole(self.insurance)
            if not currency.is_zero(self.insurance) else None,
            "sraz_dan": _whole(self.tax_withheld),
            "d_povsraz": None if self.is_exempt
            else _day(self.withholding_date),
            "d_splat": None if self.is_exempt else _day(self.due_date),
            "poznamka": (self.note or "").strip(),
            "kc_hrubprij_zahr": _money(self.income_amount)
            if foreign else None,
            # Also for an income in crowns: the portal's check reports
            # "31a Měna musí být vybrána" (chyba 265, závažná propustná)
            # on a notice without it.
            "mena_hr_prij": self.income_currency_id.name,
        })
        return _filled(attrs)

    def _veta_u(self):
        self.ensure_one()
        return [_filled({
            "d_odv": _day(payment.date),
            "kc_odv": _whole(payment.amount),
            "ucet": (payment.account or "").strip(),
        }) for payment in self.payment_ids]

    def _cssk_render_context(self):
        context = super()._cssk_render_context()
        context.update({
            "veta_d": self._veta_d(), "veta_h": self._veta_h(),
            "veta_u": self._veta_u(),
        })
        return context


class L10nCzWithholdingNoticePayment(models.Model):
    _name = "l10n.cz.withholding.notice.payment"
    _description = "Oznámení o příjmech do zahraničí: úhrada daně"
    _order = "date, id"

    notice_id = fields.Many2one(
        "l10n.cz.withholding.notice", required=True, ondelete="cascade")
    currency_id = fields.Many2one(related="notice_id.currency_id")
    date = fields.Date(string="ř. 32 Datum platby", required=True)
    amount = fields.Monetary(string="ř. 33 Částka", required=True)
    account = fields.Char(
        string="ř. 34 Účet správce daně", size=25,
        help="As předčíslí-číslo/kód banky.")

    def write(self, vals):
        locked = self.filtered(
            lambda p: p.notice_id.state in ("submitted", "legacy"))
        if locked:
            raise UserError(_(
                "%s is filed; reset it to draft to change its payments.",
                locked[0].notice_id.display_name))
        return super().write(vals)


class L10nCzWithholdingSecuring(models.Model):
    _name = "l10n.cz.withholding.securing"
    _description = "Hlášení o provedení srážky zajištění daně (DPSZD1)"
    _inherit = "l10n.cz.withholding.document"
    _order = "decisive_date desc, id desc"

    _cssk_form_label = _lt("Hlášení o provedení srážky zajištění daně")
    _cssk_xml_name_fallback = "dpszd1"
    _l10n_cz_xsd_file = "l10n_cz_withholding/data/dpszd1_epo2.xsd"
    _l10n_cz_template = "l10n_cz_withholding.dpszd1"
    #: Pinned in data/SCHEMA_VERSION; a test compares the two.
    _l10n_cz_verze_pis = "01.01.03"
    _l10n_cz_form_code = "DPSZD1"

    original_return_id = fields.Many2one(
        "l10n.cz.withholding.securing", string="Původní hlášení",
        copy=False, check_company=True)
    establishment_address = fields.Char(
        string="ř. 05 Adresa stálé provozovny v ČR", size=150,
        help="Only where the payee has a permanent establishment in the "
             "Czech Republic.")
    income_description = fields.Char(
        string="ř. 06 Druh zdanitelného příjmu", size=75,
        help="By the provision of § 22, for instance: § 22 odst. 1 písm. "
             "g) bod 7 (prodej cenných papírů).")
    rate_code = fields.Selection(
        [("A", "A – 1 %"), ("B", "B – 10 %"),
         ("C", "C – sazba podle § 16"), ("D", "D – sazba podle § 21"),
         ("E", "E – 0 % (jen následné hlášení)")],
        string="ř. 07 Sazba zajištění daně", required=True, default="B",
        help="§ 38e odst. 1 a 2: 1 % for a bond or deposit certificate at "
             "maturity, the sale of investment instruments and the payment "
             "of an assigned claim; 10 % for other income from Czech "
             "sources. C and D are the partner of a v. o. s. and the "
             "general partner of a k. s. (odst. 3).")
    income_amount = fields.Monetary(
        string="ř. 08 Částka zdanitelného příjmu",
        help="In crowns, before the securing; without VAT where the payee "
             "is a VAT payer. An amount in a foreign currency at the rate "
             "the books use (§ 38 odst. 1).")
    securing_amount = fields.Monetary(
        string="ř. 09 Částka zajištění daně",
        compute="_compute_securing_amount", store=True, readonly=False,
        help="ř. 08 × ř. 07 / 100, rounded UP to whole crowns (§ 38e "
             "odst. 5). Typed for the rates of § 16 and § 21.")
    accounting_date = fields.Date(
        string="ř. 10 Datum uskutečnění účetního případu",
        help="The day the payee's claim on the payer arose.")
    decisive_date = fields.Date(
        string="ř. 11 Datum rozhodné pro srážku", required=True,
        default=fields.Date.context_today,
        help="The day of the payment, at the latest the day the payer had "
             "to book the debt.")
    payment_date = fields.Date(
        string="ř. 12 Datum odvodu zajištění",
        help="The day the securing was paid to the tax office.")
    filing_deadline = fields.Date(
        string="Lhůta hlášení", compute="_compute_filing_deadline",
        help="§ 38e odst. 6: the end of the month after the one the "
             "securing was due in; the hlášení is filed with the payment. A "
             "Saturday, a Sunday or a svátek moves it to the next working "
             "day (§ 33 odst. 4 daňového řádu).")

    def _name_date(self):
        return self.decisive_date

    def _name_depends(self):
        return ("decisive_date",)

    @api.depends("income_amount", "rate_code")
    def _compute_securing_amount(self):
        for rec in self:
            rate = SECURING_RATES.get(rec.rate_code)
            if rate is None:
                # § 16 and § 21: the amount is the payer's to work out and
                # is kept as typed.
                rec.securing_amount = rec.securing_amount
                continue
            rec.securing_amount = math.ceil(
                (rec.income_amount or 0.0) * rate / 100.0 - 1e-6)

    @api.depends("decisive_date")
    def _compute_filing_deadline(self):
        # Moved off a Saturday, a Sunday or a svátek: § 33 odst. 4 daňového
        # řádu.
        for rec in self:
            rec.filing_deadline = rec.decisive_date and next_working_day(
                fields.Date.end_of(
                    fields.Date.add(rec.decisive_date, months=1), "month"),
                "CZ")

    @api.onchange("move_id")
    def _onchange_move_id(self):
        for rec in self:
            move = rec.move_id
            if not move:
                continue
            partner = move.partner_id.commercial_partner_id
            rec.partner_id = partner
            rec.update(rec._payee_values(partner))
            rec.update({
                "accounting_date": move.invoice_date or move.date,
                "decisive_date": move.date,
                # The company-currency amount of the bill: the rate the
                # books used (§ 38 odst. 1).
                "income_amount": abs(move.amount_untaxed_signed),
            })

    def _problems(self):
        problems = super()._problems()
        currency = self.currency_id
        today = fields.Date.context_today(self)
        regular = self.notice_type == "R"
        if not (self.income_description or "").strip():
            problems.append(_(
                "The kind of income (ř. 06) is missing; name the provision "
                "of § 22."))
        if self.rate_code == "E" and regular:
            problems.append(_(
                "The rate of 0 % is for a následné hlášení that undoes a "
                "securing made wrongly."))
        for label, value in ((_("ř. 08"), self.income_amount),
                             (_("ř. 09"), self.securing_amount)):
            compared = currency.compare_amounts(value or 0.0, 0.0)
            if compared < 0:
                problems.append(_(
                    "%(row)s must not be negative.", row=label))
            elif compared == 0 and (regular or self.rate_code != "E"):
                problems.append(_(
                    "%(row)s must be more than zero.", row=label))
        if not self.accounting_date:
            problems.append(_(
                "The date of the accounting event (ř. 10) is missing."))
        if not self.payment_date and self.rate_code != "E":
            # The portal's check: "Datum odvodu zajištění daně musí být
            # vyplněno" (chyba 232, závažná propustná). The hlášení is
            # filed with the payment (§ 38e odst. 6), so the day is known.
            problems.append(_(
                "The date the securing was paid to the tax office (ř. 12) "
                "is missing; the hlášení is filed with the payment (§ 38e "
                "odst. 6)."))
        for label, value in ((_("ř. 10"), self.accounting_date),
                             (_("ř. 11"), self.decisive_date),
                             (_("ř. 12"), self.payment_date)):
            if value and value > today:
                problems.append(_(
                    "%(row)s is in the future.", row=label))
        if self.accounting_date and self.decisive_date \
                and self.decisive_date < self.accounting_date:
            problems.append(_(
                "The decisive date (ř. 11) cannot be before the accounting "
                "event (ř. 10)."))
        if not _is_whole(self.securing_amount):
            problems.append(_(
                "The securing (ř. 09) is rounded up to whole crowns (§ 38e "
                "odst. 5)."))
        if self.residence_country_id.code in EEA_COUNTRY_CODES \
                and self.rate_code != "E":
            # Only the následné hlášení that takes a wrong securing back
            # names such a payee, and it does so at 0 %.
            problems.append(_(
                "No tax is secured from a resident of the European Union "
                "or the European Economic Area (§ 38e odst. 1 a 2)."))
        return problems

    def _veta_d(self):
        self.ensure_one()
        attrs = dict(self._payee_name_attrs(), **self._payee_address_attrs())
        attrs.update({
            "k_uladis": "DPS", "dokument": "ZD1",
            "c_ufo_cil":
                self.company_id.l10n_cssk_tax_authority_id.submission_code,
            "hl_typ": self.notice_type,
            "dic_popl": self.payee_tax_id,
            "d_nar_popl": _day(self.payee_birth_date)
            if self.payee_is_person else None,
            "adr_provozovny_cr": (self.establishment_address or "").strip(),
            "druh_prij": (self.income_description or "").strip(),
            "sazba": self.rate_code,
            "kc_prijem": _money(self.income_amount),
            "kc_zajisteni": _whole(self.securing_amount),
            "d_ucpripadu": _day(self.accounting_date),
            "d_rozhodne": _day(self.decisive_date),
            "d_odvodu": _day(self.payment_date),
            "poznamka": (self.note or "").strip(),
        })
        return _filled(attrs)

    def _cssk_render_context(self):
        context = super()._cssk_render_context()
        context["veta_d"] = self._veta_d()
        return context
