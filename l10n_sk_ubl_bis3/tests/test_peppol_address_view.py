# -*- coding: utf-8 -*-
"""The contact form shows the Peppol scheme and endpoint in the labelled row."""

from lxml import etree

from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPeppolAddressView(TransactionCase):

    def test_scheme_and_endpoint_sit_in_the_peppol_address_row(self):
        arch = self.env['res.partner'].get_views([(False, 'form')])['views']['form']['arch']
        tree = etree.fromstring(arch)
        self.assertFalse(
            tree.xpath("//xpath"),
            "an inheritance instruction was left in the rendered view",
        )
        row = tree.xpath("//div[@name='l10n_sk_peppol_address']")
        self.assertEqual(len(row), 1)
        names = [f.get('name') for f in row[0].iter('field')]
        # account_peppol puts an invisible helper just before the scheme, so
        # it follows it into the row; only the visible pair matters here
        self.assertEqual(
            [n for n in names if n in ('peppol_eas', 'peppol_endpoint')],
            ['peppol_eas', 'peppol_endpoint'],
        )
        self.assertEqual(len(tree.xpath("//field[@name='peppol_eas']")), 1)
        self.assertEqual(len(tree.xpath("//field[@name='peppol_endpoint']")), 1)
