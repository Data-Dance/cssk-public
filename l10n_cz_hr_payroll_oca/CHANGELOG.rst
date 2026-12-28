=========
Changelog
=========

[18.0.1.25.1] — 2026-12-28
--------------------------

Fixed
~~~~~

- Answers ``_cssk_payslip_line_direction`` for
  ``l10n_cssk_payroll_declaration_base`` 18.0.1.6.0: a refund's copied lines
  are positive, so the payroll declarations count them back. Port of
  19.0.1.30.1 (19.0 ``30d7a8244``).

[18.0.1.25.0] — 2026-12-28
--------------------------

Fixed
~~~~~

- The *Bonus* input's field is labelled *Quarters Covered (CZ)*.
  With the Slovak payroll installed beside this one, both fields were
  *Quarters Covered* and Odoo warned at every start that two fields of
  ``hr.payslip.input`` share a label. The Slovak and Czech translations are
  unchanged. On 19.0 in the same round.

[18.0.1.24.0] — 2026-12-28
--------------------------

Fixed
~~~~~

- A refunded payslip no longer counts twice. The OCA engine refunds a
  payslip by confirming a copy of it marked as a credit note, with the same
  positive lines and worked days, and keeps the original confirmed. The
  average earnings, the year's maximum assessment base for social insurance
  and the annual tax reconciliation added that copy to the original instead
  of taking it back: a refunded month counted twice in the average, used up
  the maximum base twice, so a later month could pay too little social
  insurance or none, and entered the reconciliation twice. They now count a
  refund negative, through ``_l10n_cz_refund_sign``. Payslips already
  confirmed are not recomputed: check those computed after a refund in the
  same year. On 19.0 as 19.0.1.29.0.

[18.0.1.23.0] — 2026-12-28
--------------------------

Fixed
~~~~~

- The dated rule parameters (``hr.rule.parameter``) come from the new module
  ``l10n_cssk_hr_rule_parameter_oca``, which this one now depends on and
  extends. With the Slovak OCA payroll installed beside this one, the module
  loaded last replaced the other's definition of the model whole, so the
  Czech refusal of last year's annual figures from 2027 was lost. The views,
  the menu and the access rules move there too; an update installs the new
  module and keeps the parameters, their values and the columns. The Czech
  guard is now ``_check_parameter_value``. On 19.0 as 19.0.1.28.0.

[18.0.1.22.0] — 2026-12-21
--------------------------

Added
~~~~~

- A bonus for a period longer than a calendar quarter counts by its shares in
  the average earnings (§ 358 zákoníku práce). The *Bonus* input has *Quarters
  Covered* (``l10n_cz_bonus_quarters``, 1 by default): each quarter from the
  one of payment counts one share, weighed by the hours worked out of the
  working-time fund, at most whole. It used to count whole in the quarter of
  payment. Payslips already confirmed keep 1. A refund takes its shares back.
  Pay and deductions do not change. Update the base modules of both countries
  together with this one (``-u
  l10n_sk_hr_payroll_base,l10n_cz_hr_payroll_base``). Port of 19.0.1.27.0.

[18.0.1.21.0] — 2026-12-20
--------------------------

Added
~~~~~

- **A one-off taxable bonus (odměna, prémie).** The new payslip input *Bonus* (code ``BONUS``) becomes a payslip line of its own, rule ``BONUS``, inside gross pay: both insurances, the tax, the child tax bonus and net pay follow it. Absences do not reduce it. It counts in the average earnings of the next quarter (§ 353 odst. 1 zákoníku práce) and in the wage compared with the minimum wage (§ 111 odst. 1). It is posted with the gross wage. A database where a rule or an input with the code ``BONUS`` was made by hand must drop its own, or the bonus is paid twice. Not handled: a bonus for a period longer than a quarter (§ 358) counts whole in the quarter it is paid in. Port of 19.0.1.26.0.

[18.0.1.20.0] — 2026-12-19
--------------------------

Added
~~~~~

- **A health minimum-base top-up paid through another employer.** An employee with more than one employer pays the top-up through the employer they choose (§ 3 odst. 10 zákona č. 592/1992 Sb.). The new field *Health minimum base topped up at another employer* (``l10n_cz_health_min_base_elsewhere``) on the contract says the employee chose another one; the payslip then adds no top-up. It skips the whole top-up, including one this employer would owe for an obstacle on its own side. Port of 19.0.1.25.0.

