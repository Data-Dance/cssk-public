from dateutil.relativedelta import relativedelta
from lxml import etree

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestEcSummaryPeriodPicker(TransactionCase):
    """The period of an EC sales list is picked as a month or a quarter, and
    the form version and the kind of statement follow from it — as on the
    VAT return (cssk.statutory.period.mixin, l10n_cssk_core).

    The form used to ask for two free dates and a period type in its second
    column, with the version and the kind above them offering nothing until
    both dates were typed."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        sk = cls.env.ref("base.sk")
        # A company of its own: "the company's previous statement" must not
        # be whatever another test or an installed module left behind.
        cls.company = cls.env["res.company"].create({
            "name": "EC period picker", "country_id": sk.id,
            "account_fiscal_country_id": sk.id, "vat": "SK2020000004"})
        cls.env.user.company_ids |= cls.company
        # Out of the way of whatever vintages an installed country module
        # ships: two vintages of a far-away decade.
        cls.env["cssk.ec.summary.statement.version"].with_context(
            active_test=False).search([
                ("country_id", "=", sk.id),
                ("valid_from", "<=", "2069-12-31"),
                "|", ("valid_to", "=", False),
                ("valid_to", ">=", "2060-01-01"),
            ]).write({"valid_to": "2059-12-31"})

        def types():
            # Two kinds that file the same XML value, as the Czech opravné
            # and následné souhrnné hlášení both do (N): only the code tells
            # them apart.
            return [
                (0, 0, {"code": "B", "name": "Riadny", "fa_xml_value": "R",
                        "sequence": 10}),
                (0, 0, {"code": "O", "name": "Opravný", "fa_xml_value": "N",
                        "sequence": 20}),
                (0, 0, {"code": "E", "name": "Dodatočný", "fa_xml_value": "N",
                        "sequence": 30}),
            ]

        def template(name):
            return cls.env["ir.ui.view"].create({
                "name": name, "type": "qweb",
                "arch": "<t t-name='%s'><SV/></t>" % name})

        Version = cls.env["cssk.ec.summary.statement.version"]
        cls.v_old = Version.create({
            "name": "Picker 2060", "country_id": sk.id,
            "valid_from": "2060-01-01", "valid_to": "2064-12-31",
            "xml_template_ref_id": template("ec_picker_2060").id,
            "xml_root_element": "SV", "statement_type_ids": types(),
        })
        cls.v_new = Version.create({
            "name": "Picker 2065", "country_id": sk.id,
            "valid_from": "2065-01-01", "valid_to": "2069-12-31",
            "xml_template_ref_id": template("ec_picker_2065").id,
            "xml_root_element": "SV", "statement_type_ids": types(),
        })
        cls.Statement = cls.env["cssk.ec.summary.statement"].with_company(
            cls.company)

    def _type(self, version, code):
        return version.statement_type_ids.filtered(lambda t: t.code == code)

    def test_a_month_sets_the_dates_the_version_and_the_kind(self):
        form = Form(self.Statement)
        form.period_type = "month"
        # The picker writes the first day; any day of the month must do.
        form.date_from = "2062-02-17"
        self.assertEqual(str(form.date_from), "2062-02-01")
        self.assertEqual(str(form.date_to), "2062-02-28")
        self.assertEqual(form.version_id, self.v_old)
        self.assertEqual(form.statement_type_id, self._type(self.v_old, "B"))
        statement = form.save()
        self.assertEqual(
            (str(statement.date_from), str(statement.date_to)),
            ("2062-02-01", "2062-02-28"),
            "date_to is shown read-only and must still be saved")

    def test_a_quarter(self):
        form = Form(self.Statement)
        form.period_type = "month"
        form.date_from = "2064-02-01"
        self.assertEqual(str(form.date_to), "2064-02-29")
        form.period_type = "quarter"
        self.assertEqual(
            (str(form.date_from), str(form.date_to)),
            ("2064-01-01", "2064-03-31"))
        form.date_from = "2064-10-01"
        self.assertEqual(
            (str(form.date_from), str(form.date_to)),
            ("2064-10-01", "2064-12-31"))

    def test_moving_to_another_vintage_keeps_the_kind_by_its_code(self):
        form = Form(self.Statement)
        form.period_type = "month"
        form.date_from = "2062-05-01"
        form.statement_type_id = self._type(self.v_old, "E")
        form.date_from = "2066-05-01"
        self.assertEqual(form.version_id, self.v_new)
        self.assertEqual(
            form.statement_type_id, self._type(self.v_new, "E"),
            "a následné statement stays následné on the new form, though an "
            "opravné one files the same XML value")

    def test_a_version_that_cannot_be_filed_quarterly(self):
        self.v_old.allow_quarterly = False
        form = Form(self.Statement)
        form.period_type = "quarter"
        form.date_from = "2062-04-01"
        self.assertFalse(form.version_id)
        with self.assertRaises(ValidationError):
            self.Statement.create({
                "company_id": self.company.id, "period_type": "quarter",
                "date_from": "2062-04-01", "date_to": "2062-06-30",
                "version_id": self.v_old.id,
                "statement_type_id": self._type(self.v_old, "B").id,
            })

    def test_create_resolves_the_version_and_the_kind(self):
        statement = self.Statement.create({
            "company_id": self.company.id, "period_type": "quarter",
            "date_from": "2067-07-01", "date_to": "2067-09-30",
        })
        self.assertEqual(statement.version_id, self.v_new)
        self.assertEqual(
            statement.statement_type_id, self._type(self.v_new, "B"))

    def test_a_new_statement_opens_on_the_last_closed_period(self):
        today = fields.Date.context_today(self.Statement)
        form = Form(self.Statement)
        self.assertEqual(form.period_type, "month")
        self.assertEqual(
            form.date_to, today.replace(day=1) - relativedelta(days=1))
        self.assertEqual(form.date_from.day, 1)
        self.Statement.create({
            "company_id": self.company.id, "period_type": "quarter",
            "date_from": "2063-07-01", "date_to": "2063-09-30",
        })
        form = Form(self.Statement)
        self.assertEqual(form.period_type, "quarter",
                         "a company that files quarterly gets quarters")
        self.assertEqual(form.date_from.month % 3, 1)
        # A statement cancelled — perhaps for the wrong period type — does
        # not decide the next one.
        self.Statement.create({
            "company_id": self.company.id, "period_type": "month",
            "date_from": "2063-10-01", "date_to": "2063-10-31",
            "state": "cancelled",
        })
        self.assertEqual(Form(self.Statement).period_type, "quarter")

    def test_the_form_uses_the_period_picker(self):
        arch = etree.fromstring(self.env["cssk.ec.summary.statement"].get_view(
            view_type="form")["arch"])
        picker = arch.xpath(
            "//field[@name='date_from'][@widget='cssk_period']")
        self.assertEqual(len(picker), 1)
        self.assertEqual(picker[0].get("readonly"),
                         "state not in ('draft', 'preview')")
        names = [f.get("name")
                 for f in arch.xpath("//sheet/group/group[1]//field")]
        self.assertLess(names.index("period_type"), names.index("date_from"))
        self.assertLess(names.index("date_to"), names.index("version_id"))
        self.assertLess(names.index("version_id"),
                        names.index("statement_type_id"))
        lines = arch.xpath("//field[@name='line_ids']/list")[0]
        self.assertGreaterEqual(int(lines.get("limit")), 200)

    def test_the_period_is_frozen_once_exported(self):
        statement = self.Statement.create({
            "company_id": self.company.id, "period_type": "month",
            "date_from": "2062-03-01", "date_to": "2062-03-31",
        })
        form = Form(statement)
        self.assertFalse(form._get_modifier("period_type", "readonly"))
        self.assertTrue(form._get_modifier("submission_reference", "invisible"))
        statement.state = "exported"
        form = Form(statement)
        self.assertTrue(form._get_modifier("period_type", "readonly"))
        self.assertFalse(
            form._get_modifier("submission_reference", "invisible"))

    def _exportable(self, **vals):
        statement = self.Statement.create(dict({
            "company_id": self.company.id, "period_type": "month",
            "date_from": "2062-03-01", "date_to": "2062-03-31",
        }, **vals))
        statement.state = "preview"
        return statement

    def test_the_export_refuses_a_period_that_is_not_a_month_or_quarter(self):
        """Saving stays permissive — a draft, or a historical filing as it
        was filed — and the export refuses."""
        statement = self._exportable(date_from="2062-03-05")
        with self.assertRaisesRegex(UserError, "first day of a month"):
            statement.action_export_xml()
        statement = self._exportable(date_to="2062-04-15")
        with self.assertRaisesRegex(UserError, "runs from 2062-03-01 to 2062-03-31"):
            statement.action_export_xml()
        # A quarter starts on its first month.
        statement = self._exportable(period_type="quarter",
                                     date_from="2062-02-01",
                                     date_to="2062-04-30")
        with self.assertRaisesRegex(UserError, "runs from 2062-01-01 to 2062-03-31"):
            statement.action_export_xml()

    def test_the_export_refuses_a_version_not_valid_for_the_period(self):
        statement = self._exportable(
            version_id=self.v_new.id,
            statement_type_id=self._type(self.v_new, "B").id)
        with self.assertRaisesRegex(UserError, "not valid for a monthly period"):
            statement.action_export_xml()

    def test_a_good_period_passes_the_check(self):
        self.assertTrue(self._exportable()._cssk_check_period_for_export())
