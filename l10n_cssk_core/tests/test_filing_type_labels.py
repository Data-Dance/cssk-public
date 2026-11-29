from lxml import etree

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestFilingTypeLabels(TransactionCase):
    """Each statutory filing names the kind of filing as its own form does —
    "Druh priznania" on the Slovak VAT return, "Druh kontrolního hlášení" on
    the Czech one — and not "Statement Type" / "Typ výkazu" on all of them.
    The shared field keeps a neutral label and is hidden for the countries
    that show their own."""

    # (model, country, module that brings the label, label as on the form)
    LABELS = [
        ("cssk.vat.return", "SK", "l10n_sk_vat_return", "Druh priznania"),
        ("cssk.vat.return", "CZ", "l10n_cz_vat_return", "Typ daňového přiznání"),
        ("cssk.control.statement", "SK", "l10n_sk_kv_dph",
         "Druh kontrolného výkazu"),
        ("cssk.control.statement", "CZ", "l10n_cz_kh",
         "Druh kontrolního hlášení"),
        ("cssk.ec.summary.statement", "SK", "l10n_sk_ec_sales",
         "Druh súhrnného výkazu"),
        ("cssk.ec.summary.statement", "CZ", "l10n_cz_ec_sales",
         "Druh souhrnného hlášení"),
        ("cssk.income.tax.return", "SK", "l10n_sk_dppo",
         "Druh daňového priznania"),
        ("cssk.income.tax.return", "CZ", "l10n_cz_dppo",
         "Typ daňového přiznání"),
    ]

    def _installed(self, module):
        return bool(self.env["ir.module.module"].search_count(
            [("name", "=", module), ("state", "=", "installed")]))

    def test_each_form_names_the_kind_of_filing(self):
        checked = 0
        for model, cc, module, label in self.LABELS:
            if model not in self.env or not self._installed(module):
                continue
            for lang in ("en_US", "sk_SK", "cs_CZ"):
                arch = etree.fromstring(self.env[model].with_context(
                    lang=lang).get_view(view_type="form")["arch"])
                fields = arch.xpath("//field[@name='statement_type_id']")
                own = [f for f in fields if f.get("string") == label]
                self.assertEqual(len(own), 1, (model, cc, lang))
                self.assertEqual(own[0].get("invisible"),
                                 "country_code != '%s'" % cc, (model, cc))
                # The shared field is the first; it hides for this country.
                self.assertIn("country_code == '%s'" % cc,
                              fields[0].get("invisible") or "", (model, cc))
            checked += 1
        if not checked:
            self.skipTest("no country filing module installed")

    def test_the_shared_field_is_neutral(self):
        for model in ("cssk.vat.return", "cssk.control.statement",
                      "cssk.ec.summary.statement", "cssk.income.tax.return"):
            if model not in self.env:
                continue
            self.assertEqual(
                self.env[model]._fields["statement_type_id"].string,
                "Filing Type", model)