[18.0.1.19.0] — 2026-12-19
--------------------------

Added
~~~~~

- **2023 and 2024 payslips compute.** Every Czech rule parameter has a value dated 1. 1. 2023 and 1. 1. 2024 (the social discount also 1. 2. 2023), each with its source in a comment and in ``docs/cz_payroll_legal.md`` section 11; the garnishment parameters also get their 2025 values. The input-driven garnishment rounds the protected amount to six places before rounding it up to the crown, and the annual reconciliation caps penzijní spoření and životní pojištění at 24 000 Kč each for a year before 2024 (§ 15 odst. 5 and 6 ZDP as worded then). Not modelled for those years: the student relief of 2023 and the školkovné. Port of 19.0.1.24.0.

[18.0.1.18.1] — 2026-11-16
--------------------------

Fixed
~~~~~

- **Updating the module failed with approved leave, and reset company settings.** Reloading the starter leave types rewrote their ``request_unit``, which recomputed approved absences and failed the native leave state check, and overwrote each company's own choices. The starter leave types are now installation defaults (``noupdate``); everything else in those files stays updatable. The same defect as cssk-public#40 in the Slovak engines. Port of 19.0.1.20.1.

[18.0.1.18.0] — 2026-11-10
--------------------------

Fixed
~~~~~

- **The child tax benefit is counted month by month.** The annual tax
  reconciliation multiplied today's child counts by twelve, so a child born
  in September was reconciled as twelve months instead of four, and a child
  who left the household in the spring as the whole year. It now adds up
  each month: the employee's child records, or else the counts of the
  contract in force on the month's first day. The payslip reads the same
  month's children.
- **A ZTP/P child is doubled at its own order's amount**, not at the first
  child's (§ 35c odst. 7 ZDP), when the children are recorded.
- **The monthly child bonus is paid only from 50 Kč** (§ 35d odst. 4 ZDP);
  a smaller one is left to the annual reconciliation.

Added
~~~~~

- The children list on the employee form (page *Settings*).

Ported from 19.0.

[18.0.1.17.0] — 2026-11-09
--------------------------

Fixed
~~~~~

- 2027 separate base rounds to whole crowns; working pensioner discount (rule SOCIAL_PENSIONER); agreements add up for the insurance limit, checked on confirmation; a payslip from 2027 refuses a meal or garnishment figure from an earlier year. Ported from 19.0.

18.0.1.16.0 (2026-11-09)
========================

Back-ported from 19.0: every change below, as released there.

[19.0.1.16.0] — 2026-11-08
--------------------------

Added
~~~~~

- **The 2027 statutory figures.** Average wage 51 663 Kč (NV č. 177/2026
  Sb.: 48 900 Kč x 1,0565, rounded up) and what follows from it: the
  maximum assessment base 2 479 824 Kč (48x) and the 23 % threshold
  154 989 Kč a month / 1 859 868 Kč a year (3x / 36x). Minimum wage
  24 900 Kč / 148.30 Kč an hour (sdělení č. 171/2026 Sb.), which is also
  the health minimum base, and the bonus income tests 12 450 Kč a month /
  149 400 Kč a year. Sick-pay reduction thresholds 301.53 / 452.20 /
  904.23 Kč (sdělení č. 185/2026 Sb., x 0.175). Unchanged rates and credits
  carry over. The tax-exempt meal allowance and the garnishment amounts
  for 2027 were not published yet: the 2026 values apply until added.

Fixed
~~~~~

- **Withholding tax on small-scale employment up to 2026.** § 6 odst. 4
  písm. b) ZDP covers any employment below the rozhodný příjem, not only a
  DPČ: a pracovní poměr below 4 500 Kč without a declaration was taxed by
  the advance instead. The limits now count the taxable income (sick pay
  included), so a month of sick leave is not mistaken for one.

[19.0.1.15.0] — 2026-11-08
--------------------------

Added
~~~~~

- **Separate tax base (§ 6 odst. 4), ``PAR6BASE``.** From January 2027
  Act No. 360/2025 Sb. keeps income without a declaration below the limits
  (a DPP below the DPP amount, any income below the rozhodný příjem) a
  separate base, but for the advance instead of the withholding tax. The
  amount is unchanged (``INCOMETAX``); the new memo line marks it for the
  monthly employer report.
