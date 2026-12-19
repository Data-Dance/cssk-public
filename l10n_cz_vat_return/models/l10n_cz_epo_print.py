# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""DPHDP3 for the printout of the filed XML (``l10n_cz_statutory``): the
row captions are those of the version's line definitions, whose codes are
the EPO attributes."""

from odoo import models


class CsskVatReturn(models.Model):
    _inherit = "cssk.vat.return"

    def _l10n_cz_epo_print_form_name(self):
        return "Přiznání k dani z přidané hodnoty (DPHDP3)"

    def _l10n_cz_epo_print_titles(self):
        titles = super()._l10n_cz_epo_print_titles()
        titles.update({
            "Veta1": "I. Zdanitelná plnění",
            "Veta2": "II. Ostatní plnění a plnění s místem plnění mimo "
                     "tuzemsko s nárokem na odpočet daně",
            "Veta3": "III. Doplňující údaje",
            "Veta4": "IV. Nárok na odpočet daně",
            "Veta5": "V. Krácení nároku na odpočet daně",
            "Veta6": "VI. Výpočet daně",
            "VetaR": "Textová příloha",
        })
        return titles

    def _l10n_cz_epo_print_labels(self):
        labels = super()._l10n_cz_epo_print_labels()
        rows = {line.code: line.name
                for line in self.version_id.line_def_ids.sorted("sequence")
                if line.code}
        rows.update({
            "opr_dane_zd": "Oprava daně (§ 46 a násl.) — základ daně",
            "opr_dane_dan": "Oprava daně (§ 46 a násl.) — daň",
            "kor_odp_zd": "Korekce odpočtu (§ 75, 77, 79 až 79e) — základ",
            "kor_odp_plne": "Korekce odpočtu — v plné výši",
            "kor_odp_krac": "Korekce odpočtu — krácený",
        })
        for n in range(1, 7):
            labels["Veta%d" % n] = dict(rows)
        labels["VetaR"] = {"poradi": "Pořadí", "kod_sekce": "Oddíl",
                           "t_prilohy": "Text"}
        return labels

    def _l10n_cz_epo_print_tables(self):
        return super()._l10n_cz_epo_print_tables() | {"VetaR"}
