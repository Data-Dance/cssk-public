# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Oznámení o příjmech plynoucích do zahraničí (DPSHL1) and hlášení o
provedení srážky zajištění daně (DPSZD1): what the act derives, what the
structure description checks, and the XML against the official XSDs."""

import os
from datetime import date

from freezegun import freeze_time
from lxml import etree

from odoo import Command
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import UserError
from odoo.tests import Form, tagged
from odoo.tools.misc import file_path

from ..models.l10n_cz_withholding_document import INCOME_TYPES


@tagged("post_install", "-at_install")
@freeze_time("2026-03-10")
class TestCzWithholdingDocument(AccountTestInvoicingCommon):
    @classmethod
    @AccountTestInvoicingCommon.setup_country("cz")
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.company = cls.company_data["company"]
        cls.company.write({
            "vat": "CZ25663585", "street": "Diabasová 1141/11",
            "zip": "155 00", "city": "Praha 13", "email": "ucetni@example.cz",
            "l10n_cz_epo_signatory_first_name": "Jana",
            "l10n_cz_epo_signatory_last_name": "Nováková",
            "l10n_cz_epo_signatory_position": "jednatelka",
        })
        cls.company.l10n_cssk_tax_authority_id = cls.env[
            "cssk.tax.authority"].search(
            [("country_code", "=", "CZ"), ("submission_code", "=", "451")],
            limit=1)
        cls.Notice = cls.env["l10n.cz.withholding.notice"]
        cls.Securing = cls.env["l10n.cz.withholding.securing"]
        cls.licensor = cls.env["res.partner"].create({
            "name": "Software Holdings Ltd", "is_company": True,
            "vat": "GB123456782", "street": "1 King Street",
            "city": "London", "zip": "EC2V 8AU",
            "country_id": cls.env.ref("base.uk").id})
        cls.director = cls.env["res.partner"].create({
            "name": "John Albert Smith", "is_company": False,
            "city": "Toronto", "country_id": cls.env.ref("base.ca").id})
        cls.eur = cls.env.ref("base.EUR")
        cls.eur.active = True
        cls.env["res.currency.rate"].create({
            "currency_id": cls.eur.id, "company_id": cls.company.id,
            "name": "2026-01-01", "inverse_company_rate": 25.0})

    def _notice(self, partner=None, **vals):
        partner = partner or self.licensor
        values = self.Notice._payee_values(partner)
        values.update({
            "company_id": self.company.id, "partner_id": partner.id,
            "income_type": "5", "tax_rate": 10.0,
            "payment_date": "2026-02-16", "income_amount": 100000.0,
        })
        values.update(vals)
        return self.Notice.create(values)

    def _securing(self, partner=None, **vals):
        partner = partner or self.director
        values = self.Securing._payee_values(partner)
        values.update({
            "company_id": self.company.id, "partner_id": partner.id,
            "income_description": "§ 22 odst. 1 písm. g) bod 7",
            "rate_code": "B", "income_amount": 123456.5,
            "accounting_date": "2026-02-02", "decisive_date": "2026-02-16",
            "payee_birth_date": "1970-05-01", "payment_date": "2026-02-20",
        })
        values.update(vals)
        return self.Securing.create(values)

    def _root(self, record, form):
        record.action_export_xml()
        self.assertEqual(record.state, "exported")
        root = etree.fromstring(record._xml_text().encode("utf-8"))
        self.assertEqual(root.tag, "Pisemnost")
        return root.find(form)

    # ------------------------------------------------------------------
    def test_the_schemas_are_the_pinned_ones(self):
        path = file_path("l10n_cz_withholding/data/SCHEMA_VERSION")
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        blank = lines.index("")
        versions = {line.split()[0]: line.split()[1]
                    for line in lines[:blank]}
        pins = dict(
            (line.split()[0], line.split()[1:])
            for line in lines[blank + 1:lines.index("", blank + 1)])
        for model in (self.Notice, self.Securing):
            name = os.path.basename(model._l10n_cz_xsd_file)
            size, digest = pins[name]
            self.assertEqual(
                os.path.getsize(file_path(model._l10n_cz_xsd_file)),
                int(size))
            self.assertEqual(model._schema_digest(), digest)
            self.assertEqual(
                versions[model._l10n_cz_form_code], model._l10n_cz_verze_pis)

    def test_what_the_portal_check_asked_for(self):
        """Both files were loaded into the tax portal's form on 2026-11-26
        and its Protokol chyb read: 31a Měna is wanted for an income in
        crowns too (chyba 265), and ř. 12 of the hlášení (chyba 232)."""
        notice = self._notice()
        veta = self._root(notice, "DPSHL1").find("VetaH")
        self.assertEqual(veta.get("mena_hr_prij"), "CZK")
        self.assertIsNone(veta.get("kc_hrubprij_zahr"))
        securing = self._securing(payment_date=False)
        with self.assertRaisesRegex(UserError, "ř. 12"):
            securing.action_check()
        securing.payment_date = "2026-02-20"
        veta = self._root(securing, "DPSZD1").find("VetaD")
        self.assertEqual(veta.get("d_odvodu"), "20.02.2026")

    def test_the_income_kinds_are_the_codes_of_the_schema(self):
        """ř. 21 of every druh příjmu is one the XSD's mask takes."""
        allowed = {"7", "10", "11", "12", "13", "16", "17", "21"}
        self.assertEqual(sorted(INCOME_TYPES, key=int),
                         [str(code) for code in range(1, 17)])
        self.assertTrue({kind for _l, kind in INCOME_TYPES.values()}
                        <= allowed)

    # -- DPSHL1 ---------------------------------------------------------
    def test_a_licence_fee_in_crowns(self):
        notice = self._notice()
        self.assertEqual(notice.tax_base, 100000.0)
        self.assertEqual(notice.tax_withheld, 10000.0)
        self.assertEqual(notice.amount_paid, 90000.0,
                         "what the non-resident got after the tax")
        self.assertEqual(notice.due_date, date(2026, 3, 31))
        self.assertEqual(notice.filing_deadline, date(2026, 3, 31),
                         "§ 38da odst. 2: with the tax")
        self.assertEqual(notice.income_kind_code, "12")
        form = self._root(notice, "DPSHL1")
        self.assertEqual(form.get("verzePis"), "02.02.02")
        self.assertEqual(dict(form.find("VetaD").attrib), {
            "k_uladis": "DPS", "dokument": "HL1", "c_ufo_cil": "451",
            "hl_typ": "R"})
        veta_p = form.find("VetaP")
        self.assertEqual(veta_p.get("dic"), "25663585")
        self.assertEqual(veta_p.get("typ_ds"), "P")
        self.assertIsNone(veta_p.get("c_ufo"), "not an attribute of DPSHL1")
        self.assertEqual(dict(form.find("VetaH").attrib), {
            "obch_jm_popl": "Software Holdings Ltd", "typ_popl": "02",
            "k_stat_dr": "GB", "dic_popl": "GB123456782", "typ_dic": "D",
            "k_stat_dic": "GB", "typ_adr": "02", "naz_obce_popl": "London",
            "psc_popl": "EC2V 8AU", "ulice_c_popl": "1 King Street",
            "druh_prij": "5", "k_rozl_prij": "12", "sazba": "10.0",
            "zp_uhrady": "U", "d_uhrady": "16.02.2026",
            "kc_uhrady": "90000.00", "k_meny": "CZK",
            "kc_zakldane": "100000.00", "sraz_dan": "10000",
            "d_povsraz": "16.02.2026", "d_splat": "31.03.2026",
            "mena_hr_prij": "CZK"})
        self.assertIsNone(form.find("VetaU"))

    def test_a_payment_in_euro(self):
        """The base in crowns at the rate, rounded down; ř. 24 in the
        currency of the payment; ř. 31 the gross income abroad."""
        notice = self._notice(
            income_currency_id=self.eur.id, income_amount=1234.56,
            tax_rate=15.0, income_type="1",
            payment_ids=[Command.create({
                "date": "2026-03-20", "amount": 4629.0,
                "account": "7720-77628031/0710"})])
        self.assertEqual(notice.exchange_rate, 25.0)
        self.assertEqual(notice.tax_base, 30864.0, "30 864,00 from 30 864")
        self.assertEqual(notice.tax_withheld, 4629.0, "4 629,60 down")
        self.assertEqual(notice.amount_paid, 1049.4, "1 234,56 − 4 629 / 25")
        veta_h = self._root(notice, "DPSHL1").find("VetaH")
        self.assertEqual(
            {k: veta_h.get(k) for k in (
                "k_meny", "kurz", "kc_uhrady", "kc_zakldane", "sraz_dan",
                "kc_hrubprij_zahr", "mena_hr_prij", "d_povsraz", "sazba")},
            {"k_meny": "EUR", "kurz": "25.000", "kc_uhrady": "1049.40",
             "kc_zakldane": "30864.00", "sraz_dan": "4629",
             "kc_hrubprij_zahr": "1234.56", "mena_hr_prij": "EUR",
             "d_povsraz": "16.02.2026", "sazba": "15.0"})
        veta_u = notice._veta_u()
        self.assertEqual(veta_u, [{
            "d_odv": "20.03.2026", "kc_odv": "4629",
            "ucet": "7720-77628031/0710"}])

    def test_a_booked_liability_is_notified_with_the_tax(self):
        notice = self._notice(payment_way="Z")
        self.assertEqual(notice.amount_paid, 100000.0)

    def test_an_exempt_dividend_is_notified_by_the_year(self):
        notice = self._notice(
            income_type="8", tax_rate=0.0, payment_date="2025-06-30")
        self.assertTrue(notice.is_exempt)
        self.assertEqual(notice.tax_withheld, 0.0)
        # 31 January 2026 is a Saturday: the next working day, Monday
        # 2 February (§ 33 odst. 4 daňového řádu).
        self.assertEqual(notice.filing_deadline, date(2026, 2, 2),
                         "§ 38da odst. 2 věta druhá")
        veta_h = self._root(notice, "DPSHL1").find("VetaH")
        self.assertEqual(veta_h.get("r_uhrady"), "2025")
        self.assertIsNone(veta_h.get("d_uhrady"), "the year alone")
        self.assertIsNone(veta_h.get("d_splat"))
        self.assertEqual(veta_h.get("sazba"), "0.0")
        self.assertEqual(veta_h.get("sraz_dan"), "0")
        self.assertEqual(veta_h.get("kc_zakldane"), "100000.00",
                         "the gross amount of the exempt income")

    def test_exempt_income_of_another_kind_is_not_notified(self):
        notice = self._notice(income_type="1", tax_rate=0.0)
        with self.assertRaisesRegex(UserError, "§ 38da odst. 1"):
            notice.action_check()
        self.assertEqual(notice.state, "draft")

    def test_small_exempt_interest_is_flagged(self):
        notice = self._notice(income_type="9", tax_rate=0.0)
        self.assertTrue(notice._exempt_interest_note())
        notice.income_amount = 300000.01
        self.assertTrue(notice._exempt_interest_note(), "300 000 after § 36")
        notice.income_amount = 300001.0
        self.assertFalse(notice._exempt_interest_note())

    def test_a_natural_person_needs_a_birth_date_or_a_tax_number(self):
        notice = self._notice(partner=self.director, income_type="4",
                              tax_rate=15.0)
        self.assertEqual(notice.payee_type, "01")
        self.assertTrue(notice.payee_is_person)
        self.assertEqual(
            (notice.payee_first_name, notice.payee_last_name),
            ("John Albert", "Smith"))
        with self.assertRaisesRegex(UserError, "date of birth"):
            notice.action_export_xml()
        notice.write({"payee_birth_date": "1970-05-01",
                      "birth_place": "Ottawa",
                      "birth_country_id": self.env.ref("base.ca").id})
        veta_h = self._root(notice, "DPSHL1").find("VetaH")
        self.assertEqual(
            {k: veta_h.get(k) for k in (
                "prijmeni_popl", "jmeno_popl", "obch_jm_popl", "typ_popl",
                "d_narozeni", "misto_nar", "k_stat_nar", "typ_adr",
                "dic_popl", "typ_dic")},
            {"prijmeni_popl": "Smith", "jmeno_popl": "John Albert",
             "obch_jm_popl": None, "typ_popl": "01",
             "d_narozeni": "01.05.1970", "misto_nar": "Ottawa",
             "k_stat_nar": "CA", "typ_adr": "01", "dic_popl": None,
             "typ_dic": None})

    def test_the_type_of_the_payee_decides_the_name_it_files(self):
        notice = self._notice()
        notice.payee_type = "01"
        self.assertTrue(notice.payee_is_person)
        with self.assertRaisesRegex(UserError, "first name and the surname"):
            notice.action_check()

    def test_what_the_form_refuses(self):
        notice = self._notice(
            residence_country_id=False, payee_city=False,
            income_amount=0.0, payment_date="2026-04-01",
            income_currency_id=self.eur.id, exchange_rate=0.0)
        with self.assertRaises(UserError) as caught:
            notice.action_check()
        message = str(caught.exception)
        for part in ("k_stat_dr", "no town", "ř. 27", "in the future",
                     "ř. 26"):
            self.assertIn(part, message)

    def test_whole_crowns_are_not_rounded_for_the_payer(self):
        """A tax typed with haléře is refused, not rounded on the way out:
        the act rounds down and the export does not know which way."""
        notice = self._notice(payment_ids=[Command.create({
            "date": "2026-03-20", "amount": 9999.5})])
        notice.write({"tax_withheld": 9999.5, "withholding_date": False})
        with self.assertRaises(UserError) as caught:
            notice.action_check()
        message = str(caught.exception)
        for part in ("ř. 28 is in whole crowns", "ř. 33", "ř. 29"):
            self.assertIn(part, message)
        securing = self._securing()
        securing.securing_amount = 12345.65
        with self.assertRaisesRegex(UserError, "rounded up to whole crowns"):
            securing.action_check()

    def test_a_following_notice_names_what_it_follows(self):
        notice = self._notice()
        notice.action_export_xml()
        notice.action_submit()
        with self.assertRaisesRegex(UserError, "is filed"):
            notice.income_amount = 5.0
        action = notice.action_create_amendment()
        following = self.Notice.browse(action["res_id"])
        self.assertEqual(following.notice_type, "N")
        self.assertEqual(following.original_return_id, notice)
        self.assertEqual(following.state, "draft")
        self.assertTrue(following.discovery_date)
        with self.assertRaisesRegex(UserError, "which filing it follows"):
            following.action_check()
        following.note = "K oznámení ze dne 10. 3. 2026: sazba 10 %."
        veta_d = self._root(following, "DPSHL1").find("VetaD")
        self.assertEqual(veta_d.get("hl_typ"), "N")
        self.assertEqual(veta_d.get("d_zjist"), "10.03.2026")

    def test_a_notice_from_a_bill(self):
        bill = self.env["account.move"].create({
            "move_type": "in_invoice", "partner_id": self.licensor.id,
            "invoice_date": "2026-02-10", "date": "2026-02-10",
            "currency_id": self.eur.id,
            "invoice_line_ids": [Command.create({
                "name": "licence", "quantity": 1, "price_unit": 2000.0,
                "tax_ids": [Command.clear()]})]})
        bill.action_post()
        with Form(self.Notice) as form:
            form.move_id = bill
            form.income_type = "5"
            form.tax_rate = 10.0
        notice = form.save()
        self.assertEqual(notice.partner_id, self.licensor)
        self.assertEqual(notice.payee_company_name, "Software Holdings Ltd")
        self.assertEqual(notice.residence_country_id.code, "GB")
        self.assertEqual(notice.payment_way, "Z")
        self.assertEqual(notice.income_currency_id, self.eur)
        self.assertEqual(notice.income_amount, 2000.0)
        self.assertEqual(notice.tax_base, 50000.0)
        self.assertEqual(notice.tax_withheld, 5000.0)
        self.assertEqual(notice.amount_paid, 2000.0,
                         "the liability booked, tax included")
        self._root(notice, "DPSHL1")

    # -- DPSZD1 ---------------------------------------------------------
    def test_ten_percent_is_rounded_up(self):
        securing = self._securing()
        self.assertEqual(securing.securing_amount, 12346.0,
                         "12 345,65 up (§ 38e odst. 5)")
        self.assertEqual(securing.filing_deadline, date(2026, 3, 31))
        form = self._root(securing, "DPSZD1")
        self.assertEqual(form.get("verzePis"), "01.01.03")
        self.assertEqual(dict(form.find("VetaD").attrib), {
            "k_uladis": "DPS", "dokument": "ZD1", "c_ufo_cil": "451",
            "hl_typ": "R", "prijmeni_popl": "Smith",
            "jmeno_popl": "John Albert", "d_nar_popl": "01.05.1970",
            "naz_obce_popl": "Toronto", "k_stat_dr": "CA",
            "druh_prij": "§ 22 odst. 1 písm. g) bod 7", "sazba": "B",
            "kc_prijem": "123456.50", "kc_zajisteni": "12346",
            "d_ucpripadu": "02.02.2026", "d_rozhodne": "16.02.2026",
            "d_odvodu": "20.02.2026"})
        self.assertEqual(form.find("VetaP").get("dic"), "25663585")

    def test_one_percent_and_a_whole_amount(self):
        securing = self._securing(rate_code="A", income_amount=500000.0)
        self.assertEqual(securing.securing_amount, 5000.0,
                         "a whole amount is not pushed up a crown")

    def test_the_rates_of_par_16_and_21_are_typed(self):
        securing = self._securing(rate_code="C", income_amount=200000.0)
        securing.securing_amount = 30000.0
        securing.income_amount = 210000.0
        self.assertEqual(securing.securing_amount, 30000.0)
        self.assertEqual(
            self._root(securing, "DPSZD1").find("VetaD").get("sazba"), "C")

    def test_no_securing_from_the_union_or_the_eea(self):
        for code, kind in (("de", "R"), ("no", "R"), ("de", "N")):
            securing = self._securing(
                residence_country_id=self.env.ref("base." + code).id,
                notice_type=kind, note="K hlášení ze dne 28. 2. 2026.")
            with self.assertRaisesRegex(UserError, "§ 38e odst. 1 a 2"):
                securing.action_check()
        swiss = self._securing(
            residence_country_id=self.env.ref("base.ch").id)
        swiss.action_check()
        self.assertEqual(swiss.state, "preview")

    def test_what_the_securing_report_refuses(self):
        securing = self._securing(
            income_description=False, income_amount=0.0,
            accounting_date="2026-02-20", decisive_date="2026-02-16",
            payment_date="2026-03-31", rate_code="E")
        with self.assertRaises(UserError) as caught:
            securing.action_check()
        message = str(caught.exception)
        for part in ("ř. 06", "0 %", "ř. 08 must be more than zero",
                     "ř. 12 is in the future", "cannot be before"):
            self.assertIn(part, message)

    def test_a_following_report_undoes_a_wrong_securing(self):
        securing = self._securing(
            residence_country_id=self.env.ref("base.de").id,
            notice_type="N", rate_code="E", income_amount=0.0,
            note="K hlášení ze dne 28. 2. 2026: rezident SRN.")
        self.assertEqual(securing.securing_amount, 0.0)
        veta_d = self._root(securing, "DPSZD1").find("VetaD")
        self.assertEqual(
            (veta_d.get("hl_typ"), veta_d.get("sazba"),
             veta_d.get("kc_zajisteni")), ("N", "E", "0"))

    def test_a_company_as_the_payee(self):
        seller = self.env["res.partner"].create({
            "name": "Alpine Trading AG", "is_company": True,
            "city": "Zürich", "country_id": self.env.ref("base.ch").id})
        securing = self._securing(
            partner=seller, payee_birth_date=False,
            payee_tax_id="CHE123456788")
        veta_d = self._root(securing, "DPSZD1").find("VetaD")
        self.assertEqual(veta_d.get("obch_jm_popl"), "Alpine Trading AG")
        self.assertIsNone(veta_d.get("prijmeni_popl"))
        self.assertEqual(veta_d.get("dic_popl"), "CHE123456788")

    # ------------------------------------------------------------------
    # Readiness: the company's master data the export refuses are the
    # document check's own first problems. Matched on keys and on the
    # message, never on English text.
    # ------------------------------------------------------------------
    def test_readiness_the_check_names_the_panels_blocking_items(self):
        lang = "cs_CZ" if self.env["res.lang"].search_count(
            [("code", "=", "cs_CZ"), ("active", "=", True)]) else "en_US"
        for record in (self._notice(), self._securing()):
            with self.subTest(model=record._name):
                record = record.with_context(lang=lang)
                self.assertFalse([i for i in record._cssk_readiness_issues()
                                  if i["blocking"]])
                self.company.l10n_cssk_tax_authority_id = False
                item = next(i for i in record._cssk_readiness_issues()
                            if i["key"] == "cz_tax_office")
                self.assertTrue(item["blocking"])
                self.assertIn(item["message"], record._problems())
                with self.assertRaises(UserError) as caught:
                    record.action_export_xml()
                self.assertIn(item["message"], str(caught.exception))
                self.assertEqual(record.state, "draft")
                self.company.l10n_cssk_tax_authority_id = self.env[
                    "cssk.tax.authority"].search(
                    [("country_code", "=", "CZ"),
                     ("submission_code", "=", "451")], limit=1)

    def test_readiness_both_forms_carry_the_panel(self):
        for model in ("l10n.cz.withholding.notice",
                      "l10n.cz.withholding.securing"):
            with self.subTest(model=model):
                arch = self.env[model].get_views(
                    [(False, "form")])["views"]["form"]["arch"]
                self.assertIsNotNone(etree.fromstring(arch).find(
                    ".//div[@name='cssk_readiness_panel']"))
                self.assertTrue(self.env[model]._cssk_readiness_enabled)