- **2027 limits**: the DPP amount 12 500 Kč (sdělení č. 184/2026 Sb.) and
  the rozhodný příjem 5 000 Kč, from the 2027 average wage of 51 663 Kč
  (NV č. 177/2026 Sb.).

Fixed
~~~~~

- Comments, docs and the 19.0.1.13.4/19.0.1.12.3 entry said Act No.
  360/2025 Sb. repeals § 6 odst. 4 ZDP; it rewords it.

[19.0.1.14.0] — 2026-11-08
--------------------------

Added
~~~~~

- **The spouse on the annual tax reconciliation**: name, birth number or
  date of birth, ZTP/P, and the months of the credit, which the Czech monthly
  employer report (JMHZ) has to carry with the spouse credit.
- **Performed on**: the date the reconciliation was done, set when it is
  first computed; posting the settlement now also records the payslip it was
  posted to. The monthly employer report reports the reconciliation in that
  payslip's month.

[19.0.1.13.4] — 2026-11-07
--------------------------

Changed
~~~~~~~

- **No withholding tax (srážková daň) on employment income from January
  2027.** Act No. 360/2025 Coll. repeals § 6 odst. 4 of the Income Taxes
  Act from 1 January 2027: a DPP below the DPP threshold, or a DPČ below the
  rozhodný příjem, without a taxpayer declaration is then taxed by the
  ordinary advance (``INCOMETAX``), not by ``WHTAX``. Credits still need the
  declaration. The period decides, not the payment date, so a December 2026
  agreement paid in January 2027 is still withheld. A new dated rule
  parameter, ``l10n_cz_wh_tax_dependent``, carries the switch.

[19.0.1.13.3] — 2026-11-05
--------------------------

Fixed
~~~~~

- Slovak catalogue: translated the strings that were still English.

[19.0.1.13.2] — 2026-10-31
==========================

**Fixed**

- **Salary rules and categories are shared by every company.** They took
  the company of whoever installed the module, so the Czech payroll
  structures showed no rules in any other company and could not compute a
  payslip there. The structures were already company-less; the rules now
  are too, and upgrading the module repairs an existing database.

[19.0.1.13.1] — 2026-10-27
==========================

Fixed
~~~~~

- **Payslip lines, inputs and worked days are confined to your companies.**
  OCA payroll restricts payslips to the user's companies but not what hangs
  off them, so a payroll user of one company could read another company's
  payslip lines — wages and deductions — from the *Payslip Lines* list, a
  report or an export.

Changed
~~~~~~~

- **Czech translation.** Time-off types, rule parameters and labels added since the last translation pass showed in English; they are translated now.

[19.0.1.13.0] — 2026-10-27
==========================

Fixed
~~~~~

- **Sickness compensation is paid for the first 14 calendar days of an
  incapacity only** (§ 192 odst. 1 of the Labour Code). It was paid for every
  sick hour of the month. Consecutive sick-leave requests count as one
  incapacity, also across two months.
- **Sickness compensation is taxed.** It is now part of the tax base (§ 6 of
  the Income Tax Act), still without social and health insurance. Net pay of
  a month with sick leave is lower by the tax on it. The child tax bonus
  income test counts it too.
- **Health insurance is rounded up to whole crowns per employee**, and the
  employee pays one third of the rounded premium, rounded up; the employer the
  rest (§ 2 odst. 2 of Act 592/1992 Sb., § 9 odst. 2 of Act 48/1997 Sb.).
  Premiums differ from before by up to a crown.
- **The health minimum base is prorated by calendar days** outside the
  employment and of sickness, family care, paid personal obstacles and
  maternity or parental leave (§ 3 odst. 9), and does not apply to a ZTP/P
  card holder (§ 3 odst. 8). Unpaid leave still does not reduce it.
- **The employer pays the health top-up when an employer-side obstacle is on
  the payslip** (§ 3 odst. 10). The employee used to pay it.
- **Short-time working (§ 209) is paid at 100 %** unless the company setting
  records an agreed lower rate (at least 60 %). It defaulted to 60 %, which is
  lawful only under an agreement or internal regulation.
