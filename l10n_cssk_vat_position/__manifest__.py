# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "CZ/SK VAT Position",
    "version": "19.0.1.0.0",
    "summary": "The VAT of the open period before the return: posted so far, "
               "drafts, bills expected to arrive, the payment and its due date.",
    "description": """
CZ/SK VAT Position
==================

What the VAT return of a period will say, while the period is still being
booked. The figures come from the return itself: the form version of the
period, its line definitions and its evaluator (``l10n_cssk_vat_return_base``),
run over

* the posted documents of the period so far,
* the draft documents dated in it, placed in the period by the same rule as
  the return (tax point for sales, deduction date for purchases),
* the bills that arrive every period and have not arrived yet, estimated from
  the supplier's earlier bills.

Plus the payment or refund this leads to (after the excess deduction carried
in from the previous return), its due date (the 25th, moved off weekends and
days of rest), the balance on the bank accounts, bills whose deduction falls
in another period, and the readiness of the company for the return.

Every Monday the position of the open period is posted to the company's
digest channel (Accounting settings → Taxes), with what needs attention:
a payment above the bank balance, a return due within a week, regular
suppliers whose bill has not arrived, missing company data.

Nothing is booked and nothing is filed: the return stays the return.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "license": "AGPL-3",
    "category": "Accounting/Localizations",
    "depends": ["l10n_cssk_vat_return_base", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "views/vat_position_views.xml",
        "views/res_config_settings_views.xml",
        "data/ir_cron.xml",
    ],
    "installable": True,
}
