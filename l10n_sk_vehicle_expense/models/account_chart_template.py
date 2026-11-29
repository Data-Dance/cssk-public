# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from odoo import models

from odoo.addons.account.models.chart_template import template

from .res_company import SK_VEHICLE_NONDEDUCTIBLE_ACCOUNT

_logger = logging.getLogger(__name__)

SK_VEHICLE_TAXES = (
    "vs_auto_23", "vs_auto_19", "vs_auto_23_asset", "vs_auto_19_asset")


class AccountChartTemplate(models.AbstractModel):
    _inherit = "account.chart.template"

    @template("sk", "account.tax")
    def _get_sk_vehicle_account_tax(self):
        """The § 85n 50 %-deductible vehicle taxes.

        Loaded from this module's own template CSV and merged into the SK chart,
        the same way l10n_tr_nilvera_einvoice_extended adds its withholding taxes.
        Splitting the deduction in the tax *repartition* is the only way to keep
        the DPH rows right: half the VAT reaches 343 carrying the deduction tag,
        the other half lands on a non-deductible expense account carrying none.
        """
        additional = self._parse_csv(
            "sk", "account.tax", module="l10n_sk_vehicle_expense"
        )
        self._deref_account_tags("sk", additional)
        return additional

    def _l10n_sk_vehicle_load_taxes(self, companies):
        """Create the vehicle taxes in companies that already have the chart.

        ``@template`` data only materialises when a chart is loaded, so a
        company whose chart predates this module would never get them. The
        chart loader is reused for the same xmlids, company prefixing and
        tag/account dereferencing a fresh load produces, but ONLY for the taxes
        the company lacks: ``_load_data`` rewrites an existing record and
        appends repartition lines to it, and a full ``try_loading`` duplicates
        nine stock ``l10n_sk`` taxes per run.

        Returns the number of taxes created.
        """
        loaded = 0
        for company in companies:
            loader = self.sudo().with_company(company)
            # Parsed per company: the loader consumes the dicts it is given.
            data = loader._get_sk_vehicle_account_tax()
            missing = {
                xmlid: vals for xmlid, vals in data.items()
                if not loader.ref(xmlid, raise_if_not_found=False)
            }
            if not missing:
                continue
            # A company that deleted 343110, 343120, 548000 or a VAT tax group cannot
            # take the taxes as shipped. That must cost it the taxes, not cost
            # every company the module: this runs in the install hook, where
            # one raise aborts the whole installation.
            try:
                with self.env.cr.savepoint():
                    loader._load_data({"account.tax": missing})
            except Exception:
                _logger.warning(
                    "Vehicle taxes not created for %s: its chart lacks an "
                    "account or tax group they refer to (343110, 343120, 548000, the "
                    "23 %% or 19 %% VAT group); create them by hand",
                    company.display_name, exc_info=True)
                continue
            # _load_data drops the ``name@sk`` columns: only a chart load
            # applies them, through _load_translations. Without this the
            # taxes stayed English in Slovak.
            loader._load_translations(companies=company)
            loaded += len(missing)
        return loaded

    def _l10n_sk_vehicle_fix_19_account(self, companies):
        """Move vs_auto_19's deducted half from 343120 to 343110.

        Up to 19.0.1.0.3 the 19 % vehicle tax shipped with 343120, the 23 %
        input-VAT account. Only repartition lines still on the shipped 343120
        are moved; returns how many were.
        """
        moved = 0
        for company in companies:
            loader = self.sudo().with_company(company)
            tax = loader.ref("vs_auto_19", raise_if_not_found=False)
            wrong = loader.ref("chart_sk_343120", raise_if_not_found=False)
            right = loader.ref("chart_sk_343110", raise_if_not_found=False)
            if not (tax and wrong and right):
                continue
            lines = tax.repartition_line_ids.filtered(
                lambda line: line.account_id == wrong
            )
            if lines:
                lines.account_id = right
                moved += len(lines)
                _logger.info(
                    "vs_auto_19 of %s: %s line(s) moved to 343110",
                    company.display_name, len(lines))
        return moved

    def _l10n_sk_vehicle_order_repartition(self, companies):
        """Put the undeducted half BEFORE the deducted one on the vehicle taxes.

        The order decides who gets the odd cent. Odoo rounds each leg of a
        repartition on its own and hands what is left over to the first of
        equal legs (``_add_accounting_data_in_base_lines_tax_details`` and
        ``_distribute_delta_amount_smoothly``): on a VAT of 32.91 both halves
        round to 16.46, one cent too many, and the FIRST leg gives it back.
        With the deducted leg first the company deducted 16.45 and expensed
        16.46; Slovak practice, and the accountants' software, deducts the
        half rounded up and expenses the remainder.

        Up to 19.0.1.2.0 the taxes shipped deducted-leg first. Only the four
        shipped taxes are touched, by xmlid, and only while they still have
        the shipped shape — one leg the VAT closing settles and one it does
        not, per document type; a tax somebody rebuilt is theirs. Sequences
        only: no leg is created, removed or re-pointed, so nothing posted
        changes and nothing is duplicated. Returns the number of taxes
        reordered.
        """
        reordered = 0
        for company in companies:
            loader = self.sudo().with_company(company)
            for xmlid in SK_VEHICLE_TAXES:
                tax = loader.ref(xmlid, raise_if_not_found=False)
                if not tax:
                    continue
                changed = False
                for legs in (tax.invoice_repartition_line_ids,
                             tax.refund_repartition_line_ids):
                    legs = legs.filtered(
                        lambda line: line.repartition_type == "tax")
                    deducted = legs.filtered("use_in_tax_closing")
                    undeducted = legs - deducted
                    if len(deducted) != 1 or len(undeducted) != 1:
                        break
                    if legs[0] == undeducted:
                        continue
                    undeducted.sequence = 1
                    deducted.sequence = 2
                    changed = True
                if changed:
                    reordered += 1
                    _logger.info(
                        "%s of %s: the undeducted half now precedes the "
                        "deducted one", xmlid, company.display_name)
        return reordered

    @template("sk", "res.company")
    def _get_sk_res_company_vehicle(self):
        return {
            self.env.company.id: {
                "l10n_sk_vehicle_nondeductible_account_id": (
                    SK_VEHICLE_NONDEDUCTIBLE_ACCOUNT
                ),
            }
        }