- **Social insurance discount: the remaining statutory tests.** No discount
  for an agreement (DPP, DPČ), for a base above 1.15 % of the average wage
  per hour, or (except under 21) for more than 138 hours in the month,
  prorated for a partial month (§ 7a odst. 1 and 3 of Act 589/1992 Sb.). The
  1.5× cap now rounds up as the law says.
- The wage garnishment fallback counts sickness compensation in the net wage.
- The time-off type *Employer Obstacle — Short-time Working (§ 209)* no
  longer shows "60 %" in its name.

- **Annual tax reconciliation (roční zúčtování) can be posted from the form.**
  Choose the draft *Settlement Payslip* (at the latest the March payslip) and
  press *Post to Payslip*; until now the posting method needed an argument no
  button could pass.
- **50 Kč and 100 Kč minimums.** The refund and the bonus top-up are paid only
  when together more than 50 Kč (§ 35d odst. 8, § 38ch odst. 5 ZDP); the
  annual child bonus only from 100 Kč (§ 35c odst. 3). *Settlement Total* is
  zero below that.
- **Previous employers.** Income, advances and child bonuses from the
  previous employers' Potvrzení o zdanitelných příjmech can be entered and are
  included (§ 38ch odst. 4).
- **One reconciliation per employee and year is enforced again.** The rule
  was an ``_sql_constraints`` list, which Odoo 19 ignores.

- **A payslip created without a contract gets the same social discount,
  sick-pay and health figures as one created from the form.** OCA payroll
  fills the payslip's contract only in the form and the batch wizard; the
  Czech helpers read that field and saw no contract, so the § 7a discount
  dropped to zero. They now fall back to the contract the engine computes on.

Added
~~~~~

- **The Czech fields are on the employee form**, *Payroll* tab, group
  *Czech Payroll*, not only on the contract template.
- **The Czech Payroll Code can be set on the time-off type form**, so your
  own time-off types reach the payslip correctly.
- **Rule Parameters menu** under *Payroll → Configuration*: the dated
  statutory figures can be read by payroll users and changed by payroll
  managers.
- The uniqueness of a rule parameter code is enforced again; Odoo 19 had
  silently dropped it.

[19.0.1.12.0] — 2026-10-27
==========================

Changed
~~~~~~~

- **The Czech employee fields and the annual leave accrual plans moved to the
  new shared module** ``l10n_cz_hr_payroll_base``, which this module now
  depends on and which an upgrade installs. Nothing changes on screen and no
  data is lost: the fields keep their values and their access group, and the
  existing accrual plans are adopted in place, so allocations keep pointing at
  them. External IDs of the plans are now
  ``l10n_cz_hr_payroll_base.accrual_plan_cz_holiday_*``.
- The family user guide moved to the base module; this module's page is now
  a short summary that links to it.

[19.0.1.11.2] — 2026-10-27
==========================

Fixed
~~~~~

- **Every DPP now uses the DPP insurance threshold.** A DPP not ticked as
  *Notified DPP* fell back to the 4 500 Kč DPČ threshold, so a DPP paying
  between 4 500 and 12 000 Kč was charged social and health insurance and an
  advance tax instead of the 15 % srážková daň. Since 1. 1. 2025 § 7a odst. 1
  zák. 187/2006 Sb. sets one amount for every DPP — 25 % of the average wage
  rounded down to 500 Kč (11 500 Kč in 2025, 12 000 Kč in 2026) — and the
  health insurance (§ 5 písm. a) bod 3 zák. 48/1997 Sb.) and srážková daň
  (§ 6 odst. 4 písm. a) ZDP) follow it. The law has no "notified" DPP, so the
  *Notified DPP* field is removed.
- **Carried-over dovolená no longer expires.** The statutory accrual plans
  removed unused carried-over leave 364 days after the 1 January carryover.
  § 218 zákoníku práce has no forfeiture: the employer must schedule the
  leave by the end of the following year, the employee may schedule it after
  30 June, and leave unused when the employment ends is paid out (§ 222
  odst. 2). The plans now carry leave over without any validity. An upgrade
  clears the pending expiry date on existing allocations; days an earlier
  expiry already removed are not restored and need a manual allocation.
- **2026 sickness-compensation reduction thresholds rounded up to the
  haléř** (285.78 / 428.58 / 856.98 Kč instead of 285.775 / 428.575 /
  856.975 Kč), as § 192 odst. 2 zákoníku práce requires.

