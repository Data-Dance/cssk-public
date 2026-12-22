---
title: CZ/SK Payroll — Dated Rule Parameters (OCA Payroll)
summary: The dated statutory values (rates, ceilings, limits) that the Czech and Slovak salary rules read on the OCA payroll engine.
verified: 19.0.1.0.0
---

The Czech and Slovak salary rules read their statutory figures, such as the maximum assessment base, the tax thresholds or the meal allowance limit, from dated *rule parameters*. Odoo Enterprise payroll has these itself; the OCA payroll app does not, so this module adds them, once for both countries. It installs with the Czech or the Slovak OCA payroll and has no settings.

A parameter has a code and values with the date from which each applies; a payslip uses the latest value that applies on its last day. Two values of one parameter on the same date must agree, or the payslip refuses to compute rather than pick one. The Czech payroll also refuses, from 2027, a figure that is published for each year when only last year's value is entered.

Payroll managers edit the values in *Payroll → Configuration → Rule Parameters*; payroll users can read them. A new year's figures normally come with a module update.
