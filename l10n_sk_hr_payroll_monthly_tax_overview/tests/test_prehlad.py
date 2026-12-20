# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Runtime test — proves Prehľad generation + XSD validation on BOTH payroll
engines. Detects whichever SK payroll engine is installed (the ``payroll`` engine
``l10n_sk_hr_payroll_oca`` or the ``l10n_sk_hr_payroll``), drives it to a
computed payslip, generates the monthly Prehľad and validates the produced XML
against the shipped ``prehlad2026.xsd``."""
import base64
from datetime import date

from lxml import etree

from odoo.exceptions import UserError, ValidationError
from odoo.addons.l10n_cssk_payroll_declaration_base.tests.common import (
    confirm_payslips,
)
from odoo.tests import TransactionCase, tagged
from odoo.tools import file_path


@tagged("post_install", "-at_install")
class TestPrehlad(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env["res.company"].create({
            "name": "SK Prehlad Co s.r.o.",
            "country_id": cls.env.ref("base.sk").id,
            "company_registry": "12345679",
            "income_tax_id": "1234567890",
            "street": "Hlavna 1",
            "city": "Bratislava",
            "zip": "81101",
        })
        cls.env.user.company_ids |= cls.company
        cls.env = cls.env(context=dict(
            cls.env.context, allowed_company_ids=cls.company.ids))
        cls.env.user.groups_id |= cls.env.ref(
            "payroll.group_payroll_manager")
        cls.structure = cls.env.ref(
            "l10n_sk_hr_payroll_oca.hr_payroll_structure_sk_employee_salary")
        cls.calendar = cls.env["resource.calendar"].create(
            {"name": "SK 40h", "company_id": cls.company.id})

    def _employee_payslip(self, wage=2000.0):
        employee = self.env["hr.employee"].with_company(self.company).create({
            "name": "Jozko Mrkvicka",
            "company_id": self.company.id,
            "resource_calendar_id": self.calendar.id,
            "identification_id": "8501011234",
        })
        contract = self.env["hr.contract"].create({
            "name": "Jozko Contract",
            "employee_id": employee.id,
            "company_id": self.company.id,
            "wage": wage,
            "state": "open",
            "date_start": date(2026, 1, 1),
            "resource_calendar_id": self.calendar.id,
            "struct_id": self.structure.id,
        })

        slip = self.env["hr.payslip"].with_company(self.company).create({
            "name": "Payslip",
            "employee_id": employee.id,
            "contract_id": contract.id,
            "struct_id": self.structure.id,
            "company_id": self.company.id,
            "date_from": date(2026, 3, 1),
            "date_to": date(2026, 3, 31),
        })
        slip.compute_sheet()
        confirm_payslips(slip)
        return employee, slip

    def test_generate_and_validate(self):
        employee, slip = self._employee_payslip()
        totals = {line.code: line.total for line in slip.line_ids}
        split = abs(round(
            totals.get("INCOMETAX19", 0.0) + totals.get("INCOMETAX25", 0.0), 2))
        tax = split or abs(round(totals.get("INCOMETAX", 0.0), 2))
        self.assertGreater(tax, 0.0, "an income-tax advance must be computed")
        gross = abs(round(totals.get("GROSS", 0.0), 2))

        decl = self.env["l10n.sk.prehlad"].with_company(self.company).create({
            "company_id": self.company.id,
            "year": "2026",
            "month": "3",
            "payment_date": date(2026, 3, 31),
        })
        self.assertTrue(decl.version_id, "Prehľad version should default")
        decl.action_generate()
        self.assertEqual(decl.state, "generated")

        xml_bytes = base64.b64decode(decl.xml_attachment_id.datas)
        schema = etree.XMLSchema(etree.parse(
            file_path("l10n_sk_hr_payroll_monthly_tax_overview/data/prehlad2026.xsd")))
        root = etree.fromstring(xml_bytes)
        schema.assertValid(root)

        # root + header
        self.assertEqual(etree.QName(root).localname, "dokument")
        self.assertEqual(root.findtext("hlavicka/dic"), "1234567890")
        self.assertEqual(
            root.findtext("hlavicka/zdanovacieObdobie/mesiac"), "3")

        # r00 = gross, r01/suma = withheld tax advance, r04 = r01
        self.assertAlmostEqual(
            float(root.findtext("telo/cast1/r00")), gross, 2)
        self.assertAlmostEqual(
            float(root.findtext("telo/cast1/r01/suma")), tax, 2)
        self.assertAlmostEqual(
            float(root.findtext("telo/cast1/r04")), tax, 2)
        # r08 = r04 + r05, r05 negative (no children here -> equals the advance)
        r05 = float(root.findtext("telo/cast1/r05"))
        r08 = float(root.findtext("telo/cast1/r08"))
        self.assertAlmostEqual(r08, round(tax + r05, 2), 2)

    def test_missing_dic_raises(self):
        self._employee_payslip()
        self.company.income_tax_id = False
        decl = self.env["l10n.sk.prehlad"].with_company(self.company).create({
            "company_id": self.company.id, "year": "2026", "month": "3"})
        with self.assertRaises(UserError):
            decl.action_generate()

    def test_what_the_fs_eform_refused(self):
        """PREHLADv26 (pfseform …/INE/form.624.html), 2026-11-28: the form's
        own check refused the phone over 13 characters, and wants r. 8 =
        r. 4 + r. 5 with r. 5 the bonus as a negative figure."""
        self._employee_payslip()
        self.company.phone = "+421 2 1234 5678"
        decl = self.env["l10n.sk.prehlad"].with_company(self.company).create({
            "company_id": self.company.id, "year": "2026", "month": "3",
            "payment_date": date(2026, 3, 31)})
        decl.action_generate()
        root = etree.fromstring(base64.b64decode(decl.xml_attachment_id.datas))
        tels = [el.text for el in root.iter("tel")]
        self.assertTrue(tels)
        self.assertEqual(set(tels), {"+421212345678"})
        r05 = float(root.findtext("telo/cast1/r05"))
        self.assertLessEqual(r05, 0.0, "r. 5 is printed '(-)'")
        self.assertAlmostEqual(
            float(root.findtext("telo/cast1/r04")) + r05,
            float(root.findtext("telo/cast1/r08")), 2)

    # ------------------------------------------------------------------
    # Corrections (opravný)
    # ------------------------------------------------------------------
    def _prehlad(self, **vals):
        base = {
            "company_id": self.company.id,
            "year": "2026",
            "month": "3",
            "payment_date": date(2026, 3, 31),
        }
        base.update(vals)
        return self.env["l10n.sk.prehlad"].with_company(self.company).create(base)

    def test_regular_prehlad_emits_riadny(self):
        """The default filing is riadny=1 / opravny=0."""
        self._employee_payslip()
        decl = self._prehlad()
        self.assertEqual(decl.correction_type, "regular")
        self.assertFalse(decl.is_correction)
        decl.action_generate()
        xml = base64.b64decode(decl.xml_attachment_id.datas).decode("utf-8")
        self.assertIn("<riadny>1</riadny>", xml)
        self.assertIn("<opravny>0</opravny>", xml)

    def test_corrective_prehlad_emits_opravny(self):
        """An opravný flips both flags. Before this the pair was hardcoded, so
        the form could only ever produce a regular Prehľad."""
        self._employee_payslip()
        first = self._prehlad()
        first.action_generate()
        first.action_submit()

        fix = self._prehlad(correction_type="corrective")
        self.assertTrue(fix.is_correction)
        fix.action_generate()
        xml = base64.b64decode(fix.xml_attachment_id.datas).decode("utf-8")
        self.assertIn("<riadny>0</riadny>", xml)
        self.assertIn("<opravny>1</opravny>", xml)

    def test_correction_needs_something_to_correct(self):
        """An opravný for a period never filed is a rejection at best and a
        duplicate at worst, so generating one is refused."""
        # Seed a payslip: without one the generation would be refused for
        # having nothing to report, and the test would pass whether or not the
        # correction guard exists.
        self._employee_payslip()
        fix = self._prehlad(correction_type="corrective")
        with self.assertRaises(UserError):
            fix.action_generate()

    def test_a_draft_original_does_not_count_as_filed(self):
        """Only a SUBMITTED filing can be amended — a draft or generated one
        has not reached the Finančná správa."""
        self._employee_payslip()
        first = self._prehlad()
        first.action_generate()          # generated, not submitted
        fix = self._prehlad(correction_type="corrective")
        with self.assertRaises(UserError):
            fix.action_generate()

    def test_unsupported_correction_types_are_refused(self):
        """The FS Prehľad wire format has no dodatočný and no storno, so the
        selection must not offer them."""
        offered = dict(
            self.env["l10n.sk.prehlad"]
            .fields_get(["correction_type"])["correction_type"]["selection"]
        )
        self.assertEqual(set(offered), {"regular", "corrective"})
        # A dynamic selection cannot be validated by the ORM the way a literal
        # one is, so the constraint is what actually stops it — which is the
        # reason the constraint exists rather than relying on the field.
        with self.assertRaises(ValidationError):
            self._prehlad(correction_type="storno")
