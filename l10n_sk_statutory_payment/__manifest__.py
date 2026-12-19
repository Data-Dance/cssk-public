# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "SK Statutory Payments",
    "version": "19.0.1.0.0",
    "summary": "Recognise Slovak tax, social and health insurance payments on "
               "bank statements: Finančná správa account prefixes, Sociálna "
               "poisťovňa, health insurers, financial transaction tax.",
    "description": """
SK Statutory Payments
=====================

Slovak recognition rules for ``l10n_cssk_statutory_payment``:

* **Finančná správa**: a tax is paid to the taxpayer's own account at the
  Štátna pokladnica (bank code 8180), whose six-digit prefix names the tax
  (vyhláška MF SR č. 378/2011 Z. z.): 500240 DPH, 500259 preddavky na daň zo
  závislej činnosti, 500224 DPPO, 500267 daň vyberaná zrážkou, 501163 daň
  z motorových vozidiel, 501403 daň z finančných transakcií, and the rest.
  The variable symbol 1100 / 1700 / 8100 + MMRRRR gives the period
  (MM 01-12 a month, 41-44 a quarter, 00 or 99 the year).
* **Sociálna poisťovňa**: Štátna pokladnica account, constant symbol 3118
  (3114 on a decision, 1118 penalties); the specific symbol carries the
  period MMRRRR.
* **Zdravotné poisťovne** (VšZP, Dôvera, Union): payee name at the Štátna
  pokladnica, period in the specific symbol.
* **Daň z finančných transakcií** withheld by the bank (VS 999, KS 8148,
  SS RRRRMM).
* **Osobný účet daňovníka**: when the company's OÚD is set in Settings, a
  tax payment to another taxpayer's account (the owner's personal income tax
  paid from the company's account) is recognised but never booked
  automatically.
* Suggestions only (not booked automatically): a payee named as the
  Finančná správa without its account, bank fees, payments to an employee's
  account.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "license": "AGPL-3",
    "category": "Accounting/Localizations",
    "countries": ["sk"],
    "depends": ["l10n_cssk_statutory_payment"],
    "data": [
        "data/statutory_payment_type_data.xml",
        "data/statutory_payment_rule_data.xml",
        "views/res_config_settings_views.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
}
