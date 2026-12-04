# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The 19.0.1.6.0 upgrade of l10n_cssk_payment_symbols leaves alone the
payments of an OCA payment order whose file already went to the bank."""

import importlib.util

from odoo import Command
from odoo.tools.misc import file_path
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

MIGRATION = "l10n_cssk_payment_symbols/migrations/19.0.1.6.0/post-migrate.py"


@tagged("post_install", "-at_install")
class TestMigrationSentOrders(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids |= cls.env.ref(
            "account_payment_order.group_account_payment"
        )
        cls.mode = cls.env["account.payment.mode"].create({
            "name": "Manual out",
            "company_id": cls.env.company.id,
            "payment_method_id": cls.env.ref(
                "account.account_payment_method_manual_out").id,
            "bank_account_link": "fixed",
            "fixed_journal_id": cls.company_data["default_journal_bank"].id,
        })
        spec = importlib.util.spec_from_file_location(
            "cssk_symbols_160_post_migrate", file_path(MIGRATION))
        cls.migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.migration)

    def _bill(self):
        # Old rule: digits of the Bill Reference (20260042). New rule: the
        # symbol the supplier asked for in the Payment Reference (7777).
        bill = self.env["account.move"].create({
            "move_type": "in_invoice",
            "partner_id": self.partner_a.id,
            "invoice_date": "2026-07-01",
            "ref": "FAK-2026-0042",
            "payment_reference": "7777",
            "invoice_line_ids": [Command.create({
                "name": "stuff", "quantity": 1, "price_unit": 100.0})],
        })
        bill.action_post()
        return bill

    def _payment_in_order(self, bill, order_state):
        order = self.env["account.payment.order"].create({
            "payment_mode_id": self.mode.id,
            "payment_type": "outbound",
        })
        self.env.cr.execute(
            "UPDATE account_payment_order SET state = %s WHERE id = %s",
            (order_state, order.id))
        payment = self.env["account.payment"].create({
            "payment_type": "outbound",
            "partner_type": "supplier",
            "partner_id": self.partner_a.id,
            "amount": 100.0,
            "journal_id": self.company_data["default_journal_bank"].id,
            "payment_order_id": order.id,
            "invoice_ids": [Command.set(bill.ids)],
        })
        return payment

    def _set_old_symbol(self, records):
        for record in records:
            self.env.cr.execute(
                "UPDATE %s SET l10n_cssk_variable_symbol = '20260042' "
                "WHERE id = %%s" % record._table, (record.id,))
        records.invalidate_recordset(["l10n_cssk_variable_symbol"])

    def test_sent_order_payments_keep_their_symbol(self):
        bill = self._bill()
        confirmed = self._payment_in_order(bill, "open")
        generated = self._payment_in_order(bill, "generated")
        uploaded = self._payment_in_order(bill, "uploaded")
        self._set_old_symbol(bill)
        self._set_old_symbol(confirmed | generated | uploaded)
        self.env.invalidate_all()

        self.migration.migrate(self.env.cr, "19.0.1.5.1")
        self.env.invalidate_all()

        self.assertEqual(bill.l10n_cssk_variable_symbol, "7777")
        self.assertEqual(confirmed.l10n_cssk_variable_symbol, "7777")
        self.assertEqual(generated.l10n_cssk_variable_symbol, "20260042")
        self.assertEqual(uploaded.l10n_cssk_variable_symbol, "20260042")
