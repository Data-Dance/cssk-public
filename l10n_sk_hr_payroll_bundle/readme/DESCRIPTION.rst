Installs the complete Slovak payroll on the Community engine (OCA ``payroll``)
in one step: the Slovak salary rules and structures, wage surcharges, wage
garnishment, and every monthly and annual filing (MVP, VPP, health insurance,
monthly tax overview, annual tax report, ELDP, RLFO).

Payslip accounting (``l10n_sk_hr_payroll_account_oca``) is not included yet:
it needs OCA ``payroll_account``, which has no 19.0 release. Install it
separately where ``payroll_account`` is available.

The module contains no code or data of its own; it only depends on the
modules above. It is the target of the *Mzdy* switch in the Slovak
localization settings (``l10n_sk_datadance``).

Enterprise customers use Odoo's own payroll engine with the ``_ee`` bridges,
which install themselves; this module is not for them.
