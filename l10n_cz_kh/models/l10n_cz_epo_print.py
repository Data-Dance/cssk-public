# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Kontrolní hlášení (DPHKH1) for the printout of the filed XML
(``l10n_cz_statutory``)."""

from odoo import models

_CZ_RATE_LABELS = {
    "zakl_dane1": "Základ daně — základní sazba",
    "dan1": "Daň — základní sazba",
    "zakl_dane2": "Základ daně — první snížená sazba",
    "dan2": "Daň — první snížená sazba",
    "zakl_dane3": "Základ daně — druhá snížená sazba",
    "dan3": "Daň — druhá snížená sazba",
}


class CSSKControlStatement(models.Model):
    _inherit = "cssk.control.statement"

    def _l10n_cz_epo_print_form_name(self):
        return "Kontrolní hlášení DPH (DPHKH1)"

    def _l10n_cz_epo_print_titles(self):
        titles = super()._l10n_cz_epo_print_titles()
        titles.update({
            "VetaA1": "A.1. Uskutečněná plnění v režimu přenesení daňové "
                      "povinnosti (§ 92a)",
            "VetaA2": "A.2. Přijatá plnění, u kterých je povinen přiznat daň "
                      "příjemce (§ 108 odst. 1 písm. b) a c))",
            "VetaA3": "A.3. Investiční zlato",
            "VetaA4": "A.4. Uskutečněná plnění a přijaté úplaty nad 10 000 Kč "
                      "včetně daně a vybrané druhy oprav bez ohledu na limit",
            "VetaA5": "A.5. Ostatní uskutečněná plnění a přijaté úplaty",
            "VetaB1": "B.1. Přijatá plnění v režimu přenesení daňové "
                      "povinnosti (§ 92a)",
            "VetaB2": "B.2. Přijatá plnění a poskytnuté úplaty nad 10 000 Kč "
                      "včetně daně a vybrané druhy oprav odpočtu daně bez "
                      "ohledu na limit",
            "VetaB3": "B.3. Ostatní přijatá plnění a poskytnuté úplaty",
            "VetaC": "C. Kontrolní řádky na daňové přiznání",
        })
        return titles

    def _l10n_cz_epo_print_labels(self):
        labels = super()._l10n_cz_epo_print_labels()
        common = {
            "c_radku": "Č. ř.",
            "dic_odb": "DIČ odběratele",
            "dic_dod": "DIČ dodavatele",
            "k_stat": "Kód státu",
            "vatid_dod": "DIČ dodavatele (VAT ID)",
            "vatid_odb": "DIČ odběratele (VAT ID)",
            "jm_prijm_obch": "Jméno / obchodní firma",
            "d_narozeni": "Datum narození",
            "m_pobytu_sidlo": "Místo pobytu / sídlo",
            "c_evid_dd": "Evidenční číslo dokladu",
            "duzp": "DUZP",
            "dppd": "DPPD",
            "dup": "Datum uskutečnění plnění",
            "osv_plneni": "Kód osvobození",
            "kod_pred_pl": "Kód předmětu plnění",
            "kod_rezim_pl": "Kód režimu plnění",
            "zdph_44": "Opravy",
            "pomer": "Poměrný odpočet",
        }
        common.update(_CZ_RATE_LABELS)
        for tag in ("VetaA1", "VetaA2", "VetaA3", "VetaA4", "VetaA5",
                    "VetaB1", "VetaB2", "VetaB3"):
            labels[tag] = dict(common)
        labels["VetaC"] = {
            "obrat23": "Základ daně — základní sazba (A.4 + A.5), ř. 1",
            "obrat5": "Základ daně — snížené sazby (A.4 + A.5), ř. 2",
            "pln23": "Základ daně — základní sazba (B.2 + B.3), ř. 40",
            "pln5": "Základ daně — snížené sazby (B.2 + B.3), ř. 41",
            "pln_rez_pren": "Uskutečněná plnění v přenesení (A.1), ř. 25",
            "rez_pren23": "Přijatá plnění v přenesení — základní sazba (B.1), ř. 10",
            "rez_pren5": "Přijatá plnění v přenesení — snížené sazby (B.1), ř. 11",
            "celk_zd_a2": "Celkový základ daně (A.2), ř. 3 až 6, 9, 12, 13",
        }
        return labels

    def _l10n_cz_epo_print_tables(self):
        return super()._l10n_cz_epo_print_tables() | {
            "VetaA1", "VetaA2", "VetaA3", "VetaA4", "VetaB1", "VetaB2"}
