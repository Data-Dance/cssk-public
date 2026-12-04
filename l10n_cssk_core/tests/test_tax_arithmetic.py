# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Czech and Slovak VAT arithmetic, pinned to the cent.

Odoo owns the computation; these tests own what it must produce for us. Every
exported document downstream -- ISDOC, the Peppol invoice, the kontrolný výkaz
and the kontrolní hlášení -- repeats these figures, and the recipient's
validator recomputes them, so a cent that moves between a line and its tax
total is a rejected document rather than a cosmetic difference.

Upstream is rewriting the tax engine so that the rounding rules are chosen by
the company's fiscal country (odoo/odoo#288585, which changes cents in its own
e-invoice fixtures). Hence a class per country even though 19.0 computes both
alike: the day that stops being true, the failing class says which country
moved. The figures go through ``_cssk_add_tax_details``, the same door our
modules use.

The company currency of the test chart stands in for CZK and EUR: all three
round to 0.01, which is the only property the arithmetic depends on.
"""
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged


class TaxArithmeticCase(AccountTestInvoicingCommon):
    country_xmlid = None
    rates = ()

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.change_company_country(cls.company, cls.env.ref(cls.country_xmlid))
        cls.foreign = cls.setup_other_currency("CHF")
        Tax = cls.env["account.tax"]
        cls.tax = {}
        cls.tax_included = {}
        for rate in cls.rates:
            cls.tax[rate] = Tax.create({
                "name": "VAT %s %%" % rate, "amount_type": "percent",
                "amount": rate, "type_tax_use": "sale",
                "price_include_override": "tax_excluded",
            })
            cls.tax_included[rate] = Tax.create({
                "name": "VAT %s %% in price" % rate, "amount_type": "percent",
                "amount": rate, "type_tax_use": "sale",
                "price_include_override": "tax_included",
            })

    def assertDocument(self, lines, per_line, totals, method="round_globally",
                       currency=None, rate=1.0):
        """Compute a document of ``lines`` = ``(price_unit, quantity,
        discount, tax)`` and compare it with the expected figures.

        ``per_line`` is one ``(untaxed, tax)`` pair per line the way a
        document prints it: the line's rounded base with its share of the
        document's rounding difference, and its tax. ``totals`` is
        ``(untaxed, tax, untaxed in company currency, tax in company currency)``.
        """
        self.assertEqual(
            self._compute(lines, method, currency, rate), (per_line, totals))

    def _compute(self, lines, method, currency, rate):
        self.company.tax_calculation_rounding_method = method
        AccountTax = self.env["account.tax"]
        currency = currency or self.company.currency_id
        base_lines = [
            AccountTax._prepare_base_line_for_taxes_computation(
                None, price_unit=price_unit, quantity=quantity,
                discount=discount, tax_ids=tax, currency_id=currency, rate=rate)
            for price_unit, quantity, discount, tax in lines
        ]
        AccountTax._cssk_add_tax_details(base_lines, self.company)
        per_line = []
        totals = [0.0, 0.0, 0.0, 0.0]
        for base_line in base_lines:
            details = base_line["tax_details"]
            untaxed = (details["total_excluded_currency"]
                       + details["delta_total_excluded_currency"])
            tax = sum(t["tax_amount_currency"] for t in details["taxes_data"])
            per_line.append((round(untaxed, 2), round(tax, 2)))
            totals[0] += untaxed
            totals[1] += tax
            totals[2] += (details["total_excluded"]
                          + details["delta_total_excluded"])
            totals[3] += sum(t["tax_amount"] for t in details["taxes_data"])
        return per_line, tuple(round(amount, 2) for amount in totals)


@tagged("post_install", "-at_install")
class TestTaxArithmeticCz(TaxArithmeticCase):
    country_xmlid = "base.cz"
    rates = (21, 12)

    def _mixed(self):
        t21, t12 = self.tax[21], self.tax[12]
        return [(29.90, 0.333, 0, t21), (115.55, 7, 12.5, t21),
                (0.07, 13, 0, t12), (1999.99, 1, 33.33, t12)]

    def test_tax_rounded_per_rate_not_per_line(self):
        """3 x 1.03 at 21 %: 0.6489 is 0.65 on the document, and the lines
        share it; rounding each line first would make it 0.66."""
        lines = [(1.03, 1, 0, self.tax[21])] * 3
        self.assertDocument(
            lines, [(1.03, 0.21), (1.03, 0.22), (1.03, 0.22)],
            (3.09, 0.65, 3.09, 0.65))
        self.assertDocument(
            lines, [(1.03, 0.22), (1.03, 0.22), (1.03, 0.22)],
            (3.09, 0.66, 3.09, 0.66), method="round_per_line")

    def test_prices_including_tax_keep_the_gross(self):
        """Retail prices: whatever the method, base plus tax is the 39.95 the
        customer paid. Globally, 29.97 / 1.21 is 24.77 + 5.20."""
        i21, i12 = self.tax_included[21], self.tax_included[12]
        lines = [(9.99, 1, 0, i21)] * 3 + [(4.99, 2, 0, i12)]
        self.assertDocument(
            lines, [(8.25, 1.74), (8.26, 1.73), (8.26, 1.73), (8.91, 1.07)],
            (33.68, 6.27, 33.68, 6.27))
        self.assertDocument(
            lines, [(8.26, 1.73), (8.26, 1.73), (8.26, 1.73), (8.91, 1.07)],
            (33.69, 6.26, 33.69, 6.26), method="round_per_line")

    def test_two_rates_quantities_and_discounts(self):
        per_line = [(9.96, 2.09), (707.74, 148.63), (0.91, 0.11), (1333.39, 160.01)]
        totals = (2052.0, 310.84, 2052.0, 310.84)
        self.assertDocument(self._mixed(), per_line, totals)
        self.assertDocument(self._mixed(), per_line, totals, method="round_per_line")

    def test_foreign_currency_invoice(self):
        """An invoice in a foreign currency at 25.125 to one: the document
        figures do not depend on the method, the company-currency ones do --
        globally the unrounded totals are converted, per line each rounded
        line is."""
        per_line = [(9.96, 2.09), (707.74, 148.63), (0.91, 0.11), (1333.39, 160.01)]
        self.assertDocument(
            self._mixed(), per_line, (2052.0, 310.84, 51556.6, 7809.69),
            currency=self.foreign, rate=1 / 25.125)
        self.assertDocument(
            self._mixed(), per_line, (2052.0, 310.84, 51556.5, 7809.85),
            method="round_per_line", currency=self.foreign, rate=1 / 25.125)

    def test_negative_lines(self):
        """A return and a deducted amount on the same document: the tax is
        21 % of the net 455.53125, not the sum of three rounded taxes."""
        t21 = self.tax[21]
        self.assertDocument(
            [(115.55, 7, 12.5, t21), (115.55, -2, 12.5, t21), (-50.0, 1, 0, t21)],
            [(707.74, 148.62), (-202.21, -42.46), (-50.0, -10.5)],
            (455.53, 95.66, 455.53, 95.66))


@tagged("post_install", "-at_install")
class TestTaxArithmeticSk(TaxArithmeticCase):
    country_xmlid = "base.sk"
    rates = (23, 19, 5)

    def _mixed(self):
        t23, t19, t5 = self.tax[23], self.tax[19], self.tax[5]
        return [(29.90, 0.333, 0, t23), (115.55, 7, 12.5, t23),
                (0.07, 13, 0, t19), (1999.99, 1, 33.33, t5)]

    def test_tax_rounded_per_rate_not_per_line(self):
        """3 x 1.03 at 23 %: 0.7107 is 0.71 on the document, and the lines
        share it; rounding each line first would make it 0.72."""
        lines = [(1.03, 1, 0, self.tax[23])] * 3
        self.assertDocument(
            lines, [(1.03, 0.23), (1.03, 0.24), (1.03, 0.24)],
            (3.09, 0.71, 3.09, 0.71))
        self.assertDocument(
            lines, [(1.03, 0.24), (1.03, 0.24), (1.03, 0.24)],
            (3.09, 0.72, 3.09, 0.72), method="round_per_line")

    def test_prices_including_tax_keep_the_gross(self):
        """Retail prices at all three rates: whatever the method, base plus
        tax is the 44.42 the customer paid. Globally, 29.97 / 1.23 is
        24.37 + 5.60."""
        i23, i19, i5 = (self.tax_included[rate] for rate in (23, 19, 5))
        lines = ([(9.99, 1, 0, i23)] * 3
                 + [(4.99, 2, 0, i19), (1.49, 3, 0, i5)])
        self.assertDocument(
            lines,
            [(8.13, 1.86), (8.12, 1.87), (8.12, 1.87), (8.39, 1.59), (4.26, 0.21)],
            (37.02, 7.4, 37.02, 7.4))
        self.assertDocument(
            lines,
            [(8.12, 1.87), (8.12, 1.87), (8.12, 1.87), (8.39, 1.59), (4.26, 0.21)],
            (37.01, 7.41, 37.01, 7.41), method="round_per_line")

    def test_three_rates_quantities_and_discounts(self):
        per_line = [(9.96, 2.29), (707.74, 162.78), (0.91, 0.17), (1333.39, 66.67)]
        totals = (2052.0, 231.91, 2052.0, 231.91)
        self.assertDocument(self._mixed(), per_line, totals)
        self.assertDocument(self._mixed(), per_line, totals, method="round_per_line")

    def test_foreign_currency_invoice(self):
        """An invoice in a foreign currency at 25.125 per euro: the document
        figures do not depend on the method, the company-currency ones do --
        globally the unrounded totals are converted, per line each rounded
        line is."""
        per_line = [(9.96, 2.29), (707.74, 162.78), (0.91, 0.17), (1333.39, 66.67)]
        self.assertDocument(
            self._mixed(), per_line, (2052.0, 231.91, 81.67, 9.23),
            currency=self.foreign, rate=25.125)
        self.assertDocument(
            self._mixed(), per_line, (2052.0, 231.91, 81.68, 9.23),
            method="round_per_line", currency=self.foreign, rate=25.125)

    def test_negative_lines(self):
        """A return and a deducted amount on the same document: the tax is
        23 % of the net 455.53125, not the sum of three rounded taxes."""
        t23 = self.tax[23]
        self.assertDocument(
            [(115.55, 7, 12.5, t23), (115.55, -2, 12.5, t23), (-50.0, 1, 0, t23)],
            [(707.74, 162.78), (-202.21, -46.51), (-50.0, -11.5)],
            (455.53, 104.77, 455.53, 104.77))
