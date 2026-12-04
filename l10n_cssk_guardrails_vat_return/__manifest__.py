# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "CZ/SK Statutory Guardrails — VAT Return",
    "version": "19.0.1.0.1",
    "summary": "The VAT return's readiness panel lists what the statutory "
               "checks found in its period: wrong VAT on intra-EU sales, "
               "missing self-assessment, untagged taxes, fiscal positions "
               "out of order.",
    "description": """
Statutory Guardrails — VAT Return
=================================

Installs itself with the statutory checks (``l10n_cssk_guardrails``) and our
VAT return (``l10n_cssk_vat_return_base``). The return's readiness panel
gains one line per check that found something in the return's company and
period, with the number of documents (partners, taxes, …) and a link to them:

* domestic VAT charged to an EU business;
* intra-EU 0 % goods without a valid VAT number;
* an EU partner without a country;
* an EU supplier's bill without self-assessed VAT;
* a tax without tax tags;
* fiscal positions in the wrong order;
* an invoice line without a tax, and a tax that differs from the one Odoo
  proposes.

The results are live and leave out what an accountant dismissed with a
reason, and the rules switched off for the company. Every line is advisory
("Check"): the export refuses nothing it accepted before. Shown while the
return is in progress (draft, preview, exported), not on a submitted one.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "license": "AGPL-3",
    "category": "Accounting/Localizations",
    "depends": ["l10n_cssk_guardrails", "l10n_cssk_vat_return_base"],
    "data": [
        "data/cssk_guardrail_actions.xml",
    ],
    "auto_install": True,
    "installable": True,
}
