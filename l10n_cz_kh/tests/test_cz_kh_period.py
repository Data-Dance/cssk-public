from odoo.exceptions import UserError
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestCzKhPeriodType(TransactionCase):
    """§ 101e ZDPH: a legal person files its kontrolní hlášení for each
    calendar month (odst. 1), whatever its VAT period; a natural person files
    on the deadline of its VAT return (odst. 2), so quarterly where that is
    quarterly. A new statement opens accordingly."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cz = cls.env.ref("base.cz")
        cls.company = cls.env["res.company"].create({
            "name": "KH period type", "country_id": cz.id,
            "account_fiscal_country_id": cz.id, "vat": "CZ10000003"})
        cls.env.user.company_ids |= cls.company
        cls.Statement = cls.env["cssk.control.statement"].with_company(
            cls.company)
        version = cls.env["cssk.control.statement.version"].search(
            [("country_id", "=", cz.id)], limit=1)
        # A quarterly statement filed before: what a natural person's next
        # one follows.
        cls.quarterly = cls.Statement.create({
            "company_id": cls.company.id, "period_type": "quarter",
            "date_from": "2025-07-01", "date_to": "2025-09-30",
            "version_id": version.id,
        })

    def test_a_legal_person_files_monthly(self):
        self.company.l10n_cssk_person_type_id = self.env.ref(
            "l10n_cssk_core.cz_person_type_po")
        self.assertEqual(Form(self.Statement).period_type, "month")

    def test_a_natural_person_follows_its_previous_statement(self):
        self.company.l10n_cssk_person_type_id = self.env.ref(
            "l10n_cssk_core.cz_person_type_fo")
        self.assertEqual(Form(self.Statement).period_type, "quarter")

    def test_a_legal_person_cannot_export_a_quarterly_statement(self):
        """§ 101e odst. 1: refused at export, not on save — a draft, or a
        historical filing, may still hold it."""
        self.company.l10n_cssk_person_type_id = self.env.ref(
            "l10n_cssk_core.cz_person_type_po")
        self.quarterly.state = "preview"
        with self.assertRaisesRegex(UserError, "101e odst. 1"):
            self.quarterly.action_export_xml()

    def test_a_natural_person_may_export_a_quarterly_statement(self):
        self.company.l10n_cssk_person_type_id = self.env.ref(
            "l10n_cssk_core.cz_person_type_fo")
        self.quarterly.state = "preview"
        try:
            self.quarterly._cssk_preflight_export()
        except UserError as error:
            # Whatever else an empty fixture lacks, not this.
            self.assertNotIn("101e odst. 1", str(error))
