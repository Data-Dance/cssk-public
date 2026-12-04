# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "CZ/SK Statutory Guardrails — EC Sales List",
    "version": "19.0.1.3.0",
    "summary": "Why isn't this invoice in my EC sales list? Lists the period's "
               "documents that look intra-EU but are missing from the "
               "súhrnný výkaz / souhrnné hlášení, each with its reason.",
    "description": """
Statutory Guardrails — EC Sales List
====================================

The "why isn't this in" adapter for our own EC sales list engine
(``l10n_cssk_ec_summary_base``). That engine reports a line only when its tax
carries ``cssk_ec_summary_code``; a document that looks intra-EU but whose
taxes do not is silently left out, and the statement comes out short or
empty with nothing to say which document or why.

Two rules, run in the statutory-checks sweep and from the statement itself:

* **EC_NOT_IN_STATEMENT** — a sale to another member state that the
  statement leaves out, with the reason per line: a 0 % tax without an EC
  code, domestic VAT charged to a business quoting a foreign VAT number, or
  no tax at all.
* **EC_ROW_WRONG** — a document the statement does include, on a row that
  will be wrong or blocked: the customer has no VAT number (the export's VIES
  preflight refuses it), no country, or is domestic or outside the EU.

The statement form gains a button with the count of such documents for its
period; it runs both rules and opens the findings, where each can be fixed
or dismissed with a reason.

The period is the statement's own (``_cssk_period_move_ids``), so the
documents judged are exactly the ones the statement considers.

The statement's readiness panel (``ec_tax_uncoded``) names the TAX that
lacks an EC code; this adapter lists the DOCUMENTS left out and why,
including the cases the panel does not judge (VAT charged to an EU business,
no tax). They complement each other on the same form.

The readiness panel itself also lists, one line per rule, what the
statutory checks concerning the EC sales list found in the statement's
period: these two rules, intra-EU 0 % goods without a valid VAT number, and
the customers' VAT numbers (prefix against country, not confirmed in VIES,
no country), and fiscal positions out of order. Live, without what was
dismissed with a reason or switched off for the company, and advisory: the
export refuses nothing it accepted before. Not on a submitted statement.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "license": "AGPL-3",
    "category": "Accounting/Localizations",
    "depends": ["l10n_cssk_guardrails", "l10n_cssk_ec_summary_base"],
    "data": [
        "data/cssk_guardrail_rule_data.xml",
        "data/cssk_guardrail_actions.xml",
        "views/cssk_ec_summary_statement_views.xml",
    ],
    "auto_install": True,
    "installable": True,
}
