# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Slovakia — Payroll (complete Community set)",
    "version": "19.0.1.0.0",
    "category": "Human Resources/Payroll",
    "countries": ["sk"],
    "summary": "Installs the whole Slovak payroll on the Community engine in "
               "one step: salary rules, wage surcharges, "
               "garnishment and every monthly and annual filing.",
    "author": "Data Dance s.r.o.",
    "website": "https://github.com/Data-Dance/l10n_cssk",
    "license": "AGPL-3",
    # Community engine (OCA `payroll`) only. The `_ee` bridges are left out
    # because Enterprise has its own engine and they may not be published; the
    # `_parity` modules are test harnesses, not something a customer runs.
    # `payroll` arrives through `l10n_sk_hr_payroll_oca`.
    #
    # NOT YET: `l10n_sk_hr_payroll_account_oca`. It needs OCA `payroll_account`,
    # which has no 19.0 release (OCA/payroll#269, open on 2026-11-02), so a
    # hard dependency would make this bundle uninstallable everywhere the
    # engine is installed from OCA, the hosted tenants included. Add it here
    # the day #269 merges; `tests/test_bundle.py` says so too.
    "depends": [
        # engine and rules
        "l10n_sk_hr_payroll_oca",
        "l10n_sk_hr_payroll_surcharges_oca",
        # filings
        "l10n_sk_hr_payroll_mvp",
        "l10n_sk_hr_payroll_vpp",
        "l10n_sk_hr_payroll_health",
        "l10n_sk_hr_payroll_monthly_tax_overview",
        "l10n_sk_hr_payroll_annual_tax_report",
        "l10n_sk_hr_payroll_eldp",
        "l10n_sk_hr_payroll_rlfo",
        # garnishment (exekučné zrážky)
        "l10n_cssk_hr_payroll_garnishment_oca",
        "l10n_cssk_hr_payroll_garnishment_account",
    ],
    "data": [],
    "installable": True,
}