[19.0.1.11.1] — 2026-09-13
==========================

Fixed
~~~~~

- **Terms the translation catalogue never carried.** Strings that reach the
  user were absent from the template — a field with no ``string=``, a mixin
  field addressed to the abstract model's ``ir.model.fields`` row rather
  than each concrete one, or a whole category the offline exporter never
  emitted. An absent term cannot be translated and shows English in an
  otherwise Czech screen. The template and the catalogues now carry them,
  and the Czech is written.

18.0.1.6.0 (2026-08-08)
=======================

* **Fixed: every accrual level started a day late.**
  ``hr.leave.accrual.level.start_count`` defaults to 1 day on 18.0 (0 on
  19.0), so the level began the day after the allocation and Odoo prorated
  the first period 30/31. Pinned to 0 on all four levels. 19.0 was never
  affected.

18.0.1.5.0 (2026-08-08)
=======================

Backported from 19.0.

* **Added §§ 207-209 překážky na straně zaměstnavatele**: prostoj (nejméně
  80 %), povětrnostní vlivy (nejméně 60 %), jiné překážky (100 %) and částečná
  nezaměstnanost (nejméně 60 %). Each has its own worked-day code and dated
  percentage, and one ``PREKAZKANAHRADA`` rule sums them. Previously every one
  of these had to be recorded as the § 199 paid obstacle, which pays the FULL
  průměrný výdělek — overpaying a prostoj by a fifth and a short-time month by
  two fifths.
* **Added §§ 195-196 mateřská / rodičovská / otcovská**, §§ 201-203
  general-interest absences, § 232 study leave (paid and unpaid) and
  karanténa. All ride existing codes and need no money rule; the employer pays
  nothing for the family leaves, which are dávky of ČSSZ.

18.0.1.4.3 (2026-07-07)
=======================

* Corrected the dovolená carryover validity to 364 days for a clean steady-state
  one-year forfeit. The previous 12-month validity expired on the same 1 Jan as
  the carryover, and Odoo's expiry recompute then looked one carryover too far
  ahead, drifting into a two-year retention from the second cohort on. 364 days
  lands the expiry on ~31 Dec, just before the 1 Jan carryover, so leave earned
  in year N carries into N+1 and lapses at the end of N+1 -- every cycle. The
  multi-year test now drives five successive year-end/1 Jan cycles and asserts a
  clean one-year forfeiture each time (steady-state balance ~20 days, never two
  years) with the expiry always at end of December.

18.0.1.4.2 (2026-07-07)
=======================

* Added the § 218 zákoníku práce one-year carryover window to the dovolená
  accrual plans. Unused annual leave carries into the following calendar year,
  but leave still untaken a year after it rolled over is forfeited. On the
  holiday accrual levels (the 4-week and 5-week per-worked-week plans and the
  archived "full entitlement on 1 Jan" variants) this is now expressed with
  ``accrual_validity`` = 12 months, which Odoo counts from the 1 Jan carryover
  date, so leave earned in year N rolls over on 1 Jan N+1 and expires on
  1 Jan N+2. A new multi-year test (``tests/test_holiday_carryover.py``) drives
  the accrual engine across three successive 1 Jan carryovers and asserts the
  forfeiture of the untaken carried days.

18.0.1.4.1 (2026-07-07)
=======================

* Made the leave accrual-plan ``name`` translatable. Core Odoo defines
  ``hr.leave.accrual.plan.name`` as a non-translatable ``Char``; a small model
  inherit (``models/hr_leave_accrual_plan.py``) redefines it with
  ``translate=True`` so the statutory dovolená plans ship an English source term
  and a Czech (cs) translation, like every other user-facing name. Normalized
  the four plan names to clean English (e.g. ``Statutory annual leave — 4 weeks
  (160 h/year)``, ``Annual leave — 4 weeks, full entitlement on 1 Jan (160 h)``)
  and added their Czech translations in ``i18n/cs.po``.

18.0.1.4.0 (2026-07-07)
=======================

