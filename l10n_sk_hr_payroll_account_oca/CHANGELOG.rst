=========
Changelog
=========

[Unreleased]
------------

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **19.0.1.0.5 (2026-11-12), not yet on 18.0:** chart reload keeps each company's configured salary-rule accounts (cssk-public#47); the 18.0 module still writes the defaults unconditionally. Carry the per-side check and its tests. **DISCHARGED 2026-11-16 — do not port this again**: on 18.0 as 18.0.1.0.2 (9366ae2aa).

[19.0.1.1.0] — 2026-12-20
-------------------------

Added
~~~~~

- The *Bonus* rule (``BONUS``) of l10n_sk_hr_payroll_oca is debited to 521, like the
  basic wage. A database set up before the rule existed gets this mapping
  from a migration, for that rule only: every other rule keeps the accounts
  the company chose. ``_l10n_sk_payroll_map_rules`` also takes one rule's
  full xmlid in place of a module name. On 18.0 as 18.0.1.1.0 (18.0 ``c122534fc``).

[19.0.1.0.5] — 2026-11-12
-------------------------

Fixed
~~~~~

- Repeated or deferred chart loading preserves each company's configured salary-rule debit/credit pair, including separate social and health insurer accounts. Defaults are resolved within the native account company domain and replace only an unconfigured pair or an unusable foreign-company fallback.

[19.0.1.0.4] — 2026-11-05
-------------------------

Fixed
~~~~~

- Czech catalogue: translated the strings that were still English.

[19.0.1.0.3] — 2026-10-27
=========================

**Fixed**

- Loading the Slovak chart no longer fails for a user without payroll rights (an accounting manager or settings administrator setting up a new company). OCA payroll gives such a user no write access to salary rules, so mapping their accounts raised an access error and aborted the chart. The mapping now runs as superuser.

[19.0.1.0.2] — 2026-10-27
=========================

**Fixed**

- The *Annual Tax Settlement* line (342000), *Employer Work Obstacle Pay (§ 142)* (521000) and, when installed, the wage surcharges and the minimum-wage top-up (521000) now have accounts. They used to land in the journal's adjustment line. A test asserts that every rule carrying money has an account.

19.0.1.0.1 (2026-07-06)
=======================

* i18n pass: added ``i18n/<module>.pot`` and ``i18n/sk.po`` (module exposes no localizable source strings beyond inherited framework labels; Slovak GL account names remain in code comments only).

