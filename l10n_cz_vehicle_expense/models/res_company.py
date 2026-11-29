# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging
import re

from odoo import api, models

_logger = logging.getLogger(__name__)

#: The chart's 21 % purchase taxes a car is bought under: at home, from
#: another member state (a new means of transport, or from a dealer), and
#: imported, with the tax assessed in the return (§ 23 odst. 3). The first
#: is the one the fiscal positions turn into the others.
CAR_TAX_DOMESTIC = "l10n_cz_21_receipt_domestic_supplies"
CAR_TAX_SOURCES = (
    CAR_TAX_DOMESTIC,
    "l10n_cz_21_acquisition_goods_eu",
    "l10n_cz_21_import_goods",
)
CAR_TAX_SUFFIX = "M1 (§ 72 odst. 3)"

#: Two acquisitions whose chart tax has no ř. 47 twin to copy, because it
#: deducts nothing: ``21% Vehicle`` (ř. 9) only assesses, and ``0% EX
#: G.Custom`` (ř. 42) is a 0 % tax. Their car tax is a copy of the car tax
#: that has the same shape, with the tags of its declaration row swapped:
#:
#: * a new means of transport acquired from a person not registered for
#:   VAT in another member state (§ 19) is assessed on ř. 9 where the
#:   acquisition from a registered one is on ř. 3, and deducted on ř. 43
#:   the same way (§ 73 odst. 1 písm. b);
#: * the tax of an import the customs office assesses (§ 23 odst. 1
#:   písm. b) až e), where the payer does not assess it himself) is paid to
#:   the office and deducted on ř. 42 (§ 73 odst. 1 písm. d), where a
#:   domestic purchase is on ř. 40.
#:
#: ``(chart tax, car tax it is shaped like, {tag: tag})``
CAR_TAX_VARIANTS = (
    ("l10n_cz_acquisition_transport", "l10n_cz_21_acquisition_goods_eu",
     {"VAT 3 Base": "VAT 9 Base", "VAT 3 Tax": "VAT 9 Tax"}),
    ("l10n_cz_import_goods_tax_authority", CAR_TAX_DOMESTIC,
     {"VAT 40 Base": "VAT 42 Base", "VAT 40 Total": "VAT 42 Total"}),
)

#: § 30e odst. 2 ZDP.
PAR30E_LIMIT = 2000000.0


