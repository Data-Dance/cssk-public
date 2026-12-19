# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Slovakia Base Localization",
    "summary": "The Slovak DIČ, kept in Odoo's own field: brings in "
               "l10n_sk_peppol and carries older DIČ values over to it.",
    "description": """
Slovakia base localization
==========================

Slovakia issues **three** identifiers where most countries manage with two:

* **IČO** — company registry number (Odoo's ``company_registry``)
* **DIČ** — the income-tax identifier, ten digits
* **IČ DPH** — the VAT number, ``SK`` + the DIČ (Odoo's ``vat``)

A subject can hold a DIČ and no IČ DPH at all: anyone registered for income tax
who is not a VAT payer. That is why the DIČ needs a field of its own.

Since December 2026 Odoo ships that field itself: ``res.partner.l10n_sk_dic``
in ``l10n_sk_peppol``, with ``res.company.income_tax_id`` as the company's
view of it. This module used to define both and now depends on Odoo's module
instead, so every Slovak module of ours reads the one upstream field.

What is left here is the carry-over: installing this module moves a DIČ kept
in ``l10n_cssk_dic`` (the old shared CZ/SK base) or in a company column of an
older Slovak payroll module into Odoo's field. A value already there is never
overwritten.

**Czech Republic is a different case and needs no such field.** In Czech usage
*DIČ* simply is the VAT number (``CZ`` + IČO), so ``vat`` already holds it.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "version": "19.0.3.0.1",
    "category": "Accounting/Localizations",
    "license": "AGPL-3",
    # l10n_sk_peppol owns res.partner.l10n_sk_dic and res.company.income_tax_id
    # (odoo/odoo#275798, in Odoo 19.0 from 2026-12-04).
    "depends": ["l10n_sk", "l10n_sk_peppol"],
    "countries": ["sk"],
    "installable": True,
    "pre_init_hook": "pre_init_hook",
    "post_init_hook": "post_init_hook",
}