* Country-scoped the payroll and time-off configuration, like the accounting
  localization: ``hr.payroll.structure`` gains a ``country_id`` (and its
  ``company_id`` is relaxed to optional so a structure can be country-global);
  the shipped salary structure is set to country CZ with no company, and every
  CZ leave type (``hr.leave.type.country_id`` made settable on 18.0) carries
  country CZ. Global record rules now filter the salary-structure list, the
  time-off configuration and the ``struct_id`` selection to the country of the
  user's active company, so a CZ company only sees CZ (and country-global)
  config. Accrual plans have no ``country_id`` in core and are scoped
  indirectly through their (country-scoped) leave type.

18.0.1.3.2 (2026-07-06)
=======================

* English source strings + Czech translation: all user-facing source strings
  (field labels, help tooltips, selection options, salary rules / categories,
  rule parameters, leave and accrual-plan record names) rewritten to clean
  English with no mixed-language content; shipped ``i18n/<module>.pot`` and a
  complete Czech ``i18n/cs.po``.

18.0.1.3.1 (2026-07-06)
=======================

* Optional/alternative statutory-limit leave configuration
  (``data/hr_leave_options_data.xml``):

  * Two ARCHIVED (``active=False``) "full entitlement at start of year" dovolená
    accrual plans as an alternative to the per-worked-week accrual —
    ``accrual_plan_cz_holiday_4w_yearstart`` (160 h) / ``_5w_yearstart`` (200 h):
    the whole year's entitlement is granted in a single yearly milestone on
    1 January (frequency yearly, accrued_gain_time=start, not worked-time based).
    Un-archive to use.
  * OČR / ošetřovné statutory day-limit leave types (active): krátkodobé
    ošetřovné 9 dní (16 for a lone parent, zák. č. 187/2006 Sb. § 39) and
    dlouhodobé ošetřovné 90 dní (§ 41a–41c). OČR is a ČSSZ nemocenské benefit,
    not employer pay; ``requires_allocation`` lets a company cap recorded OČR.
  * Paid-obstacle day-limit leave type (active): doprovod k lékaři max 1 den
    (NV č. 590/2006 Sb.); per-reason limits (svatba, pohřeb, stěhování, …) are
    documented in the file header.

18.0.1.3.0 (2026-07-06)
=======================

* Statutory Czech annual-leave (dovolená) accrual plans, attached to the
  CZ holiday time-off type. Two ``hr.leave.accrual.plan`` records model the
  hours-based entitlement in force since 1.1.2021 (zákoník práce § 212–§ 213):
  ``accrual_plan_cz_holiday_4w`` (minimum výměra 4 týdny = 160 h/rok) and
  ``accrual_plan_cz_holiday_5w`` (5 týdnů = 200 h/rok). Each carries one weekly,
  worked-time-based level that accrues 1/52 of (weekly hours × výměra) per worked
  week (§ 213 odst. 4), i.e. 3.076923 h / 3.846154 h per week, with carry-over of
  unused leave (§ 218). ASSUMPTION (human-verify): the plans are calibrated for
  the standard full-time 40 h/týden; for other weekly hours an admin must scale
  ``added_value`` pro rata, since Odoo accrual cannot read the contract's weekly
  hours. Plans are generic (no time_off_type_id) so an admin assigns one when
  creating an employee allocation. A demo start-of-year allocation (20 days =
  4 týdny = 160 h) is added to the demo holiday type.

18.0.1.2.0 (2026-07-05)
=======================

* Employer social-insurance discount (sleva na pojistném na sociální pojištění,
  §7a–§7f zák. 589/1992 Sb., in force since 1.2.2023). A new
  ``l10n_cz_social_discount_category`` field (none / over55 / parent_under10 /
  carer / student / retraining / disabled / under21, mapped to the § 7a odst. 1
  reason letters a–g) drives a new ``SOCIAL_DISCOUNT`` salary rule: for an
  eligible employee with a shorter working time of 8–30 h/week (employees under
  21 are exempt from the hours band) whose monthly assessment base is within
  1.5× the average wage, the rule books −5 % of that base as an employer saving.
  It sits in its own ``SOCIAL_DISCOUNT`` category so the gross SOCIALER/
  SOCIALERTOT premium is unchanged while ``EMPLOYERCOST`` is reduced; full-time
  employees with no category are unaffected. New dated parameters:
  ``l10n_cz_social_disc_rate`` (5 %), ``l10n_cz_social_disc_base_mult`` (1.5),
  ``l10n_cz_social_disc_hours_min`` (8), ``l10n_cz_social_disc_hours_max`` (30),
  ``l10n_cz_social_disc_hours_month_max`` (138).

