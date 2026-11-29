from dateutil.relativedelta import relativedelta
from lxml import etree

from odoo import fields
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestControlStatementPeriodPicker(TransactionCase):
    """The period of a control statement is picked as a month or a quarter,
    and the form version and the kind of statement follow from it — as on
    the VAT return (cssk.statutory.period.mixin, l10n_cssk_core).

    The kinds of statement belong to the country here, not to the version,
    so a move to another vintage keeps the very same kind."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        # A country no module ships a control statement for, so neither its
        # versions nor its kinds of statement meet anything installed.
        cls.country = cls.env.ref("base.at")
        cls.company = cls.env["res.company"].create({
            "name": "KV period picker", "country_id": cls.country.id,
            "account_fiscal_country_id": cls.country.id})
        cls.env.user.company_ids |= cls.company
        Type = cls.env["cssk.control.statement.type"]
        cls.t_regular, cls.t_corrective, cls.t_additional = (
            Type.create({"country_id": cls.country.id, "code": code,
                         "name": name, "fa_xml_value": code,
                         "sequence": sequence})
            for code, name, sequence in (
                ("R", "Riadny", 10), ("O", "Opravný", 20),
                ("D", "Dodatočný", 30)))

        def version(name, valid_from, valid_to):
            template = cls.env["ir.ui.view"].create({
                "name": name, "type": "qweb",
                "arch": "<t t-name='%s'><KV/></t>" % name})
            return cls.env["cssk.control.statement.version"].create({
                "name": name, "country_id": cls.country.id,
                "valid_from": valid_from, "valid_to": valid_to,
                "xml_template_ref_id": template.id,
                "xml_root_element": "KV", "threshold_value": 0.0,
                "threshold_currency_id": cls.env.ref("base.EUR").id,
            })

        cls.v_old = version("kv_picker_2060", "2060-01-01", "2064-12-31")
        cls.v_new = version("kv_picker_2065", "2065-01-01", False)
        cls.Statement = cls.env["cssk.control.statement"].with_company(
            cls.company)

    def test_a_month_sets_the_dates_the_version_and_the_kind(self):
        form = Form(self.Statement)
        form.period_type = "month"
        form.date_from = "2062-02-17"
        self.assertEqual(str(form.date_from), "2062-02-01")
        self.assertEqual(str(form.date_to), "2062-02-28")
        self.assertEqual(form.version_id, self.v_old)
        self.assertEqual(form.statement_type_id, self.t_regular)
        statement = form.save()
        self.assertEqual(str(statement.date_to), "2062-02-28")

    def test_moving_to_another_vintage_keeps_the_kind(self):
        form = Form(self.Statement)
        form.period_type = "quarter"
        form.date_from = "2064-11-01"
        self.assertEqual(
            (str(form.date_from), str(form.date_to)),
            ("2064-10-01", "2064-12-31"))
        form.statement_type_id = self.t_additional
        form.date_from = "2065-01-01"
        self.assertEqual(form.version_id, self.v_new)
        self.assertEqual(form.statement_type_id, self.t_additional)

    def test_create_resolves_the_version_and_the_kind(self):
        statement = self.Statement.create({
            "company_id": self.company.id, "period_type": "month",
            "date_from": "2070-03-01", "date_to": "2070-03-31",
        })
        self.assertEqual(statement.version_id, self.v_new)
        self.assertEqual(statement.statement_type_id, self.t_regular)

    def test_a_new_statement_opens_on_the_last_closed_period(self):
        today = fields.Date.context_today(self.Statement)
        form = Form(self.Statement)
        self.assertEqual(form.period_type, "month")
        self.assertEqual(
            form.date_to, today.replace(day=1) - relativedelta(days=1))
        self.Statement.create({
            "company_id": self.company.id, "period_type": "quarter",
            "date_from": "2063-07-01", "date_to": "2063-09-30",
        })
        self.assertEqual(Form(self.Statement).period_type, "quarter")

    def test_the_first_statement_follows_the_vat_return(self):
        """The control statement is filed for the tax period of the VAT
        return (SK § 78a ods. 1), so a company's first one takes the period
        type of its VAT returns."""
        if "cssk.vat.return" not in self.env:
            self.skipTest("l10n_cssk_vat_return_base is not installed")
        self.env["cssk.vat.return"].with_company(self.company).create({
            "company_id": self.company.id, "period_type": "quarter",
            "date_from": "2063-07-01", "date_to": "2063-09-30",
            "version_id": self._vat_version().id,
            "statement_type_id": self._vat_version().statement_type_ids.id,
        })
        self.assertEqual(Form(self.Statement).period_type, "quarter")
        # A company that moves to monthly VAT returns moves its control
        # statement with it, though its last control statement was quarterly.
        self.Statement.create({
            "company_id": self.company.id, "period_type": "quarter",
            "date_from": "2063-07-01", "date_to": "2063-09-30",
        })
        self.env["cssk.vat.return"].with_company(self.company).create({
            "company_id": self.company.id, "period_type": "month",
            "date_from": "2063-10-01", "date_to": "2063-10-31",
            "version_id": self._vat_version().id,
            "statement_type_id": self._vat_version().statement_type_ids.id,
        })
        self.assertEqual(Form(self.Statement).period_type, "month")

    def _vat_version(self):
        version = self.env["cssk.vat.return.version"].search(
            [("country_id", "=", self.country.id)], limit=1)
        if not version:
            template = self.env["ir.ui.view"].create({
                "name": "kv_picker_vat", "type": "qweb",
                "arch": "<t t-name='kv_picker_vat'><DPH/></t>"})
            version = self.env["cssk.vat.return.version"].create({
                "name": "kv_picker_vat", "country_id": self.country.id,
                "valid_from": "2060-01-01",
                "xml_template_ref_id": template.id,
                "xml_root_element": "DPH",
                "statement_type_ids": [(0, 0, {
                    "code": "R", "name": "Riadny", "fa_xml_value": "R"})],
            })
        return version

    def test_the_form_uses_the_period_picker(self):
        arch = etree.fromstring(self.env["cssk.control.statement"].get_view(
            view_type="form")["arch"])
        self.assertEqual(len(arch.xpath(
            "//field[@name='date_from'][@widget='cssk_period']")), 1)
        names = [f.get("name")
                 for f in arch.xpath("//sheet/group/group[1]//field")]
        self.assertLess(names.index("period_type"), names.index("date_from"))
        self.assertLess(names.index("date_to"), names.index("version_id"))
        self.assertLess(names.index("version_id"),
                        names.index("statement_type_id"))
