=========
Changelog
=========

[Unreleased]
------------

- **19.0.1.9.0 (2026-12-28):** ``l10n_cz_garnish_base_pct`` joins the
  annual-value guard, and ``garnishment_rate_date()`` gives the day whose
  garnishment amounts apply: 1 January of the year the wage is paid in
  (§ 4 nařízení vlády č. 595/2006 Sb.), the payment date where the engine
  records one, otherwise the month after the period.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- Port the guard entry and ``garnishment_rate_date()`` to 18.0 together
  with the two engines' 2027 values (see their CHANGELOGs). Owed since
  2026-12-28.

DISCHARGED 2026-11-10 by 713e20d6 on 18.0 (merged as bdd84c1d) — do not
port this again.

Owed to the 18.0 branch: the child records and the month helpers
(19.0.1.5.0, 2026-11-09). 18.0 keeps the
children's counts on ``hr.contract``; the month helpers go on the contract,
and the reconciliation reads the contract in force on each month's first day
instead of ``_get_version``.

[19.0.1.8.0] — 2026-12-21
-------------------------

Added
~~~~~

- The calculation that spreads a bonus over the quarters it is for (§ 358),
  shared by both engines (``l10n.cz.payslip.bonus.mixin``). On 18.0 as
  18.0.1.5.0 (18.0 ``a23fe316d``).

[19.0.1.7.1] — 2026-12-20
-------------------------

Fixed
~~~~~

- **Nobody could enter an employee's children.** The access rule of the child records (``security/ir.model.access.csv``) was not loaded since 19.0.1.5.0, so every user, HR and payroll managers included, was refused with "You are not allowed to create … records". Upgrading the module restores the access; no data is affected.
- **Installing Slovak or Czech failed.** Two code messages (the agreements total and the yearly parameter check) and one selection label had no ``#. module:``
  comment in the template and both catalogues, and Odoo 19's PoFileReader
  stops on such an entry, so loading either language failed in every
  database with this module installed. The line is restored; the same
  defect as cssk-public#33 in l10n_sk_vat_return.

[19.0.1.7.0] — 2026-12-19
-------------------------

Added
~~~~~

- The field *Health minimum base topped up at another employer* (``l10n_cz_health_min_base_elsewhere``) on the contract version and the employee, read by the payslip of both engines (§ 3 odst. 10 zákona č. 592/1992 Sb.).

[19.0.1.6.0] — 2026-11-21
-------------------------

Added
~~~~~

- ``public_holiday.ABSENCES_OVER_A_PUBLIC_HOLIDAY``: the Czech payroll codes
  of the absences inside which a public holiday is a day of the absence.
  One code, ``CZSICK`` (sickness and quarantine): § 192 odst. 1 of the Labour
  Code compensates them on the public holidays whose wage is otherwise not
  reduced or compensated. Both engines read the list. Not yet on 18.0.

Fixed
~~~~~

- **The income tested against the insurance limit of a DPP or DPČ counts
  the meal allowance paid above its exempt limit** (the ``MEALTAXABLE`` line
  of the engines), on this payslip, on the person's other payslips of the
  month and in the check at confirmation: income that is not exempt from the
  tax is in the assessment base (§ 5 odst. 1 zák. 589/1992 Sb.).
- The help of *Meal allowance / shift* says what happens above the exempt
  limit: it is paid, taxed and insured.

[19.0.1.5.1] — 2026-11-21
-------------------------

Added
~~~~~

- ``hr.version._l10n_cz_relief_version(day)``: the contract version whose
  disability and ZTP/P reliefs hold for the month of *day*, the one in force
  on the month's first day (§ 35ba odst. 3 ZDP). Both engines' ``TAXCREDIT``
  rules read it, so a relief entered on a version dated inside a month counts
  from the next month on either engine. Not yet on 18.0.

[19.0.1.5.0] — 2026-11-09
-------------------------

Added
~~~~~

- **Children for the child tax benefit** (``l10n.cz.employee.child``, on the
  employee): name, date of birth or birth number, ZTP/P, the order of the
  claim, and an optional *Claimed from* / *Claimed to*. A child counts in the
  month of birth and in every month of the claim (§ 35c odst. 10 ZDP); a
  ZTP/P child is doubled at its own order's amount (§ 35c odst. 7). Two
  children cannot be claimed as the first, or as the second, in the same
  months. The payslip and the annual tax reconciliation of both engines read
  the month's children from here; without any record they use the counts on
  the contract version, as before.

Changed
~~~~~~~

- Guide: how to record the children; the reconciliation's limitations no
  longer list what the engines fixed in October 2026 (posting, previous
  employers, the 50 Kč minimum, one record a year).

[19.0.1.4.0] — 2026-11-09
-------------------------

Added
~~~~~

- a guard refusing to carry the meal limit and garnishment amounts into a later year, from 2027.

[19.0.1.3.0] — 2026-11-09
-------------------------

Fixed
~~~~~

- several agreements of one person with one employer are added up for the insurance limit (§ 7 odst. 4, § 7a odst. 3 of Act 187/2006 Sb.).

[19.0.1.2.0] — 2026-11-09
-------------------------

Added
~~~~~

- the *Working pensioner discount* field.

[19.0.1.1.2] — 2026-11-08
-------------------------

Changed
~~~~~~~

- Guide: the 2027 statutory figures, what is not published yet, and the
  separate tax base of § 6 odst. 4 from 2027.

[19.0.1.1.1] — 2026-11-05
-------------------------

Fixed
~~~~~

- Slovak catalogue: translated the strings that were still English.

[19.0.1.1.0] — 2026-10-27
=========================

Added
~~~~~

- **Short-time work compensation (§ 209) is a company setting**, under
  *Settings → Employees → Work Organization*, 100 % by default. Lower it only
  when an agreement with the trade union or an internal regulation sets a
  lower rate; payslips never pay less than the statutory 60 %.
- Shared helpers for both payroll engines: the health insurance premium
  (rounded up per employee, the employee's third rounded up, the minimum base
  top-up on the right side), the minimum base prorated by calendar days, and
  the 14-day limit of sickness compensation across consecutive sick-leave
  requests.

[19.0.1.0.0] — 2026-10-27
=========================

Added
~~~~~

- **Initial release: one shared base for both Czech payroll engines.** The
  Czech employee fields on the contract and the employee form (agreement type,
  taxpayer declaration, ZTP/P, invalidity, children, state-insured person,
  meal allowance, garnishment dependants, average hourly earnings, social
  insurance discount category), their contract-template whitelist and the
  statutory annual leave accrual plans used to be declared twice, once in the
  OCA and once in the Enterprise payroll module. They are now declared here
  once. Who may see the fields is still decided by the payroll module you run.
- **Existing databases keep everything.** Installing this module next to an
  already installed payroll module adopts that module's accrual plans in place,
  so allocations, assignments and translations stay attached to the same
  records; the employee data stays in the same columns.
- The user guide of the Czech payroll family now lives on this module's page.
