from freezegun import freeze_time

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestDefaultPeriod(TransactionCase):
    """A new declaration opens on the last closed month — the one that is
    due — and not on the month still running. In January that is December
    of the year before."""

    def _reports(self):
        """Every installed declaration that takes the mixin's year and month
        (the Slovak ELDP sets its own year)."""
        names = self.env["cssk.payroll.declaration.mixin"]._inherit_children
        return [self.env[name] for name in names
                if not self.env[name]._abstract
                and name != "l10n.sk.eldp"]

    def test_the_last_closed_month(self):
        Mixin = self.env["cssk.payroll.declaration.mixin"]
        with freeze_time("2026-07-03"):
            self.assertEqual(str(Mixin._default_period_month()), "2026-06-01")
        with freeze_time("2026-01-15"):
            self.assertEqual(str(Mixin._default_period_month()), "2025-12-01")

    def test_a_new_declaration_opens_on_it(self):
        reports = self._reports()
        if not reports:
            self.skipTest("no payroll declaration is installed")
        companies = {}
        for Report in reports:
            # A report opens only in a company of its own country.
            code = Report._country_code
            if code and code not in companies:
                country = self.env["res.country"].search(
                    [("code", "=", code)], limit=1)
                companies[code] = self.env["res.company"].create({
                    "name": "Declarations %s" % code,
                    "country_id": country.id})
                self.env.user.company_ids |= companies[code]
            if code:
                Report = Report.with_company(companies[code])
            with freeze_time("2026-01-15"):
                vals = Report.default_get(["year", "month"])
            self.assertEqual((vals.get("year"), vals.get("month")),
                             ("2025", "12"), Report._name)
            with freeze_time("2026-07-03"):
                vals = Report.default_get(["year", "month"])
            self.assertEqual((vals.get("year"), vals.get("month")),
                             ("2026", "6"), Report._name)
