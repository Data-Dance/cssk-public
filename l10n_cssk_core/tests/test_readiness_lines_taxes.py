# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""``_cssk_lines_taxes``: which lines carry which tax, built in linear time.

Settings computes the readiness summary on every load, over a year of posted
lines. Grown one line at a time, each tax's recordset was copied on every
step: a customer database with about 50,000 tax lines took half a minute to
open Settings. The cost must not grow with the number of lines per tax.
"""
from unittest.mock import patch

from odoo.models import BaseModel
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestReadinessLinesTaxes(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Tax = cls.env["account.tax"]
        cls.child_a = Tax.create({
            "name": "Child A", "amount": 10, "type_tax_use": "none"})
        cls.child_b = Tax.create({
            "name": "Child B", "amount": 5, "type_tax_use": "none"})
        cls.group = Tax.create({
            "name": "Group", "amount_type": "group", "type_tax_use": "sale",
            "children_tax_ids": [(6, 0, (cls.child_a | cls.child_b).ids)]})
        cls.plain = cls.company_data["default_tax_sale"]
        # 40 lines on the plain tax, 20 on the group: more lines per tax
        # than distinct combinations, which is the shape of a real period.
        cls.invoice = cls.init_invoice(
            "out_invoice", amounts=[100 + i for i in range(60)],
            taxes=cls.plain, post=False)
        for line in cls.invoice.invoice_line_ids[40:]:
            line.tax_ids = cls.group
        cls.invoice.action_post()
        cls.lines = cls.invoice.line_ids.filtered(
            lambda l: l.tax_ids or l.tax_line_id)

    def _lines_taxes(self, lines):
        return self.env["cssk.statutory.submission.mixin"]._cssk_lines_taxes(lines)

    def test_each_tax_gets_its_lines_with_groups_flattened(self):
        out = self._lines_taxes(self.lines)
        self.assertEqual(set(out), {self.plain, self.child_a, self.child_b})
        expected = {
            tax: self.lines.filtered(
                lambda l, t=tax: t in (l.tax_ids | l.tax_line_id)
                .flatten_taxes_hierarchy())
            for tax in out}
        for tax, lines in out.items():
            self.assertEqual(lines, expected[tax], tax.name)
        self.assertEqual(len(out[self.plain].filtered("tax_ids")), 40)
        self.assertEqual(len(out[self.child_a].filtered("tax_ids")), 20)
        self.assertEqual(out[self.plain].move_id, self.invoice)

    def test_no_lines_no_taxes(self):
        self.assertEqual(self._lines_taxes(self.env["account.move.line"]), {})

    def test_the_cost_does_not_grow_with_the_lines(self):
        """One flattening per tax combination, no recordset union per line."""
        unions = []
        union = BaseModel.__or__

        def counting_or(records, other):
            unions.append(records._name)
            return union(records, other)

        flatten = type(self.env["account.tax"]).flatten_taxes_hierarchy
        with patch.object(BaseModel, "__or__", counting_or), \
                patch.object(type(self.env["account.tax"]),
                             "flatten_taxes_hierarchy", autospec=True,
                             side_effect=flatten) as flattened:
            self._lines_taxes(self.lines)
        combos = {(l.tax_ids._ids, l.tax_line_id.id) for l in self.lines}
        self.assertEqual(flattened.call_count, len(combos))
        # Unions of taxes happen inside the flattening, once per combination;
        # a union of lines would be once per line.
        self.assertEqual(unions.count("account.move.line"), 0)
