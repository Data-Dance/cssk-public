# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Souhrnné hlášení (DPHSHV) for the printout of the filed XML
(``l10n_cz_statutory``)."""

from odoo import models


class CSSKEcSummaryStatement(models.Model):
    _inherit = "cssk.ec.summary.statement"

    def _l10n_cz_epo_print_form_name(self):
        return "Souhrnné hlášení (DPHSHV)"

    def _l10n_cz_epo_print_titles(self):
        titles = super()._l10n_cz_epo_print_titles()
        titles.update({"VetaR": "Řádky hlášení",
                       "VetaS": "Oprava DIČ pořizovatele"})
        return titles

    def _l10n_cz_epo_print_labels(self):
        labels = super()._l10n_cz_epo_print_labels()
        labels["VetaR"] = {
            "por_c_stran": "Strana",
            "c_rad": "Řádek",
            "k_storno": "Storno",
            "k_stat": "Kód země",
            "c_vat": "DIČ pořizovatele",
            "k_pln_eu": "Kód plnění",
            "pln_pocet": "Počet plnění",
            "pln_hodnota": "Celková hodnota plnění",
        }
        labels["VetaS"] = {
            "c_rad": "Řádek",
            "k_stat": "Kód země",
            "c_vat": "DIČ pořizovatele",
            "c_vat_puv": "Původní DIČ",
        }
        return labels

    def _l10n_cz_epo_print_tables(self):
        return super()._l10n_cz_epo_print_tables() | {"VetaR", "VetaS"}
