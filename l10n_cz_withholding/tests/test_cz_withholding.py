# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Vyúčtování daně vybírané srážkou (DPSVD2): the rows from the ledger, the
payments set against the oldest tax, and the XML against the official XSD."""

import os
from datetime import date

from lxml import etree

from odoo import Command
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tools.misc import file_path

from ..models.l10n_cz_withholding_statement import VERZE_PIS


@tagged("post_install", "-at_install")
class TestCzWithholding(AccountTestInvoicingCommon):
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
        Account = cls.env["account.account"]
        cls.tax_fo = Account.create({
            "code": "342772", "name": "Srážková daň FO",
            "account_type": "liability_current",
            "company_ids": [Command.link(cls.company.id)]})
        cls.tax_po = Account.create({
            "code": "342771", "name": "Srážková daň PO",
            "account_type": "liability_current",
            "company_ids": [Command.link(cls.company.id)]})
        cls.payable = Account.search([
            ("company_ids", "in", cls.company.id),
            ("code", "=like", "364%")], limit=1) or Account.create({
                "code": "364999", "name": "Závazky ke společníkům",
                "account_type": "liability_current",
                "company_ids": [Command.link(cls.company.id)]})
        cls.misc = cls.company_data["default_journal_misc"]
        cls.bank = cls.company_data["default_journal_bank"]

    def _withhold(self, day, amount, account=None):
        """Podíl na zisku: 15 % srážkové daně z výplaty."""
        account = account or self.tax_fo
        move = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.misc.id, "date": day,
            "line_ids": [
                Command.create({"account_id": self.payable.id, "debit": amount}),
                Command.create({"account_id": account.id, "credit": amount}),
            ]})
        move.action_post()
        return move

    def _pay(self, day, amount, account=None):
        account = account or self.tax_fo
        move = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.bank.id, "date": day,
            "line_ids": [
                Command.create({"account_id": account.id, "debit": amount}),
                Command.create({
                    "account_id": self.bank.default_account_id.id,
                    "credit": amount}),
            ]})
        move.action_post()
        return move

    def _statement(self, **vals):
        return self.env["l10n.cz.withholding.statement"].create(dict({
            "company_id": self.company.id, "income_kind": "772",
            "date_from": "2025-01-01", "date_to": "2025-12-31",
            "account_ids": [Command.set(self.tax_fo.ids)],
        }, **vals))

    def _rows(self, statement, field):
        return {line.month: line[field] for line in statement.line_ids
                if line[field]}

    # ------------------------------------------------------------------
    def test_the_schema_is_the_pinned_one(self):
        path = file_path("l10n_cz_withholding/data/SCHEMA_VERSION")
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        self.assertIn(VERZE_PIS, lines[0])
        blank = lines.index("")
        pins = dict(
            (line.split()[0], line.split()[1:])
            for line in lines[blank + 1:lines.index("", blank + 1)])
        name = "dpsvd2_epo2.xsd"
        size, digest = pins[name]
        xsd = file_path("l10n_cz_withholding/data/" + name)
        self.assertEqual(os.path.getsize(xsd), int(size))
        self.assertEqual(
            self.env["l10n.cz.withholding.statement"]._schema_digest(), digest)
        self.assertEqual(
            sorted(f for f in os.listdir(os.path.dirname(xsd))
                   if f.endswith(".xsd")), sorted(pins),
            "no schema sits unpinned")

    def test_withheld_by_month_and_paid_the_month_after(self):
        self._withhold("2025-03-20", 15000.0)
        self._pay("2025-04-25", 15000.0)
        self._withhold("2025-09-10", 3000.0)
        self._pay("2025-10-31", 3000.0)
        statement = self._statement()
        statement.action_compute()
        self.assertEqual(statement.state, "preview")
        self.assertEqual(len(statement.line_ids), 12)
        self.assertEqual(self._rows(statement, "withheld"),
                         {3: 15000.0, 9: 3000.0})
        self.assertEqual(self._rows(statement, "should_withhold"),
                         {3: 15000.0, 9: 3000.0})
        self.assertEqual(self._rows(statement, "accounted"),
                         {3: 15000.0, 9: 3000.0})
        self.assertEqual(self._rows(statement, "paid"),
                         {3: 15000.0, 9: 3000.0},
                         "a payment is for the month the tax was withheld in")
        self.assertEqual(
            (statement.total_should_withhold, statement.total_paid,
             statement.balance), (18000.0, 18000.0, 0.0))

    def test_december_is_paid_in_january(self):
        """§ 38d odst. 3: due by the end of the following month."""
        self._withhold("2025-12-15", 6000.0)
        self._pay("2026-01-20", 6000.0)
        self._pay("2026-02-10", 999.0)       # after the cut-off: another year
        statement = self._statement()
        statement.action_compute()
        self.assertEqual(statement.payment_cutoff, date(2026, 1, 31))
        self.assertEqual(self._rows(statement, "paid"), {12: 6000.0})
        self.assertEqual(statement.balance, 0.0)

    def test_last_years_december_takes_this_januarys_payment(self):
        """What the account owed when the period began is paid first."""
        self._withhold("2024-12-10", 4000.0)
        self._pay("2025-01-15", 4000.0)
        self._withhold("2025-02-10", 1000.0)
        self._pay("2025-03-10", 1000.0)
        statement = self._statement()
        statement.action_compute()
        self.assertEqual(statement.opening_due, 4000.0)
        self.assertEqual(self._rows(statement, "paid"), {2: 1000.0})
        self.assertEqual(statement.balance, 0.0)

    def test_unpaid_tax_shows_on_row_5(self):
        self._withhold("2025-05-05", 2000.0)
        self._withhold("2025-06-05", 2000.0)
        self._pay("2025-06-30", 2500.0)
        statement = self._statement()
        statement.action_compute()
        self.assertEqual(self._rows(statement, "paid"), {5: 2000.0, 6: 500.0})
        self.assertEqual(statement.balance, -1500.0, "zbývá doplatit")

    def test_an_overpayment_stays_on_the_last_month(self):
        self._withhold("2025-05-05", 2000.0)
        self._pay("2025-06-30", 2600.0)
        statement = self._statement()
        statement.action_compute()
        self.assertEqual(self._rows(statement, "paid"), {5: 2000.0, 12: 600.0})
        self.assertEqual(statement.balance, 600.0, "zaplaceno více")

    def test_a_correction_that_is_no_payment_lowers_what_was_withheld(self):
        """Tax withheld too high and given back to the payee is a debit of
        the account with no cash in the move."""
        self._withhold("2025-05-05", 2000.0)
        back = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.misc.id,
            "date": "2025-05-20", "line_ids": [
                Command.create({"account_id": self.tax_fo.id, "debit": 300.0}),
                Command.create({"account_id": self.payable.id, "credit": 300.0}),
            ]})
        back.action_post()
        statement = self._statement()
        statement.action_compute()
        self.assertEqual(self._rows(statement, "withheld"), {5: 1700.0})
        self.assertFalse(self._rows(statement, "paid"))

    def test_tax_withheld_in_the_entry_that_pays_the_dividend(self):
        """Dividend 100 000, tax 15 000, 85 000 from the bank in ONE entry:
        the credit of the tax account is withholding, not a payment."""
        move = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.bank.id,
            "date": "2025-06-12", "line_ids": [
                Command.create({"account_id": self.payable.id,
                                "debit": 100000.0}),
                Command.create({"account_id": self.tax_fo.id,
                                "credit": 15000.0}),
                Command.create({
                    "account_id": self.bank.default_account_id.id,
                    "credit": 85000.0}),
            ]})
        move.action_post()
        self._pay("2025-07-20", 15000.0)
        statement = self._statement()
        statement.action_compute()
        self.assertEqual(self._rows(statement, "withheld"), {6: 15000.0})
        self.assertEqual(self._rows(statement, "paid"), {6: 15000.0})
        self.assertEqual(statement.balance, 0.0)

    def test_a_refund_from_the_tax_office_lowers_what_was_paid(self):
        self._withhold("2025-05-05", 2000.0)
        self._pay("2025-06-30", 2600.0)
        refund = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.bank.id,
            "date": "2025-08-15", "line_ids": [
                Command.create({
                    "account_id": self.bank.default_account_id.id,
                    "debit": 600.0}),
                Command.create({"account_id": self.tax_fo.id,
                                "credit": 600.0}),
            ]})
        refund.action_post()
        statement = self._statement()
        statement.action_compute()
        self.assertEqual(self._rows(statement, "withheld"), {5: 2000.0})
        self.assertEqual(self._rows(statement, "paid"), {5: 2000.0})
        self.assertEqual(statement.balance, 0.0)

    def test_a_typed_row_keeps_its_payment_out_of_the_others(self):
        self._withhold("2025-03-05", 1000.0)
        self._withhold("2025-04-05", 1000.0)
        self._pay("2025-05-10", 1500.0)
        statement = self._statement()
        statement.action_compute()
        self.assertEqual(self._rows(statement, "paid"), {3: 1000.0, 4: 500.0})
        april = statement.line_ids.filtered(lambda l: l.month == 4)
        april.write({"manual": True, "paid": 1000.0})
        statement.action_compute()
        self.assertEqual(self._rows(statement, "paid"), {3: 500.0, 4: 1000.0},
                         "1 500 was paid in all: 1 000 typed, 500 left")
        self.assertEqual(statement.total_paid, 1500.0)

    def test_each_kind_reads_its_own_account(self):
        self._withhold("2025-03-20", 15000.0)
        self._withhold("2025-03-21", 7000.0, account=self.tax_po)
        legal = self._statement(
            income_kind="771", account_ids=[Command.set(self.tax_po.ids)])
        legal.action_compute()
        self.assertEqual(self._rows(legal, "withheld"), {3: 7000.0})
        self.assertEqual(legal.name, "DPSVD2 771 2025")

    def test_a_manual_row_survives_a_recompute(self):
        self._withhold("2025-03-20", 15000.0)
        statement = self._statement()
        statement.action_compute()
        march = statement.line_ids.filtered(lambda l: l.month == 3)
        march.write({"manual": True, "should_withhold": 16000.0,
                     "assessed": 1000.0, "assessed_ref": "123/25/2001"})
        self.assertEqual(march.accounted, 15000.0, "sl. 1 − sl. 7")
        self._withhold("2025-03-25", 500.0)
        statement.action_compute()
        self.assertEqual(march.should_withhold, 16000.0)
        self.assertEqual(march.withheld, 15000.0, "kept as typed")

    def test_a_part_of_a_year(self):
        self._withhold("2025-02-10", 1000.0)
        statement = self._statement(date_to="2025-06-30", reason_code="J")
        statement.action_compute()
        self.assertEqual(statement.line_ids.mapped("month"), [1, 2, 3, 4, 5, 6])
        with self.assertRaises(ValidationError):
            self._statement(date_to="2026-01-31")

    def test_no_account_no_computation(self):
        with self.assertRaisesRegex(UserError, "Choose the account"):
            self._statement(account_ids=False).action_compute()

    def _exported(self, statement):
        statement.action_export_xml()
        self.assertEqual(statement.state, "exported")
        return etree.fromstring(statement._xml_text().encode("utf-8"))

    def test_the_xml_validates_and_carries_the_form(self):
        self._withhold("2025-03-20", 15000.0)
        self._pay("2025-04-25", 15000.0)
        self._withhold("2025-09-10", 3000.0)
        statement = self._statement()
        with self.assertRaisesRegex(UserError, "Compute the statement"):
            statement.action_export_xml()
        statement.action_compute()
        root = self._exported(statement)
        self.assertEqual(root.tag, "Pisemnost")
        form = root.find("DPSVD2")
        self.assertEqual(form.get("verzePis"), VERZE_PIS)
        veta_d = form.find("VetaD")
        self.assertEqual(
            {k: veta_d.get(k) for k in (
                "dokument", "k_uladis", "dapdps_forma", "c_drp", "c_ufo_cil",
                "zdobd_od", "zdobd_do", "kc_dpsii01", "kc_dpsii04",
                "kc_dpsii05")},
            {"dokument": "VD2", "k_uladis": "DPS", "dapdps_forma": "B",
             "c_drp": "772", "c_ufo_cil": "451", "zdobd_od": "01.01.2025",
             "zdobd_do": "31.12.2025", "kc_dpsii01": "18000.00",
             "kc_dpsii04": "15000.00", "kc_dpsii05": "-3000.00"})
        veta_p = form.find("VetaP")
        self.assertEqual(veta_p.get("dic"), "25663585")
        self.assertEqual(veta_p.get("typ_ds"), "P")
        self.assertIsNone(veta_p.get("c_ufo"), "not an attribute of DPSVD2")
        self.assertIsNone(veta_p.get("email"))
        rows = {row.get("mesic"): row for row in form.findall("VetaO")}
        self.assertEqual(len(rows), 12)
        self.assertEqual(
            dict(rows["3"].attrib),
            {"mesic": "3", "kc_dpsi01": "15000.00", "kc_dpsi02": "15000.00",
             "kc_dpsi08a": "15000.00", "kc_dpsi10": "15000.00"})
        self.assertEqual(dict(rows["1"].attrib), {"mesic": "1"})
        total = form.find("VetaS")
        self.assertEqual(total.get("s_kc_dpsi01"), "18000.00")
        # No total over a column with no cell: the portal's check reads a
        # written "0.00" against twelve empty months as a difference.
        self.assertIsNone(total.get("s_kc_dpsi07"))
        self.assertIsNone(total.get("s_kc_dpsi09"))
        self.assertEqual(total.get("s_kc_dpsi10"), "15000.00")
        self.assertIsNone(form.find("VetaB"))
        self.assertIsNone(form.find("VetaR"))

    def test_corrections_and_a_declaration_are_for_natural_persons(self):
        self._withhold("2025-03-20", 7000.0, account=self.tax_po)
        legal = self._statement(
            income_kind="771", account_ids=[Command.set(self.tax_po.ids)])
        legal.action_compute()
        legal.line_ids.filtered(lambda l: l.month == 3).declaration = 100.0
        with self.assertRaisesRegex(UserError, "natural persons only"):
            legal.action_export_xml()
        natural = self._statement()
        self._withhold("2025-03-20", 5000.0)
        natural.action_compute()
        natural.correction_ids = [Command.create({
            "wrong_year": 2025, "wrong_month": 2, "fix_year": 2025,
            "fix_month": 3, "amount": -150.0,
            "refunded_on": "2025-03-31"})]
        root = self._exported(natural)
        row = root.find("DPSVD2/VetaB")
        self.assertEqual(
            dict(row.attrib),
            {"rok_nespr": "2025", "mesic_nespr": "2", "rok_opr": "2025",
             "mesic_opr": "3", "kc_castka": "-150.00",
             "d_vracprepl": "31.03.2025"})

    def test_a_dodatecne_is_the_difference_against_the_original(self):
        self._withhold("2025-03-20", 15000.0)
        original = self._statement()
        original.action_compute()
        original.action_export_xml()
        original.action_submit()
        self.assertEqual(original.state, "submitted")
        with self.assertRaises(UserError):
            original.line_ids[0].withheld = 1.0
        self._withhold("2025-03-28", 1500.0)
        amended = self._statement(
            filing_type="D", original_return_id=original.id)
        amended.action_compute()
        self.assertEqual(self._rows(amended, "additional_diff"), {3: 1500.0})
        with self.assertRaisesRegex(UserError, "d_zjist"):
            amended.action_export_xml()
        amended.write({
            "discovery_date": "2026-05-04",
            "additional_reason": "Dodatečně zjištěná výplata podílu na zisku "
            "za březen 2025, ze které nebyla daň sražena a odvedena včas."})
        root = self._exported(amended)
        self.assertEqual(root.find("DPSVD2/VetaD").get("d_zjist"), "04.05.2026")
        reasons = root.findall("DPSVD2/VetaR")
        self.assertEqual(len(reasons), 2)
        self.assertTrue(all(len(r.get("t_prilohy")) <= 72 for r in reasons))
        self.assertEqual(reasons[0].get("kod_sekce"), "D")
        self.assertEqual(
            root.find("DPSVD2/VetaO[@mesic='3']").get("kc_dpsi09"), "1500.00")

    def test_an_ordinary_statement_carries_no_difference(self):
        self._withhold("2025-03-20", 15000.0)
        statement = self._statement()
        statement.action_compute()
        statement.line_ids.filtered(
            lambda l: l.month == 3).additional_diff = 10.0
        with self.assertRaisesRegex(UserError, "dodatečné vyúčtování only"):
            statement.action_export_xml()

    def test_an_assessment_needs_its_reference(self):
        self._withhold("2025-03-20", 15000.0)
        statement = self._statement()
        statement.action_compute()
        march = statement.line_ids.filtered(lambda l: l.month == 3)
        march.assessed = 2000.0
        with self.assertRaisesRegex(UserError, "č. j."):
            statement.action_export_xml()
        march.assessed_ref = "1234567/25/2001-52521-108052"
        root = self._exported(statement)
        row = root.find("DPSVD2/VetaO[@mesic='3']")
        self.assertEqual(row.get("kc_dpsi07"), "2000.00")
        self.assertEqual(row.get("kc_dpsi08a"), "13000.00")
        self.assertEqual(row.get("cj_dpsi07"), "1234567/25/2001-52521-108052")

    # ------------------------------------------------------------------
    # Readiness: the panel names what the export refuses in the company's
    # master data and what the computation leaves out. Matched on the items'
    # keys and on the message the export raises, never on English text; the
    # messages are compared in Czech where Czech is installed.
    # ------------------------------------------------------------------
    def _lang_env(self, record):
        lang = "cs_CZ" if self.env["res.lang"].search_count(
            [("code", "=", "cs_CZ"), ("active", "=", True)]) else "en_US"
        return record.with_context(lang=lang)

    @staticmethod
    def _keys(record, blocking=None):
        return {
            item["key"] for item in record._cssk_readiness_issues()
            if blocking is None or item["blocking"] == blocking
        }

    def test_readiness_a_ready_company_blocks_nothing_and_exports(self):
        self._withhold("2025-03-20", 1500.0)
        statement = self._statement()
        self.assertFalse(self._keys(statement, blocking=True))
        statement.action_compute()
        self._exported(statement)

    def test_readiness_a_missing_tax_office_blocks_and_the_export_says_so(self):
        self._withhold("2025-03-20", 1500.0)
        statement = self._statement()
        statement.action_compute()
        self.company.l10n_cssk_tax_authority_id = False
        statement = self._lang_env(statement)
        item = next(i for i in statement._cssk_readiness_issues()
                    if i["key"] == "cz_tax_office")
        self.assertTrue(item["blocking"])
        self.assertTrue(statement.cssk_readiness_blocking)
        with self.assertRaises(UserError) as caught:
            statement.action_export_xml()
        self.assertIn(item["message"], str(caught.exception))
        self.assertEqual(statement.state, "preview")

    def test_readiness_who_files_is_asked_as_on_the_dph_forms(self):
        statement = self._statement()
        self.company.l10n_cssk_person_type_id = False
        self.assertIn("person_type", self._keys(statement, blocking=False))
        self.company.l10n_cssk_person_type_id = self.env.ref(
            "l10n_cssk_core.cz_person_type_po")
        self.assertFalse({"person_type", "cz_signatory"}
                         & self._keys(statement))
        self.company.l10n_cz_epo_signatory_last_name = False
        self.assertIn("cz_signatory", self._keys(statement, blocking=False))

    def test_readiness_a_draft_entry_on_the_account_is_named(self):
        statement = self._statement()
        self.assertNotIn("cz_wht_draft_entries", self._keys(statement))
        draft = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.misc.id,
            "date": "2025-06-10",
            "line_ids": [
                Command.create({"account_id": self.payable.id,
                                "debit": 300.0}),
                Command.create({"account_id": self.tax_fo.id,
                                "credit": 300.0}),
            ]})
        # Another kind's account, and a payment after the cutoff: not read.
        for day, account in (("2025-06-10", self.tax_po),
                             ("2026-03-02", self.tax_fo)):
            self.env["account.move"].create({
                "move_type": "entry", "journal_id": self.misc.id,
                "date": day,
                "line_ids": [
                    Command.create({"account_id": self.payable.id,
                                    "debit": 10.0}),
                    Command.create({"account_id": account.id,
                                    "credit": 10.0}),
                ]})
        items = [i for i in statement._cssk_readiness_issues()
                 if i["key"] == "cz_wht_draft_entries"]
        self.assertEqual([(i["model"], i["res_id"], i["blocking"])
                          for i in items],
                         [("account.move", draft.id, False)])
        draft.action_post()
        self.assertNotIn("cz_wht_draft_entries", self._keys(statement))

    def test_readiness_an_account_shared_by_both_kinds_is_named(self):
        fo = self._statement()
        po = self._statement(income_kind="771",
                             account_ids=[Command.set(self.tax_po.ids)])
        self.assertNotIn("cz_wht_shared_account", self._keys(fo))
        po.account_ids = [Command.set((self.tax_po | self.tax_fo).ids)]
        items = [i for i in fo._cssk_readiness_issues()
                 if i["key"] == "cz_wht_shared_account"]
        self.assertEqual([(i["model"], i["res_id"], i["blocking"])
                          for i in items],
                         [("l10n.cz.withholding.statement", po.id, False)])
        self.assertIn("cz_wht_shared_account", self._keys(po))

    def test_readiness_the_form_carries_the_panel(self):
        arch = self.env["l10n.cz.withholding.statement"].get_views(
            [(False, "form")])["views"]["form"]["arch"]
        self.assertIsNotNone(etree.fromstring(arch).find(
            ".//div[@name='cssk_readiness_panel']"))
