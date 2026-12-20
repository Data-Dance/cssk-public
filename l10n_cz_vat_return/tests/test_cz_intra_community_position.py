# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged

from ..models.res_company import CZ_INTRA_COMMUNITY_POSITION


@tagged("post_install", "-at_install")
class TestCzIntraCommunityPosition(AccountTestInvoicingCommon):
    """18.0: the Intra-Community fiscal position ``l10n_cz`` does not ship.

    Without it a sale to a VAT-registered business in another member state
    was charged Czech VAT, and a bill from one kept the supplier's domestic
    VAT. 18.0's chart has one domestic tax per rate for goods and services,
    so the position maps each to both intra-Community taxes and the kind of
    supply picks one: goods and services report on different rows of the
    return and with different codes on the souhrnné hlášení.
    """

    @classmethod
    @AccountTestInvoicingCommon.setup_country("cz")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.company.vat = "CZ25663585"
        cls.position = cls._ref(CZ_INTRA_COMMUNITY_POSITION)
        europe = cls.env.ref("base.europe")
        cls.de_business = cls.env["res.partner"].create({
            "name": "DE Business GmbH", "is_company": True,
            "country_id": cls.env.ref("base.de").id, "vat": "DE123456788",
        })
        cls.de_consumer = cls.env["res.partner"].create({
            "name": "DE consumer", "country_id": cls.env.ref("base.de").id,
        })
        cls.cz_business = cls.env["res.partner"].create({
            "name": "CZ s.r.o.", "is_company": True,
            "country_id": cls.env.ref("base.cz").id, "vat": "CZ00177041",
        })
        cls.europe = europe
        cls.service = cls.env["product.product"].create({
            "name": "Connectivity", "type": "service",
            "taxes_id": [Command.set(cls._ref("l10n_cz_21_domestic_supplies").ids)],
            "supplier_taxes_id": [Command.set(
                cls._ref("l10n_cz_21_receipt_domestic_supplies").ids)],
        })
        cls.goods = cls.env["product.product"].create({
            "name": "Router", "type": "consu",
            "taxes_id": [Command.set(cls._ref("l10n_cz_21_domestic_supplies").ids)],
            "supplier_taxes_id": [Command.set(
                cls._ref("l10n_cz_21_receipt_domestic_supplies").ids)],
        })

    @classmethod
    def _ref(cls, xmlid):
        return cls.env["account.chart.template"].with_company(
            cls.company_data["company"]).ref(xmlid)

    def _invoice(self, move_type, partner, lines):
        return self.env["account.move"].create({
            "move_type": move_type,
            "partner_id": partner.id,
            "invoice_date": "2026-11-02",
            "invoice_line_ids": [Command.create(vals) for vals in lines],
        })

    # -- the position -----------------------------------------------------

    def test_position_created_with_the_19_xmlid(self):
        position = self.position
        self.assertEqual(position.company_id, self.company)
        self.assertTrue(position.auto_apply)
        self.assertTrue(position.vat_required)
        self.assertEqual(position.country_group_id, self.europe)
        self.assertFalse(position.country_id)
        pairs = {(r.tax_src_id, r.tax_dest_id) for r in position.tax_ids}
        for src, goods, service in (
                ("l10n_cz_21_domestic_supplies", "l10n_cz_supply_goods_eu",
                 "l10n_cz_supply_service_eu"),
                ("l10n_cz_12_domestic_supplies", "l10n_cz_supply_goods_eu",
                 "l10n_cz_supply_service_eu"),
                ("l10n_cz_21_receipt_domestic_supplies",
                 "l10n_cz_21_acquisition_goods_eu",
                 "l10n_cz_21_receipt_service_person_eu"),
                ("l10n_cz_12_receipt_domestic_supplies",
                 "l10n_cz_12_purchase_goods_eu",
                 "l10n_cz_12_receipt_service_person_eu")):
            for dest in (goods, service):
                self.assertIn((self._ref(src), self._ref(dest)), pairs,
                              "%s -> %s" % (src, dest))

    def test_applies_to_an_eu_business_only(self):
        Position = self.env["account.fiscal.position"].with_company(self.company)
        self.assertEqual(Position._get_fiscal_position(self.de_business),
                         self.position)
        self.assertEqual(Position._get_fiscal_position(self.de_consumer),
                         self._ref("fiscal_position_eu_private_cz"))
        self.assertEqual(Position._get_fiscal_position(self.cz_business),
                         self._ref("fiscal_position_domestic_cz"))

    # -- goods or services --------------------------------------------------

    def test_map_tax_picks_one_destination_by_scope(self):
        domestic = self._ref("l10n_cz_21_domestic_supplies")
        position = self.position
        self.assertEqual(
            position.with_context(cz_tax_scope="service").map_tax(domestic),
            self._ref("l10n_cz_supply_service_eu"))
        self.assertEqual(
            position.with_context(cz_tax_scope="consu").map_tax(domestic),
            self._ref("l10n_cz_supply_goods_eu"))
        # No hint (a sale order line): goods, and never both.
        self.assertEqual(position.map_tax(domestic),
                         self._ref("l10n_cz_supply_goods_eu"))
        # A tax the position does not map passes through untouched.
        other = self._ref("l10n_cz_tax_reverse_charge_mode")
        self.assertEqual(position.map_tax(other), other)

    def test_sale_to_eu_business(self):
        income_services = self.env["account.account"].search([
            ("company_ids", "in", self.company.ids),
            ("code", "=like", "602%")], limit=1)
        # A line without a product takes the account's default tax.
        income_services.tax_ids = self._ref("l10n_cz_21_domestic_supplies")
        move = self._invoice("out_invoice", self.de_business, [
            {"product_id": self.service.id, "price_unit": 100.0},
            {"product_id": self.goods.id, "price_unit": 100.0},
            {"name": "Installation", "price_unit": 100.0,
             "account_id": income_services.id},
        ])
        self.assertEqual(move.fiscal_position_id, self.position)
        service_line, goods_line, free_line = move.invoice_line_ids
        self.assertEqual(service_line.tax_ids,
                         self._ref("l10n_cz_supply_service_eu"))
        self.assertEqual(goods_line.tax_ids,
                         self._ref("l10n_cz_supply_goods_eu"))
        # No product: the 602 account says it is a service.
        self.assertEqual(free_line.tax_ids,
                         self._ref("l10n_cz_supply_service_eu"))
        self.assertAlmostEqual(move.amount_total, 300.0)

    def test_bill_from_eu_business_self_assesses(self):
        move = self._invoice("in_invoice", self.de_business, [
            {"product_id": self.goods.id, "price_unit": 30.0},
            {"product_id": self.service.id, "price_unit": 30.0},
        ])
        goods_line, service_line = move.invoice_line_ids
        self.assertEqual(goods_line.tax_ids,
                         self._ref("l10n_cz_21_acquisition_goods_eu"))
        self.assertEqual(service_line.tax_ids,
                         self._ref("l10n_cz_21_receipt_service_person_eu"))
        self.assertAlmostEqual(move.amount_total, 60.0)

    # -- created once, adopts a hand-made one ---------------------------------

    def test_idempotent(self):
        rows = self.position.tax_ids
        self.assertEqual(self.company._cz_ensure_intra_community_position(), 0)
        self.assertEqual(self.position.tax_ids, rows)

    def test_adopts_a_hand_made_position(self):
        self.env["ir.model.data"].search([
            ("module", "=", "account"),
            ("name", "=", "%s_%s" % (self.company.id,
                                    CZ_INTRA_COMMUNITY_POSITION)),
        ]).unlink()
        self.position.active = False
        mine = self.env["account.fiscal.position"].create({
            "name": "0% EU S", "company_id": self.company.id,
            "sequence": 5, "auto_apply": True, "vat_required": True,
            "country_group_id": self.europe.id,
            "tax_ids": [Command.create({
                "tax_src_id": self._ref("l10n_cz_21_domestic_supplies").id,
                "tax_dest_id": self._ref("l10n_cz_supply_service_eu").id})],
        })
        self.position.unlink()
        self.assertEqual(self.company._cz_ensure_intra_community_position(), 0)
        self.assertEqual(self._ref(CZ_INTRA_COMMUNITY_POSITION), mine)
        self.assertEqual(len(mine.tax_ids), 1)
        self.assertEqual(mine.name, "0% EU S")

    def test_does_not_adopt_an_archived_or_oss_position(self):
        self.env["ir.model.data"].search([
            ("module", "=", "account"),
            ("name", "=", "%s_%s" % (self.company.id,
                                    CZ_INTRA_COMMUNITY_POSITION)),
        ]).unlink()
        self.position.unlink()
        Position = self.env["account.fiscal.position"]
        archived = Position.create({
            "name": "Old EU", "company_id": self.company.id, "sequence": 1,
            "auto_apply": True, "vat_required": True, "active": False,
            "country_group_id": self.europe.id})
        oss = Position.create({
            "name": "DE OSS", "company_id": self.company.id, "sequence": 1,
            "auto_apply": True, "vat_required": True,
            "country_group_id": self.europe.id, "foreign_vat": "DE123456788",
            "country_id": False})
        self.assertEqual(self.company._cz_ensure_intra_community_position(), 1)
        made = self._ref(CZ_INTRA_COMMUNITY_POSITION)
        self.assertNotIn(made, archived | oss)
        self.assertEqual(len(made.tax_ids), 12)

    def test_no_half_mapped_position(self):
        self.env["ir.model.data"].search([
            ("module", "=", "account"),
            ("name", "in", ["%s_%s" % (self.company.id, name) for name in (
                CZ_INTRA_COMMUNITY_POSITION, "l10n_cz_supply_service_eu")]),
        ]).unlink()
        self.position.unlink()
        with self.assertLogs(
                "odoo.addons.l10n_cz_vat_return.models.res_company",
                level="WARNING"):
            self.assertEqual(
                self.company._cz_ensure_intra_community_position(), 0)
        self.assertFalse(self.env["account.chart.template"].with_company(
            self.company).ref(CZ_INTRA_COMMUNITY_POSITION,
                              raise_if_not_found=False))

