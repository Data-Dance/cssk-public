# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "CZ Vybraný osobní automobil — limit odpočtu DPH a odpisů "
            "(§ 72 odst. 3 ZDPH, § 30e ZDP)",
    "summary": "The 420 000 Kč cap on input VAT of a category M1 passenger "
               "car and its technical improvements, reported as the tax "
               "administration asks, and the 2 000 000 Kč cap on its tax "
               "depreciation.",
    "description": """
CZ Vybraný osobní automobil
===========================

Since 1 January 2024 a passenger car of category M1 that is a long-term
asset is limited twice in Czech tax law:

* **DPH — § 72 odst. 3 a 4 zákona č. 235/2004 Sb.**: the input VAT of the
  acquisition counts only up to **420 000 Kč**, and the technical
  improvements of the same car share that limit.
* **Daň z příjmů — § 30e zákona č. 586/1992 Sb.**: only the share of the
  tax depreciation that **2 000 000 Kč** bears to the entry price is a tax
  expense.

This module adds purchase taxes for such a car, which deduct up to what is
left of the car's limit and put the rest of the VAT into the cost of the
car, and hands the 2 000 000 Kč limit to the tax depreciation register.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "version": "19.0.1.2.0",
    "category": "Accounting/Localizations",
    "license": "AGPL-3",
    "depends": ["l10n_cz_vat_return"],
    "data": [
        "security/ir.model.access.csv",
        "security/l10n_cz_selected_car_security.xml",
        "views/l10n_cz_selected_car_views.xml",
        "views/account_move_views.xml",
        "views/account_tax_views.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
}
