# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "CZ/SK Statutory Guardrails — Control Statement",
    "version": "19.0.1.0.1",
    "summary": "The control statement's readiness panel (KV DPH / KH) lists "
               "what the statutory checks found in its period: domestic VAT "
               "to an EU business, missing self-assessment, VAT number "
               "prefixes.",
    "description": """
Statutory Guardrails — Control Statement
========================================

Installs itself with the statutory checks (``l10n_cssk_guardrails``) and our
control statement (``l10n_cssk_kv_kh_base``: the Slovak kontrolný výkaz DPH
and the Czech kontrolní hlášení). The statement's readiness panel gains one
line per check that found something in its company and period, with the
number of documents or partners and a link to them:

* domestic VAT charged to an EU business (a wrong domestic-supplies row);
* an EU supplier's bill without self-assessed VAT (missing from the
  reverse-charge rows);
* a VAT number prefix that does not match the partner's country (those rows
  quote the counterparty's VAT number);
* an invoice line without a tax, and a tax that differs from the one Odoo
  proposes (the document misses the statement or lands on the wrong row).

The results are live and leave out what an accountant dismissed with a
reason, and the rules switched off for the company. Every line is advisory
("Check"): the export refuses nothing it accepted before. Shown while the
statement is in progress (draft, preview, exported), not on a submitted one.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "license": "AGPL-3",
    "category": "Accounting/Localizations",
    "depends": ["l10n_cssk_guardrails", "l10n_cssk_kv_kh_base"],
    "data": [
        "data/cssk_guardrail_actions.xml",
    ],
    "auto_install": True,
    "installable": True,
}
