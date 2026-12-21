# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "CZ/SK Statutory Guardrails",
    "version": "19.0.1.7.0",
    "summary": "Finds the documents, partners and settings that would make "
               "a Slovak or Czech VAT filing, or the books, come out wrong — "
               "before the filing does — and says which record and why.",
    "description": """
CZ/SK Statutory Guardrails
==========================

A fault in master data or in a document is usually discovered only when a
filing comes out wrong, or empty, and nothing then says which record or why.
This module checks the source instead:

* a **rule registry** (``cssk.guardrail.rule``): each rule declares its scope,
  level, countries, validity dates, statute reference, the record to open to
  fix it and its guide page; its results have the shape of the filing
  kontroly (``desc`` / ``detail`` / ``severity``), so a filing can report
  through the same channel (``cssk.guardrail.engine.check_kontroly``);
* **findings as records**: one per rule and record, dismissed only with a
  reason, tracked, and re-opened when the data the rule judged changes;
* a **period sweep** with a findings list grouped by rule;
* a **document banner** on invoices and bills, switched OFF by default per
  company, showing only the rules qualified for it (false positives measured
  under 5 % on real data). Each finding there says **what to check**: the
  contact, product or fiscal-position setting that usually causes it, then
  how to have Odoo recompute the document, never "change the tax on the
  line". The document is re-checked on save and post, and its findings can
  be dismissed with a reason from the banner;
* **per-company rule switches**;
* the **filing readiness panels**: each rule names the filings it concerns
  (``filing_keys``), and the auto-install bridge of each of our filings
  (VAT return, control statement, EC sales list) lists the rule's live
  results for the filing's period there, advisory.

Engine-neutral on purpose: it depends on ``account`` only, reads Odoo's own
tax tags rather than any filing engine, and installs in any Slovak or Czech
database. ``base_vat`` and ``l10n_cssk_vies`` are used when present (format
check, VIES evidence), never required.

Rules are VAT checks or accounting checks (``category``).

Accounting checks, from the accountant's list of her most common errors: a
receivable or payable account of the wrong type on a contact; an invoice
paid as soon as it is posted; an invoice line without a tax; a tax that
differs from the one Odoo proposes; a payment left on 311 / 321 beside the
invoice it pays; and a bill booked in a later month than its supply. Vendor bills against their purchase order are checked by
``l10n_cssk_guardrails_purchase``.

Phase 1 rules: domestic VAT to an EU business; intra-EU 0 % goods without a
valid VAT ID; VAT-ID prefix against country; VIES not valid or not checked;
EU partner without a country; EU supplier's bill without self-assessed VAT;
taxes used in the period without tax tags; fiscal positions that 19.0's
first-match order never reaches.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "license": "AGPL-3",
    "category": "Accounting/Localizations",
    "depends": ["account", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "security/cssk_guardrail_security.xml",
        "data/cssk_guardrail_rule_data.xml",
        "views/cssk_guardrail_rule_views.xml",
        "views/cssk_guardrail_finding_views.xml",
        "wizards/cssk_guardrail_sweep_views.xml",
        "wizards/cssk_guardrail_dismiss_views.xml",
        "views/account_move_views.xml",
        "views/res_config_settings_views.xml",
        "views/cssk_guardrail_menus.xml",
    ],
    "installable": True,
}