18.0.1.1.0 (2026-07-05)
=======================

* Annual tax reconciliation (roční zúčtování záloh na daň z příjmů ze závislé
  činnosti, §38ch/§38ča ZDP). A new ``hr.payroll.cz.annual.tax.recon`` record per
  (employee, year) aggregates the year's done payslips (Σ tax base, Σ withheld
  advance, Σ credit, Σ child benefit / bonus) and computes the annual tax base
  (Σ gross minus the §15 non-taxable parts, rounded down to whole 100 Kč), the
  annual tax (15 % / 23 % above 36× průměrná mzda: 1 676 052 for 2025, 1 762 812
  for 2026), the §35ba credits (sleva na poplatníka 30 840 in full, manžel/ka,
  ZTP/P, invalidita) and the §35c child benefit / annual daňový bonus, then the
  přeplatek (refund) and the doplatek na daňovém bonusu. The settlement is posted
  onto a payslip (usually March) via the new input-driven ANNUAL_TAX_SETTLEMENT
  rule (ALW, lifts net pay); standard monthly payslips are unchanged.

18.0.1.0.4 (2026-07-05)
=======================

* Absence → payroll integration and a real average-earnings mechanism. CZ
  absences (holiday / sickness / OČR / unpaid / paid-obstacle) are recorded as
  leaves mapped to stable payroll codes (via ``l10n_cz_payroll_code`` on the
  leave type and a ``_compute_leave_days`` override), so every absence prorates
  BASIC down. Holiday and paid-obstacle time is compensated at the průměrný
  výdělek (§351–362 zákoníku práce), computed from the previous calendar quarter
  and floored at the minimum-wage hourly rate (manual field kept as an
  override), into the insurable + taxable GROSS. Sickness compensation is now
  driven from the sickness leave (SICK_HOURS input kept as a fallback). Unpaid
  leave triggers the health minimum-base top-up. Existing standard / dohody /
  garnishment / sickness-input behaviour and a full worked month are unchanged.

18.0.1.0.3 (2026-07-05)
=======================

* P3 payroll features: worked-days proration of the basic wage (BASIC prorated
  by worked/scheduled time); wage garnishment (exekuční srážky) with the 2026
  nezabavitelná částka and the priority/non-priority thirds split; sickness
  compensation (náhrada mzdy) for the first 14 days with the redukční hranice.
  The garnishment and sickness rules are input-driven, so existing standard /
  dohody payslips are unchanged.

18.0.1.0.2 (2026-07-05)
=======================

* Fixed the NET salary rule missing its ``code`` (the net line was created
  without a code, so it could not be read back). Found via runtime testing.
* Removed the ``country_id`` field from the salary-rule categories: the payroll
  engine's ``hr.salary.rule.category`` has no such field. Found via runtime
  testing.

18.0.1.0.1 (2026-07-04)
=======================

* Agreements (dohody): DPP and DPČ insurance thresholds and taxation. Below the
  rozhodný příjem (notified DPP 25 % of the average wage; non-notified DPP / DPČ
  the general threshold) no social or health insurance is charged and, without a
  signed taxpayer declaration, the income is taxed by the 15 % final withholding
  tax (srážková daň) instead of the advance. Standard employment is unchanged.

18.0.1.0.0 (2026-07-04)
=======================

* Initial release: Czech monthly payroll for standard employment on the
  ``payroll`` engine.
* Social insurance (employee 7.1 % / employer 24.8 %) with the 48× annual
  assessment-base cap tracked year-to-date.
* Health insurance (4.5 % / 9 %) with the minimum-base top-up and the
  state-insured skip.
* Income-tax advance (15 % / 23 %) on the gross tax base, with the monthly
  23 % threshold and the round-up-to-100 base.
* Tax credits (sleva na poplatníka, ZTP/P, invalidita) and the child tax
  benefit / daňový bonus by tier.
* Meal allowance (stravenkový paušál) tax-exempt limit.
* All statutory rates and thresholds parameterised as dated values for 2025
  and 2026, via a lightweight ``hr.rule.parameter`` mechanism.
