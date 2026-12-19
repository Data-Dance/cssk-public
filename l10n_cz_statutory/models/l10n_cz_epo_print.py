# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""A readable PDF of an EPO filing, printed from the XML that was filed.

The tax portal keeps the filed XML; the accountant keeps a printout. Printing
it from the record's lines would show what Odoo computes NOW, which after a
reset or a recompute need not be what went to the finanční úřad. So the
printout reads the filed XML itself (``submitted_attachment_id``), section by
section (``Veta…``), and states the file's name and SHA-256 so the paper can
be matched to the file. Before filing it prints the last exported XML under
a "not filed" banner.

The engine is form-agnostic: a section the form repeats (the rows of the
kontrolní hlášení, of the souhrnné hlášení) prints as a table, any other as a
list of fields. Each form module names its sections and captions its
attributes (``_l10n_cz_epo_print_titles`` / ``_l10n_cz_epo_print_labels`` /
``_l10n_cz_epo_print_tables``); an attribute without a caption prints under
its EPO name, so nothing in the file is ever left out of the paper.
"""

import hashlib

from lxml import etree

from odoo import _, models
from odoo.exceptions import UserError

#: Captions of the header sections every DPH form shares (VetaD / VetaP).
EPO_HEADER_LABELS = {
    "VetaD": {
        "dokument": "Typ dokumentu",
        "k_uladis": "Kód úlohy",
        "rok": "Rok",
        "mesic": "Měsíc",
        "ctvrt": "Čtvrtletí",
        "zdobd_od": "Zdaňovací období od",
        "zdobd_do": "Zdaňovací období do",
        "d_poddp": "Datum podání",
        "d_zjist": "Datum zjištění důvodů",
        "dapdph_forma": "Typ přiznání",
        "khdph_forma": "Typ hlášení",
        "shvies_forma": "Typ hlášení",
        "typ_platce": "Typ plátce",
        "c_okec": "Hlavní ekonomická činnost (CZ-NACE)",
        "trans": "Obchodní transakce (§ 92a)",
        "kod_zo": "Kód zvláštního režimu",
        "d_por_dod": "Datum (dodatečné přiznání)",
        "c_jed_vyzvy": "Číslo jednací výzvy",
        "vyzva_odp": "Odpověď na výzvu",
        "poc_radku": "Počet řádků",
        "poc_stran": "Počet stran",
        "pln_poc_celk": "Počet plnění celkem",
        "suma_pln": "Hodnota plnění celkem",
    },
    "VetaP": {
        "c_ufo": "Finanční úřad",
        "c_pracufo": "Územní pracoviště",
        "dic": "DIČ",
        "typ_ds": "Typ daňového subjektu",
        "zkrobchjm": "Název (obchodní firma)",
        "dodobchjm": "Dodatek k názvu",
        "titul": "Titul",
        "jmeno": "Jméno",
        "prijmeni": "Příjmení",
        "ulice": "Ulice",
        "c_pop": "Číslo popisné",
        "c_orient": "Číslo orientační",
        "naz_obce": "Obec",
        "psc": "PSČ",
        "stat": "Stát",
        "email": "E-mail",
        "c_telef": "Telefon",
        "opr_jmeno": "Oprávněná osoba — jméno",
        "opr_prijmeni": "Oprávněná osoba — příjmení",
        "opr_postaveni": "Oprávněná osoba — vztah k subjektu",
        "sest_jmeno": "Sestavil — jméno",
        "sest_prijmeni": "Sestavil — příjmení",
        "sest_telef": "Sestavil — telefon",
        "zast_typ": "Zástupce — typ",
        "zast_kod": "Zástupce — kód",
        "zast_jmeno": "Zástupce — jméno",
        "zast_prijmeni": "Zástupce — příjmení",
        "zast_nazev": "Zástupce — název",
        "zast_ic": "Zástupce — IČ",
        "zast_dat_nar": "Zástupce — datum narození",
        "zast_ev_cislo": "Zástupce — evidenční číslo",
    },
}

EPO_HEADER_TITLES = {
    "VetaD": "Údaje o podání",
    "VetaP": "Daňový subjekt",
}


class CsskStatutorySubmissionMixin(models.AbstractModel):
    _inherit = "cssk.statutory.submission.mixin"

    # -- what a form module states ------------------------------------
    def _l10n_cz_epo_print_titles(self):
        """``{Veta tag: section title}``."""
        return dict(EPO_HEADER_TITLES)

    def _l10n_cz_epo_print_labels(self):
        """``{Veta tag: {attribute: caption}}``."""
        return {tag: dict(labels) for tag, labels in EPO_HEADER_LABELS.items()}

    def _l10n_cz_epo_print_tables(self):
        """The Veta tags that print as a table, one row per element."""
        return set()

    def _l10n_cz_epo_print_form_name(self):
        return self._description or self._name

    # -- the engine ------------------------------------------------------
    def _l10n_cz_epo_print_source(self):
        """``(attachment, filed)``: the filed XML, else the last export."""
        self.ensure_one()
        if self.submitted_attachment_id:
            return self.submitted_attachment_id, True
        exported = self._fields.get("xml_attachment_id") and \
            self.xml_attachment_id
        if exported:
            return exported, False
        raise UserError(_(
            "%s has no exported XML to print. Export it first.",
            self.display_name))

    def _l10n_cz_epo_print_data(self):
        """Everything the report template prints, read from the XML."""
        self.ensure_one()
        attachment, filed = self._l10n_cz_epo_print_source()
        raw = attachment.raw or b""
        try:
            root = etree.fromstring(
                raw, parser=etree.XMLParser(resolve_entities=False,
                                            no_network=True))
        except etree.XMLSyntaxError as error:
            raise UserError(_("The XML %(name)s cannot be read: %(error)s",
                              name=attachment.name, error=error)) from error
        form = root[0] if root.tag == "Pisemnost" and len(root) else root
        titles = self._l10n_cz_epo_print_titles()
        labels = self._l10n_cz_epo_print_labels()
        tables = self._l10n_cz_epo_print_tables()
        sections = []
        for element in form:
            if not isinstance(element.tag, str):
                continue  # a comment or a processing instruction
            tag = element.tag
            captions = labels.get(tag, {})
            if tag in tables:
                if sections and sections[-1]["tag"] == tag:
                    section = sections[-1]
                else:
                    section = {"tag": tag, "kind": "table",
                               "title": titles.get(tag, tag),
                               "attrs": [], "elements": []}
                    sections.append(section)
                section["elements"].append(element)
                for name in element.attrib:
                    if name not in section["attrs"]:
                        section["attrs"].append(name)
                continue
            order = list(captions)
            names = sorted(element.attrib, key=lambda n: (
                order.index(n) if n in order else len(order), n))
            sections.append({
                "tag": tag, "kind": "fields",
                "title": titles.get(tag, tag),
                "rows": [(captions.get(name) or name, element.get(name))
                         for name in names],
            })
        for section in sections:
            if section["kind"] != "table":
                continue
            captions = labels.get(section["tag"], {})
            order = list(captions)
            attrs = sorted(section["attrs"], key=lambda n: (
                order.index(n) if n in order else len(order), n))
            section["columns"] = [captions.get(name) or name for name in attrs]
            section["rows"] = [[element.get(name, "") for name in attrs]
                               for element in section.pop("elements")]
            del section["attrs"]
        return {
            "form": self._l10n_cz_epo_print_form_name(),
            "root": form.tag,
            "filed": filed,
            "file_name": attachment.name,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "sections": sections,
        }
