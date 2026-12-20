# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import UserError
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestSkVehicleExpense(AccountTestInvoicingCommon):
    @classmethod
    @AccountTestInvoicingCommon.setup_country("sk")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.tax = cls.env.ref(f"account.{cls.company.id}_vs_auto_23")
        cls.nondeductible = cls.company.l10n_sk_vehicle_nondeductible_account_id

    def _bill(self, net=100.0, tax=None):
        return self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.partner_a.id,
                "invoice_date": "2026-03-31",
                "company_id": self.company.id,
                "invoice_line_ids": [
                    Command.create(
                        {
                            "name": "PHL",
                            "quantity": 1.0,
                            "price_unit": net,
                            "tax_ids": [Command.set((tax or self.tax).ids)],
                        }
                    )
                ],
            }
        )

    # -- the VAT half: § 85n, in the tax repartition -------------------
    def test_defaults_are_the_two_statutory_ratios(self):
        self.assertEqual(self.company.l10n_sk_vehicle_vat_ratio, 50.0)
        self.assertEqual(self.company.l10n_sk_fuel_income_ratio, 80.0)
        self.assertEqual(self.nondeductible.code, "548000")

    def test_only_half_the_vat_is_deducted(self):
        bill = self._bill(net=100.0)
        bill.action_post()

        vat_lines = bill.line_ids.filtered("tax_line_id")
        deductible = vat_lines.filtered(
            lambda line: line.account_id.code.startswith("343")
        )
        lost = vat_lines.filtered(lambda line: line.account_id == self.nondeductible)
        self.assertEqual(sum(deductible.mapped("balance")), 11.50)
        self.assertEqual(sum(lost.mapped("balance")), 11.50)
        # The supplier still charged the full 23 %.
        self.assertEqual(bill.amount_total, 123.0)

    def _halves(self, bill):
        vat_lines = bill.line_ids.filtered("tax_line_id")
        deducted = vat_lines.filtered(
            lambda line: line.account_id.code.startswith("343"))
        return (
            round(sum(deducted.mapped("balance")), 2),
            round(sum((vat_lines - deducted).mapped("balance")), 2),
        )

    def test_the_deducted_half_takes_the_odd_cent(self):
        """Half of an odd VAT, rounded UP, is deducted; the rest is the cost.

        The three amounts are the VAT of three real bills, and the deducted
        figures are what the accountant filed for them. Odoo rounds both legs
        up and takes the cent that is then too many from the FIRST leg, so the
        undeducted leg has to come first.
        """
        for net, vat, deducted, cost in (
            (143.09, 32.91, 16.46, 16.45),
            (185.00, 42.55, 21.28, 21.27),
            (12.22, 2.81, 1.41, 1.40),
        ):
            with self.subTest(vat=vat):
                bill = self._bill(net=net)
                bill.action_post()
                self.assertEqual(bill.amount_tax, vat, "fixture")
                self.assertEqual(self._halves(bill), (deducted, cost))
                tagged_lines = bill.line_ids.filtered(
                    lambda line: line.tax_line_id and line.tax_tag_ids)
                self.assertEqual(
                    round(sum(tagged_lines.mapped("balance")), 2), deducted,
                    "the return reads the tagged leg")

    def test_the_odd_cent_of_a_credit_note_mirrors_the_bill(self):
        bill = self._bill(net=143.09)
        bill.move_type = "in_refund"
        # With the control statement installed a vendor credit note cannot be
        # posted without the supplier's numbers.
        bill.ref = "DOB-1"
        if "cssk_control_original_ref" in bill._fields:
            bill.cssk_control_original_ref = "FV-1"
        bill.action_post()
        self.assertEqual(self._halves(bill), (-16.46, -16.45))

    def test_the_purchase_tax_deducts_the_odd_cent_too(self):
        tax = self.env.ref(f"account.{self.company.id}_vs_auto_23_asset")
        bill = self._bill(net=143.09, tax=tax)
        bill.action_post()
        deducted = bill.line_ids.filtered(
            lambda line: line.tax_line_id
            and line.account_id.code.startswith("343"))
        self.assertEqual(round(sum(deducted.mapped("balance")), 2), 16.46)

    def test_upgrade_reorders_the_legs_of_taxes_that_exist(self):
        """A company loaded before 1.2.1 has the deducted leg first.

        The upgrade swaps the order by sequence alone: same six legs, same
        accounts and tags. A bill is split per document either way; the order
        decides what the tax computes on its own (``compute_all``).
        """
        import importlib.util
        import os
        legs = self.tax.repartition_line_ids.filtered(
            lambda line: line.repartition_type == "tax")
        # as shipped until 1.2.0: deducted first
        legs.filtered("use_in_tax_closing").sequence = 1
        (legs - legs.filtered("use_in_tax_closing")).sequence = 2
        self.env.invalidate_all()

        def computed():
            """The deducted leg as the tax alone computes it, outside a
            document: the order of the legs is all that decides there."""
            res = self.tax.compute_all(143.09, currency=self.company.currency_id)
            Rep = self.env["account.tax.repartition.line"]
            return sum(
                part["amount"] for part in res["taxes"]
                if Rep.browse(part["tax_repartition_line_id"]).use_in_tax_closing)

        self.assertEqual(computed(), 16.45,
                         "fixture: the old order deducts the smaller half")
        before = self._bill(net=143.09)
        before.action_post()
        self.assertEqual(self._halves(before), (16.46, 16.45),
                         "a bill is split per document whatever the order")
        snapshot = [
            (leg.id, leg.document_type, leg.account_id, leg.tag_ids,
             leg.factor_percent)
            for leg in self.tax.repartition_line_ids.sorted("id")]

        path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "migrations", "18.0.1.1.1", "post-migrate.py")
        spec = importlib.util.spec_from_file_location("vehicle_mig_121", path)
        mig = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mig)
        mig.migrate(self.env.cr, "19.0.1.2.0")
        self.env.invalidate_all()

        self.assertEqual(snapshot, [
            (leg.id, leg.document_type, leg.account_id, leg.tag_ids,
             leg.factor_percent)
            for leg in self.tax.repartition_line_ids.sorted("id")],
            "nothing but the order may change")
        for legs in (self.tax.invoice_repartition_line_ids,
                     self.tax.refund_repartition_line_ids):
            tax_legs = legs.filtered(
                lambda line: line.repartition_type == "tax")
            self.assertEqual(
                tax_legs.mapped("use_in_tax_closing"), [False, True])
        self.assertEqual(computed(), 16.46)
        after = self._bill(net=143.09)
        after.action_post()
        self.assertEqual(self._halves(after), (16.46, 16.45))
        # and a second run finds nothing to do
        Chart = self.env["account.chart.template"]
        self.assertEqual(
            Chart._l10n_sk_vehicle_order_repartition(self.company), 0)

    # -- § 85n per DOCUMENT: several lines, pinned VAT, mixed bills ------
    def _bill_of(self, lines, move_type="in_invoice"):
        """``lines``: (net, tax[, account]) per bill line."""
        bill = self.env["account.move"].create({
            "move_type": move_type,
            "partner_id": self.partner_a.id,
            "invoice_date": "2026-03-31",
            "company_id": self.company.id,
            "invoice_line_ids": [
                Command.create(dict(
                    name="x", quantity=1.0, price_unit=line[0],
                    tax_ids=[Command.set(line[1].ids)],
                    **({"account_id": line[2].id} if len(line) > 2 else {})))
                for line in lines
            ],
        })
        if move_type == "in_refund":
            bill.ref = "DOB-1"
            if "cssk_control_original_ref" in bill._fields:
                bill.cssk_control_original_ref = "FV-1"
        return bill

    def _legs(self, bill, tax):
        """(deducted, undeducted) VAT of ``tax`` posted on ``bill``."""
        legs = bill.line_ids.filtered(lambda line: line.tax_line_id == tax)
        deducted = legs.filtered(
            lambda line: line.tax_repartition_line_id.use_in_tax_closing)
        return (round(sum(deducted.mapped("balance")), 2),
                round(sum((legs - deducted).mapped("balance")), 2))

    def _both_methods(self):
        for method in ("round_per_line", "round_globally"):
            self.company.tax_calculation_rounding_method = method
            with self.subTest(method=method):
                yield method

    def _pin(self, bill, amount):
        """Pin the VAT of the 23 % group the way the tax-totals widget and
        the bill extraction do."""
        totals = bill.tax_totals
        groups = [group for subtotal in totals["subtotals"]
                  for group in subtotal["tax_groups"]]
        self.assertEqual(len(groups), 1, "fixture: one tax group")
        groups[0]["tax_amount_currency"] = amount
        bill.tax_totals = totals

    def test_several_lines_deduct_half_of_the_document_vat(self):
        """Half of the VAT of the DOCUMENT, rounded up — not of each line.

        Per line, 32.91 and 42.55 each round their half up and the bill
        deducted 37.74 of 75.46; with 2.81 more, 39.15 of 78.27.
        """
        for _method in self._both_methods():
            for nets, vat, deducted, cost in (
                ([143.09, 185.00], 75.46, 37.73, 37.73),
                ([143.09, 185.00, 12.22], 78.27, 39.14, 39.13),
                ([143.09], 32.91, 16.46, 16.45),
                ([185.00], 42.55, 21.28, 21.27),
                ([12.22], 2.81, 1.41, 1.40),
            ):
                with self.subTest(vat=vat):
                    bill = self._bill_of([(net, self.tax) for net in nets])
                    bill.action_post()
                    self.assertEqual(bill.amount_tax, vat, "fixture")
                    self.assertEqual(
                        self._legs(bill, self.tax), (deducted, cost))

    def test_a_credit_note_of_several_lines_mirrors_the_bill(self):
        for _method in self._both_methods():
            credit = self._bill_of(
                [(net, self.tax) for net in (143.09, 185.00, 12.22)],
                move_type="in_refund")
            credit.action_post()
            self.assertEqual(credit.amount_tax, 78.27, "fixture")
            self.assertEqual(self._legs(credit, self.tax), (-39.14, -39.13))

    def test_a_discount_line_counts_in_the_document_vat(self):
        for _method in self._both_methods():
            bill = self._bill_of(
                [(net, self.tax) for net in (143.09, 185.00, -12.22)])
            bill.action_post()
            vat = bill.amount_tax
            self.assertEqual(vat, 72.65, "fixture: 32.91 + 42.55 - 2.81")
            self.assertEqual(self._legs(bill, self.tax), (36.33, 36.32))

    def test_the_purchase_tax_splits_per_document_too(self):
        """The undeducted half goes to each line's own account; the deducted
        one is still half of the document's VAT."""
        tax = self.env.ref(f"account.{self.company.id}_vs_auto_23_asset")
        # This series' Slovak chart names no default asset account.
        asset = self.company_data["default_account_assets"] \
            or self.env["account.account"].create({
                "code": "022850", "name": "Dopravné prostriedky",
                "account_type": "asset_fixed",
                "company_ids": [Command.link(self.company.id)]})
        expense = self.company_data["default_account_expense"]
        for _method in self._both_methods():
            bill = self._bill_of(
                [(143.09, tax, asset), (185.00, tax, expense)])
            bill.action_post()
            self.assertEqual(bill.amount_tax, 75.46, "fixture")
            self.assertEqual(self._legs(bill, tax), (37.73, 37.73))
            self.assertAlmostEqual(
                sum(bill.line_ids.filtered(
                    lambda line: line.account_id in (asset | expense)
                ).mapped("balance")), 143.09 + 185.00 + 37.73, 2)

    def test_each_tax_of_a_mixed_bill_is_split_on_its_own(self):
        """Two vehicle taxes and an ordinary one on one bill."""
        ordinary = self.env.ref(f"account.{self.company.id}_vs_tuz_23")
        asset_tax = self.env.ref(
            f"account.{self.company.id}_vs_auto_23_asset")
        for _method in self._both_methods():
            bill = self._bill_of([
                (143.09, self.tax), (185.00, self.tax),      # 75.46
                (12.22, asset_tax), (12.22, asset_tax),      # 2 x 2.81
                (90.98, ordinary), (2.17, ordinary),
            ])
            bill.action_post()
            self.assertEqual(self._legs(bill, self.tax), (37.73, 37.73))
            asset_vat = round(sum(self._legs(bill, asset_tax)), 2)
            self.assertIn(asset_vat, (5.62, 5.63), "fixture")
            self.assertEqual(
                self._legs(bill, asset_tax)[0],
                self.company.currency_id.round(asset_vat / 2))
            plain = bill.line_ids.filtered(
                lambda line: line.tax_line_id == ordinary)
            self.assertEqual(len(plain), 1)
            self.assertAlmostEqual(
                bill.amount_tax,
                75.46 + asset_vat + plain.balance, 2,
                msg="no cent is created or lost between the taxes")
            self.assertIn(round(plain.balance, 2), (21.42, 21.43))

    def test_a_pinned_vat_keeps_its_total_and_deducts_half_of_it(self):
        """The supplier printed 75.47 where the lines make 75.46.

        Odoo puts the cent on the first tax line of the group; the pinned
        VAT must stay 75.47 and 37.74 of it is deducted. Then 78.30 against
        a computed 78.27, an even difference.
        """
        for _method in self._both_methods():
            for nets, computed, pinned, deducted, cost in (
                ([143.09, 185.00], 75.46, 75.47, 37.74, 37.73),
                ([143.09, 185.00], 75.46, 75.45, 37.73, 37.72),
                ([143.09, 185.00, 12.22], 78.27, 78.30, 39.15, 39.15),
                ([143.09], 32.91, 32.90, 16.45, 16.45),
            ):
                with self.subTest(pinned=pinned):
                    bill = self._bill_of([(net, self.tax) for net in nets])
                    self.assertEqual(bill.amount_tax, computed, "fixture")
                    self._pin(bill, pinned)
                    self.assertEqual(bill.amount_tax, pinned)
                    self.assertEqual(
                        self._legs(bill, self.tax), (deducted, cost))
                    untaxed = bill.amount_untaxed
                    bill.action_post()
                    self.assertEqual(bill.amount_tax, pinned)
                    self.assertEqual(bill.amount_total, round(untaxed + pinned, 2))
                    self.assertEqual(
                        self._legs(bill, self.tax), (deducted, cost))

    def test_pinning_a_mixed_bill_keeps_the_pinned_total(self):
        """The vehicle tax shares its tax group with the ordinary 23 %."""
        ordinary = self.env.ref(f"account.{self.company.id}_vs_tuz_23")
        for _method in self._both_methods():
            bill = self._bill_of([
                (143.09, self.tax), (185.00, self.tax), (90.98, ordinary)])
            pinned = round(bill.amount_tax + 0.01, 2)
            self._pin(bill, pinned)
            bill.action_post()
            self.assertEqual(bill.amount_tax, pinned)
            deducted, cost = self._legs(bill, self.tax)
            self.assertEqual(
                deducted,
                self.company.currency_id.round((deducted + cost) / 2))
            plain = bill.line_ids.filtered(
                lambda line: line.tax_line_id == ordinary)
            self.assertAlmostEqual(
                deducted + cost + plain.balance, pinned, 2)

    def test_a_foreign_currency_bill_is_split_in_its_own_currency(self):
        """Half of the VAT in the bill's currency, and a bill that balances."""
        foreign = self.setup_other_currency("USD")
        for pin in (False, True):
            with self.subTest(pin=pin):
                bill = self._bill_of(
                    [(143.09, self.tax), (185.00, self.tax)])
                bill.currency_id = foreign
                self.assertEqual(bill.amount_tax, 75.46, "fixture")
                vat = 75.46
                if pin:
                    vat = 75.47
                    self._pin(bill, vat)
                bill.action_post()
                legs = bill.line_ids.filtered(
                    lambda line: line.tax_line_id == self.tax)
                deducted = legs.filtered(
                    lambda line: line.tax_repartition_line_id.use_in_tax_closing)
                self.assertEqual(
                    round(sum(legs.mapped("amount_currency")), 2), vat)
                self.assertEqual(
                    round(sum(deducted.mapped("amount_currency")), 2),
                    foreign.round(vat / 2))
                self.assertFalse(self.company.currency_id.round(
                    sum(bill.line_ids.mapped("balance"))))
                self.assertTrue(all(
                    line.balance for line in legs), "both legs are converted")

    def test_a_pinned_vat_survives_a_later_edit_of_a_line_label(self):
        bill = self._bill_of([(143.09, self.tax), (185.00, self.tax)])
        self._pin(bill, 75.47)
        bill.invoice_line_ids[0].name = "PHL 95"
        bill.action_post()
        self.assertEqual(bill.amount_tax, 75.47)
        self.assertEqual(self._legs(bill, self.tax), (37.74, 37.73))

    def test_only_the_deducted_half_is_reported_on_the_return(self):
        """The whole point of doing this in the repartition."""
        bill = self._bill(net=100.0)
        bill.action_post()

        vat_lines = bill.line_ids.filtered("tax_line_id")
        tagged_lines = vat_lines.filtered(lambda line: line.tax_tag_ids)
        # 18.0 names its SK tax tags with the sign ("+21"); 19.0 does not.
        self.assertEqual(set(tagged_lines.mapped("tax_tag_ids.name")), {"+21"})
        self.assertEqual(sum(tagged_lines.mapped("balance")), 11.50)
        # The lost half carries no tag, so it reaches no row of the DPH return.
        untagged = vat_lines - tagged_lines
        self.assertEqual(untagged.account_id, self.nondeductible)
        self.assertFalse(untagged.tax_tag_ids)

    # -- the vehicle purchase: the undeducted half is capitalised -------
    def test_every_vehicle_tax_is_flagged_for_par_52zzzk(self):
        for xmlid in ("vs_auto_23", "vs_auto_19",
                      "vs_auto_23_asset", "vs_auto_19_asset"):
            tax = self.env.ref(f"account.{self.company.id}_{xmlid}")
            self.assertTrue(tax.l10n_sk_par85n, xmlid)
        stock = self.env.ref(f"account.{self.company.id}_vs_tuz_23")
        self.assertFalse(stock.l10n_sk_par85n)

    def test_the_purchase_tax_puts_the_undeducted_half_on_the_line_account(self):
        tax = self.env.ref(f"account.{self.company.id}_vs_auto_23_asset")
        legs = tax.repartition_line_ids.filtered(
            lambda line: line.repartition_type == "tax")
        undeducted = legs.filtered(lambda line: not line.account_id)
        self.assertEqual(len(undeducted), 2, "one per invoice and refund")
        self.assertFalse(any(undeducted.mapped("use_in_tax_closing")))
        self.assertFalse(undeducted.tag_ids)
        car_account = self.env["account.account"].create({
            "code": "022100", "name": "Osobné automobily",
            "account_type": "asset_fixed",
            "company_ids": [Command.link(self.company.id)],
        })
        bill = self._bill(net=100.0, tax=tax)
        bill.invoice_line_ids.account_id = car_account
        bill.action_post()
        on_line = bill.line_ids.filtered(
            lambda line: line.account_id == car_account)
        self.assertAlmostEqual(sum(on_line.mapped("balance")), 111.50, 2)
        self.assertFalse(bill.line_ids.filtered(
            lambda line: line.account_id == self.nondeductible))

    def test_upgrade_flags_the_running_taxes_and_adds_the_purchase_ones(self):
        import importlib.util
        import os
        path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "migrations", "18.0.1.1.0", "post-migrate.py")
        spec = importlib.util.spec_from_file_location("vehicle_mig_120", path)
        mig = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mig)
        running = self.env.ref(f"account.{self.company.id}_vs_auto_23")
        running.l10n_sk_par85n = False
        self.env.ref(f"account.{self.company.id}_vs_auto_19_asset").unlink()
        mig.migrate(self.env.cr, "18.0.1.0.2")
        self.assertTrue(running.l10n_sk_par85n)
        self.assertTrue(self.env.ref(
            f"account.{self.company.id}_vs_auto_19_asset",
            raise_if_not_found=False))

    # -- the income-tax half: § 19 ods. 2 písm. l), in the wizard -------
    def test_fuel_split_moves_the_non_tax_share_without_changing_totals(self):
        bill = self._bill(net=100.0)
        before_total = bill.amount_total

        wizard = self.env["l10n.sk.fuel.split"].create(
            {
                "move_id": bill.id,
                "line_ids": [Command.set(bill.invoice_line_ids.ids)],
                "nondeductible_account_id": self.nondeductible.id,
            }
        )
        self.assertEqual(wizard.income_ratio, 80.0)
        wizard.action_split()

        self.assertEqual(bill.amount_total, before_total, "totals must not move")
        by_account = {
            line.account_id: line.price_subtotal for line in bill.invoice_line_ids
        }
        self.assertEqual(by_account[self.nondeductible], 20.0)
        self.assertEqual(sum(bill.invoice_line_ids.mapped("price_subtotal")), 100.0)

    def test_fuel_split_keeps_the_vat_treatment_on_both_parts(self):
        """Reclassifying the expense must not change what VAT was charged."""
        bill = self._bill(net=100.0)
        self.env["l10n.sk.fuel.split"].create(
            {
                "move_id": bill.id,
                "line_ids": [Command.set(bill.invoice_line_ids.ids)],
                "nondeductible_account_id": self.nondeductible.id,
            }
        ).action_split()
        bill.action_post()

        for line in bill.invoice_line_ids:
            self.assertEqual(line.tax_ids, self.tax)
        self.assertEqual(bill.amount_total, 123.0)
        deductible = bill.line_ids.filtered(
            lambda line: line.tax_line_id and line.tax_tag_ids
        )
        self.assertEqual(sum(deductible.mapped("balance")), 11.50)

    def test_split_respects_a_discount_instead_of_reapplying_it(self):
        """price_subtotal is already net of the discount — code review."""
        bill = self._bill(net=200.0)
        bill.invoice_line_ids.discount = 50.0  # subtotal becomes 100.00
        self.assertEqual(bill.invoice_line_ids.price_subtotal, 100.0)

        self.env["l10n.sk.fuel.split"].create(
            {
                "move_id": bill.id,
                "line_ids": [Command.set(bill.invoice_line_ids.ids)],
                "nondeductible_account_id": self.nondeductible.id,
            }
        ).action_split()

        by_account = {
            line.account_id: line.price_subtotal for line in bill.invoice_line_ids
        }
        self.assertEqual(by_account[self.nondeductible], 20.0)
        self.assertEqual(sum(bill.invoice_line_ids.mapped("price_subtotal")), 100.0)
        self.assertFalse(any(bill.invoice_line_ids.mapped("discount")))

    def test_splitting_twice_is_refused(self):
        """Compounding the reclassification would be silent — code review."""
        bill = self._bill(net=100.0)
        wizard_vals = {
            "move_id": bill.id,
            "line_ids": [Command.set(bill.invoice_line_ids.ids)],
            "nondeductible_account_id": self.nondeductible.id,
        }
        self.env["l10n.sk.fuel.split"].create(dict(wizard_vals)).action_split()
        self.assertTrue(all(bill.invoice_line_ids.mapped("l10n_sk_fuel_split_done")))

        with self.assertRaisesRegex(UserError, "already been split"):
            self.env["l10n.sk.fuel.split"].with_context(lang="en_US").create(
                {
                    "move_id": bill.id,
                    "line_ids": [Command.set(bill.invoice_line_ids.ids)],
                    "nondeductible_account_id": self.nondeductible.id,
                }
            ).action_split()

    def test_split_ratio_is_configurable(self):
        bill = self._bill(net=100.0)
        self.env["l10n.sk.fuel.split"].create(
            {
                "move_id": bill.id,
                "line_ids": [Command.set(bill.invoice_line_ids.ids)],
                "income_ratio": 50.0,
                "nondeductible_account_id": self.nondeductible.id,
            }
        ).action_split()
        by_account = {
            line.account_id: line.price_subtotal for line in bill.invoice_line_ids
        }
        self.assertEqual(by_account[self.nondeductible], 50.0)
