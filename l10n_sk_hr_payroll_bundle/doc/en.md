---
title: Slovak Payroll — complete Community set
summary: Installs the whole Slovak payroll on the Community engine in one step — salary rules, wage surcharges, garnishment and every monthly and annual filing.
verified: 19.0.1.0.0
---

## What it is for {#purpose}

The Slovak payroll is split into a dozen modules: the salary rules for one
engine, the wage surcharges, garnishment and one module per
filing. This module installs all of them at once, for a company that runs
payroll on the Community engine (OCA *payroll*). It has no screens, rules or
data of its own.

The easiest way to install it is the **Mzdy** switch in *Accounting →
Configuration → Settings*, block **Czech / Slovak Localization**, added by
[module:l10n_sk_datadance](module:l10n_sk_datadance). Tick it and save.

## What it installs {#contents}

| Area | Module |
|---|---|
| Salary rules and structures | [module:l10n_sk_hr_payroll_oca](module:l10n_sk_hr_payroll_oca) |
| Wage surcharges (*príplatky*) | [module:l10n_sk_hr_payroll_surcharges_oca](module:l10n_sk_hr_payroll_surcharges_oca) |
| Monthly social-insurance statement (MVP) | [module:l10n_sk_hr_payroll_mvp](module:l10n_sk_hr_payroll_mvp) |
| Social-insurance statement for work agreements (VPP) | [module:l10n_sk_hr_payroll_vpp](module:l10n_sk_hr_payroll_vpp) |
| Health-insurance statements | [module:l10n_sk_hr_payroll_health](module:l10n_sk_hr_payroll_health) |
| Monthly tax overview (*prehľad*) | [module:l10n_sk_hr_payroll_monthly_tax_overview](module:l10n_sk_hr_payroll_monthly_tax_overview) |
| Annual tax report (*hlásenie*) | [module:l10n_sk_hr_payroll_annual_tax_report](module:l10n_sk_hr_payroll_annual_tax_report) |
| Pension record sheet (ELDP) | [module:l10n_sk_hr_payroll_eldp](module:l10n_sk_hr_payroll_eldp) |
| Registration of employees with the Sociálna poisťovňa (RLFO) | [module:l10n_sk_hr_payroll_rlfo](module:l10n_sk_hr_payroll_rlfo) |
| Wage garnishment (*exekučné zrážky*) | [module:l10n_cssk_hr_payroll_garnishment_oca](module:l10n_cssk_hr_payroll_garnishment_oca), [module:l10n_cssk_hr_payroll_garnishment_account](module:l10n_cssk_hr_payroll_garnishment_account) |

Everything these need — the OCA payroll engine, the shared Slovak payroll
base and the declaration framework — comes with them. The setup itself is
described in [the Slovak payroll guide](module:l10n_sk_hr_payroll_base).

## What it leaves out {#scope}

- **Odoo Enterprise payroll.** Enterprise has its own engine; the Slovak
  bridges for it install themselves next to Odoo's Slovak payroll. Do not
  install this module on Enterprise.
- **Accounting of payslips**,
  [module:l10n_sk_hr_payroll_account_oca](module:l10n_sk_hr_payroll_account_oca),
  for now. It needs the OCA module *payroll_account*, which has not been
  released for Odoo 19 yet. Where it is available, install the accounting
  module separately; the bundle will include it once it is released.
- **The parity harness** (`l10n_sk_hr_payroll_parity`), which compares the two
  engines and is meant for testing.

Unticking the switch uninstalls only this module; the payroll modules it
brought stay installed, together with your payslips.