class ResCompany(models.Model):
    _inherit = "res.company"

    def _cssk_tax_is_superseded(self, tax):
        """A car tax is nobody's source.

        The ř. 47 twins and the historical rates are both generated from
        every purchase tax that is not "superseded". A car tax IS a copy of
        a twin already, and its limit exists only from 2024, when the rate
        was 21 %: a "Majetek" twin of it or a 19 % clone would be a tax for
        nothing that ever happened.
        """
        if tax.l10n_cz_par72:
            return True
        return super()._cssk_tax_is_superseded(tax)

    def _l10n_cz_create_selected_car_taxes(self):
        """Create the car taxes a Czech company lacks. Idempotent.

        Each is a ``copy()`` of the ř. 47 twin of its source, so the rate,
        the accounts, the tags of ř. 40 or ř. 43 and of ř. 47 and the
        self-assessment legs are the twin's by construction. What is added
        is the undeducted leg: 0 %, no account, no tag, on the invoice and
        the refund side.

        Returns the number of taxes created.
        """
        Tax = self.env["account.tax"].with_context(active_test=False)
        created = 0
        for company in self:
            if company.chart_template != "cz":
                continue
            loader = self.env["account.chart.template"].with_company(company)
            made = {}
            for xmlid in CAR_TAX_SOURCES:
                source = loader.ref(xmlid, raise_if_not_found=False)
                twin = source and Tax.search([
                    ("company_id", "=", company.id),
                    ("cz_asset_source_tax_id", "=", source.id),
                    ("cssk_historic_valid_from", "=", False),
                ], limit=1)
                if not twin:
                    _logger.warning(
                        "l10n_cz_vehicle_expense: %s has no ř. 47 twin of "
                        "%s, so no car tax was made from it",
                        company.display_name, xmlid)
                    continue
                car_tax = Tax.search([
                    ("company_id", "=", company.id),
                    ("l10n_cz_par72_source_tax_id", "=", twin.id),
                ], limit=1)
                if not car_tax:
                    car_tax = twin.copy({
                        "name": "%s %s" % (source.name, CAR_TAX_SUFFIX),
                        "l10n_cz_par72": True,
                        "l10n_cz_par72_source_tax_id": twin.id,
                        "cz_asset_source_tax_id": False,
                    })
                    # One relation read both ways, and copy() copies it:
                    # inherited, a fiscal position would map one bill line
                    # onto the twin's destinations AND this tax's.
                    car_tax.original_tax_ids = [(5,)]
                    car_tax.replacing_tax_ids = [(5,)]
                    company._l10n_cz_car_tax_translations(source, car_tax)
                    created += 1
                company._l10n_cz_car_tax_add_leg(car_tax)
                made[xmlid] = car_tax
            domestic = made.get(CAR_TAX_DOMESTIC)
            for xmlid, car_tax in made.items():
                if not domestic or xmlid == CAR_TAX_DOMESTIC \
                        or domestic in car_tax.original_tax_ids:
                    continue
                # The intra-Community and the extra-Community position
                # turn the domestic car tax into the acquisition and the
                # import one, as they do for the twins.
                car_tax.original_tax_ids = [(4, domestic.id)]
            created += company._l10n_cz_create_car_tax_variants(
                loader, made)
        return created

    def _l10n_cz_create_car_tax_variants(self, loader, made):
        """The car taxes of ``CAR_TAX_VARIANTS`` the company lacks.

        No fiscal position leads to them: nothing tells an acquisition
        from a non-registered person from one from a dealer, or an import
        the customs office assessed from one the payer assessed, but the
        accountant who has the document.
        """
        self.ensure_one()
        Tax = self.env["account.tax"].with_context(active_test=False)
        Tag = self.env["account.account.tag"].with_context(lang="en_US")
        country = self.account_fiscal_country_id
        created = 0
        for xmlid, shape_xmlid, swaps in CAR_TAX_VARIANTS:
            chart_tax = loader.ref(xmlid, raise_if_not_found=False)
            shape = made.get(shape_xmlid)
            if not chart_tax or not shape:
                continue
            if Tax.search_count([
                    ("company_id", "=", self.id),
                    ("l10n_cz_par72_source_tax_id", "=", chart_tax.id)]):
                continue
            tags = {}
            for old, new in swaps.items():
                pair = [Tag.search([
                    ("name", "=", name), ("applicability", "=", "taxes"),
                    ("country_id", "=", country.id)], limit=1)
                    for name in (old, new)]
                if all(pair):
                    tags[pair[0]] = pair[1]
            if len(tags) != len(swaps):
                _logger.warning(
                    "l10n_cz_vehicle_expense: %s lacks a tag of %s, so no "
                    "car tax was made for %s",
                    self.display_name, sorted(swaps.items()), xmlid)
                continue
            car_tax = shape.copy({
                "name": self._l10n_cz_car_variant_name(
                    chart_tax.name, shape),
                "l10n_cz_par72": True,
                "l10n_cz_par72_source_tax_id": chart_tax.id,
                "cz_asset_source_tax_id": False,
            })
            car_tax.original_tax_ids = [(5,)]
            car_tax.replacing_tax_ids = [(5,)]
            # Offered under every position: the supplier of either may be
            # anybody.
            car_tax.fiscal_position_ids = [(5,)]
            for line in car_tax.repartition_line_ids:
                for old, new in tags.items():
                    if old in line.tag_ids:
                        line.tag_ids = [(3, old.id), (4, new.id)]
            field = chart_tax._fields["name"]
            if field.translate:
                names = field._get_stored_translations(chart_tax) or {}
                values = {
                    lang: self._l10n_cz_car_variant_name(name, shape)
                    for lang, name in names.items()
                    if name and not lang.startswith("_")}
                if values:
                    car_tax.update_field_translations("name", values)
            self._l10n_cz_car_tax_add_leg(car_tax)
            created += 1
        return created

    @api.model
    def _l10n_cz_car_variant_name(self, name, shape):
        """The chart tax's name with the rate the car tax has: the chart
        calls the customs tax ``0% EX G.Custom``, and the car tax of it
        is a 21 % one."""
        rate = "%g%%" % shape.amount
        name = re.sub(r"^\d+(?:[.,]\d+)?\s?%", rate, name.strip())
        return "%s %s" % (name, CAR_TAX_SUFFIX)

    def _l10n_cz_car_tax_translations(self, source, car_tax):
        """``<source name> M1 (§ 72 odst. 3)`` in every language the source
        is named in; a copy keeps only the active one."""
        field = source._fields["name"]
        if not field.translate:
            return
        names = field._get_stored_translations(source) or {}
        values = {
            lang: "%s %s" % (name, CAR_TAX_SUFFIX)
            for lang, name in names.items() if name}
        if values:
            car_tax.update_field_translations("name", values)

    def _l10n_cz_car_tax_add_leg(self, tax):
        """The 0 % leg on both sides, where the tax has none yet."""
        Line = self.env["account.tax.repartition.line"]
        for document_type in ("invoice", "refund"):
            legs = tax.repartition_line_ids.filtered(
                lambda r: r.document_type == document_type
                and r.repartition_type == "tax")
            if legs.filtered(lambda r: not r.factor_percent):
                continue
            Line.create({
                "tax_id": tax.id, "document_type": document_type,
                "repartition_type": "tax", "factor_percent": 0.0,
                "account_id": False, "use_in_tax_closing": False,
                "sequence": max(legs.mapped("sequence") or [0]) + 10,
            })

    def _l10n_cz_set_vehicle_depreciation_cap(self):
        """§ 30e: 2 000 000 Kč as the register's vehicle limit, where the
        tax depreciation register is installed and holds none.

        Returns the number of companies it was set for.
        """
        if "tax_vehicle_cap_amount" not in self._fields:
            return 0
        todo = self.filtered(
            lambda c: c.chart_template == "cz"
            and not c.tax_vehicle_cap_amount)
        todo.write({"tax_vehicle_cap_amount": PAR30E_LIMIT})
        return len(todo)
