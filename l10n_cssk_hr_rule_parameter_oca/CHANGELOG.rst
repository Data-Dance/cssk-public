=========
Changelog
=========

19.0.1.0.0 (2026-12-22)
=======================

* The model ``hr.rule.parameter`` and its values, moved out of
  ``l10n_sk_hr_payroll_oca`` and ``l10n_cz_hr_payroll_oca``. Both declared the
  model, and Odoo builds a fresh class for each declaration, so with both
  installed the one loaded last replaced the other's whole lookup: the Czech
  refusal of last year's annual figures from 2027, or the Slovak refusal of
  two conflicting values on one date, was lost. The lookup is the Slovak one;
  ``_check_parameter_value`` lets a country refuse the value it picked, and the
  Czech payroll uses it. The views, the menu and the access rules move here
  too, so a database with both countries has one *Rule Parameters* menu.
