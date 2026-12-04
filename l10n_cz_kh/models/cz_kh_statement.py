# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError

# Master-data preflight scope — derived from the OFFICIAL dphkh1_epo2.xsd +
# the QWeb template (report/l10n_cz_kh_templates.xml):
#   * DIČ protistrany: dic_odb/dic_dod is an XSD-REQUIRED attribute of
#     VetaA1/VetaA4/VetaB1/VetaB2. VetaA2's vatid_dod is XSD-optional (an EU
#     supplier without a VAT ID is legitimate), and the A5/B3 aggregates carry
#     no counterparty at all — both exempt.
#   * DUZP/DPPD (supply date): XSD-REQUIRED on all per-document rows
#     (A1 duzp, A2/A4 dppd, B1 duzp, B2 dppd); the template renders '' for a
#     missing date, which fails XSD validation with a cryptic type error.
_KH_VAT_SECTIONS = ("A1", "A4", "B1", "B2")
_KH_DATE_SECTIONS = ("A1", "A2", "A3", "A4", "B1", "B2")


class CSSKControlStatement(models.Model):
    _inherit = "cssk.control.statement"

    cz_a1_ids = fields.One2many("l10n.cz.kh.a1", "statement_id")
    cz_a2_ids = fields.One2many("l10n.cz.kh.a2", "statement_id")
    cz_a3_ids = fields.One2many("l10n.cz.kh.a3", "statement_id")
    cz_a4_ids = fields.One2many("l10n.cz.kh.a4", "statement_id")
    cz_a5_ids = fields.One2many("l10n.cz.kh.a5", "statement_id")
    cz_b1_ids = fields.One2many("l10n.cz.kh.b1", "statement_id")
    cz_b2_ids = fields.One2many("l10n.cz.kh.b2", "statement_id")
    cz_b3_ids = fields.One2many("l10n.cz.kh.b3", "statement_id")

    # VetaD of a následné kontrolní hlášení / a response to a výzva.
    cz_kh_filing_code = fields.Char(related="statement_type_id.fa_xml_value")
    cz_country_code = fields.Char(related="country_id.code")
    cz_kh_discovery_date = fields.Date(
        string="Důvody zjištěny dne",
        help="d_zjist — the day the reasons for a následné kontrolní hlášení "
        "were found. A následné hlášení needs this or the č.j. výzvy.")
    cz_kh_notice_number = fields.Char(
        string="Č.j. výzvy", size=32,
        help="c_jed_vyzvy — the reference of the tax office's výzva, in the "
        "form 99999999/99/9999-99999-999999, when the hlášení answers one.")
    cz_kh_notice_answer = fields.Selection(
        [("B", "B – Nemám povinnost podat KH"),
         ("P", "P – Potvrzuji správnost naposledy podaného KH")],
        string="Odpověď na výzvu",
        help="vyzva_odp — the quick answer to a výzva when nothing changes. "
        "The hlášení then carries no rows at all, only the taxpayer and the "
        "header, and the č.j. výzvy is required.")

    @api.model
    def _cssk_default_period_type(self, company):
        """§ 101e odst. 1 ZDPH: a legal person files its kontrolní hlášení
        for each calendar month, whatever its VAT period. Only a natural
        person (odst. 2) files on the deadline of its VAT return, so
        quarterly where that is quarterly. A company whose person type is
        not set is left to the general rule."""
        if (company.account_fiscal_country_id.code == "CZ"
                and company.l10n_cssk_person_type_id.is_legal_entity):
            return "month"
        return super()._cssk_default_period_type(company)

    def _collect_sections_by_code(self):
        self.ensure_one()
        if self.country_id.code == "CZ":
            return {
                "A1": self.cz_a1_ids, "A2": self.cz_a2_ids,
                "A3": self.cz_a3_ids,
                "A4": self.cz_a4_ids, "A5": self.cz_a5_ids,
                "B1": self.cz_b1_ids, "B2": self.cz_b2_ids,
                "B3": self.cz_b3_ids,
            }
        return super()._collect_sections_by_code()

    def _is_dodatocny(self):
        """Explicit guard: the SK dodatočný-KV delta machinery (kod_opravy,
        _kv_snapshot, _apply_dodatocny_delta) must NEVER run for CZ.

        The CZ KH rows inherit those fields from the base section mixin, but
        the CZ amendment types are B (řádné) / O (opravné) / E (následné) and
        the následné hlášení is a FULL restatement of the period — Czech law
        has no kód-opravy delta filing. Today no CZ type carries the SK
        fa_xml_value 'D', but that is a data accident; guard by country so a
        future/custom CZ type can never trigger the SK flow.
        """
        self.ensure_one()
        if self.country_id.code == "CZ":
            return False
        return super()._is_dodatocny()

    # ------------------------------------------------------------------
    # Master-data preflight (fail early with the offending document numbers,
    # instead of a cryptic XSD error)
    # ------------------------------------------------------------------
    @staticmethod
    def _kh_offenders_detail(rows):
        labels = [
            r.entry_ref or r.move_id.name or ("#%d" % r.id) for r in rows]
        detail = ", ".join(labels[:5])
        if len(labels) > 5:
            detail += ", … (+%d)" % (len(labels) - 5)
        return detail

    def _cssk_readiness_issues(self):
        """§ 101e odst. 1 ZDPH: a legal person files its kontrolní hlášení
        for each calendar month, whatever its VAT period. "Legal person" is
        what the XML itself says the filer is (VetaP typ_ds,
        l10n_cz_statutory's ``l10n_cz_epo_natural_person``), so a statement
        cannot be quarterly and filed as a legal person's at once. Blocking:
        the export has always refused it."""
        issues = super()._cssk_readiness_issues()
        if (self.country_id.code == "CZ" and self.period_type == "quarter"
                and not self.company_id.l10n_cz_epo_natural_person):
            issues.append(self._cssk_readiness_item(
                "cz_kh_quarter_legal_person", _(
                    "%(statement)s cannot be exported: a legal person files "
                    "its kontrolní hlášení for each calendar month (§ 101e "
                    "odst. 1 ZDPH), whatever its VAT period. Change the "
                    "period type to Monthly and file one statement per month "
                    "— or, if %(company)s is a natural person, set its "
                    "person type.",
                    statement=self.display_name,
                    company=self.company_id.display_name),
                self.company_id, blocking=True))
        return issues

    def _cssk_readiness_follows_vat_period(self):
        """A legal person files monthly whatever its VAT period, so only a
        natural person's statement follows the VAT return's period."""
        if (self.country_id.code == "CZ"
                and not self.company_id.l10n_cz_epo_natural_person):
            return False
        return super()._cssk_readiness_follows_vat_period()

    def _cssk_preflight_export(self):
        res = super()._cssk_preflight_export()
        for rec in self:
            if rec.country_id.code != "CZ":
                continue
            problems = []
            if rec.cz_kh_notice_answer and not rec.cz_kh_notice_number:
                problems.append(_(
                    "An answer to a výzva (vyzva_odp) needs the č.j. výzvy."))
            if (rec.cz_kh_filing_code in ("N", "E") and not rec.cz_kh_discovery_date
                    and not rec.cz_kh_notice_number):
                problems.append(_(
                    "A následné kontrolní hlášení needs the date the reasons "
                    "were found (d_zjist) or the č.j. výzvy."))
            # A výzva answer carries no rows, so there is nothing to check.
            sections = (
                {} if rec.cz_kh_notice_answer else rec._collect_sections_by_code())
            for code in _KH_VAT_SECTIONS:
                # partner_vat_stripped is what the template renders as
                # dic_odb/dic_dod — guard exactly what the XSD will see.
                bad = [r for r in sections.get(code, [])
                       if not r.partner_vat_stripped]
                if bad:
                    problems.append(_(
                        "%(sec)s: %(n)d row(s) without the counterparty's DIČ "
                        "— set the VAT number on the partner (Contacts → "
                        "partner → Tax ID): %(refs)s",
                        sec=code, n=len(bad),
                        refs=self._kh_offenders_detail(bad)))
            # kod_pred_pl is XSD-required in A.1 / B.1 and there is no default
            # to fall back on: the old '1' filed every uncoded supply as GOLD.
            for code in ("A1", "B1"):
                bad = [r for r in sections.get(code, [])
                       if not r.supplies_code]
                if bad:
                    problems.append(_(
                        "%(sec)s: %(n)d row(s) without the §92a commodity "
                        "code (kód předmětu plnění) — set it on the product or "
                        "on the reverse-charge tax: %(refs)s",
                        sec=code, n=len(bad),
                        refs=self._kh_offenders_detail(bad)))
            for code in _KH_DATE_SECTIONS:
                bad = [r for r in sections.get(code, []) if not r.supply_date]
                if bad:
                    problems.append(_(
                        "%(sec)s: %(n)d row(s) without the taxable-supply "
                        "date (DUZP/DPPD) — set the invoice date on the "
                        "document: %(refs)s",
                        sec=code, n=len(bad),
                        refs=self._kh_offenders_detail(bad)))
            if problems:
                raise UserError(_(
                    "The kontrolní hlášení cannot be exported — the official "
                    "DPHKH1 form requires data that is missing:\n%s")
                    % "\n".join("  • %s" % p for p in problems))
        return res
