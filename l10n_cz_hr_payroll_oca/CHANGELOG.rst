=========
Changelog
=========

[Unreleased]
------------

- **19.0.1.31.1 (2026-12-28):** answers ``_cssk_payslip_line_direction`` for
  ``l10n_cssk_payroll_declaration_base`` 19.0.1.9.0. A refund's copied lines
  are positive, so the payroll declarations count them back. On 18.0 as 18.0.1.25.1 (18.0 ``79d38171f``).

- **19.0.1.31.0 (2026-12-28):** 2027 values of the tax-exempt meal
  allowance (134,40 Kč = 70 % of the upper stravné bound 192 Kč, vyhláška
  č. 301/2026 Sb.) and of the garnishment parameters (5 500 / 8 620,32 /
  2 300 Kč, 90 %, limit 32 840,64 Kč, nařízení vlády č. 297/2026 Sb.). The
  fallback garnishment rule (no order in the register) reads the amounts as
  at 1 January of the year the wage is paid, the month after the period on
  this engine, so a December 2026 wage takes the 2027 figures; it rounds the
  remainder down to a sum divisible by three before comparing it with the
  limit, and floors the seized amount to whole crowns. Hand-entered 2027
  values of these six parameters are adopted by a pre-migration.

- **19.0.1.30.0 (2026-12-28):** the *Bonus* input's field is labelled *Quarters
  Covered (CZ)*. With the Slovak payroll installed beside this one, both
  fields were *Quarters Covered* and Odoo warned at every start that two
  fields of ``hr.payslip.input`` share a label. The Slovak and Czech
  translations are unchanged. On 18.0 as 18.0.1.25.0 (18.0 ``2ddd01bb5``).

- **19.0.1.29.0 (2026-12-28):** a refunded payslip no longer counts twice.
  The OCA engine refunds a payslip by confirming a copy of it marked as a
  credit note, with the same positive lines and worked days, and keeps the
  original confirmed. The average earnings, the year's maximum assessment
  base for social insurance and the annual tax reconciliation added that copy
  to the original instead of taking it back: a refunded month counted twice
  in the average, used up the maximum base twice, so a later month could pay
  too little social insurance or none, and entered the reconciliation twice.
  They now count a refund negative, through ``_l10n_cz_refund_sign``. The
  Enterprise payroll stores a refund negative and was not affected. Payslips
  already confirmed are not recomputed: check those computed after a refund
  in the same year. On 18.0 as 18.0.1.24.0 (18.0 ``6c7877a68``).

- **19.0.1.28.0 (2026-12-22):** the dated rule parameters
  (``hr.rule.parameter``) come from the new module
  ``l10n_cssk_hr_rule_parameter_oca``, which this one now depends on and
  extends. With the Slovak OCA payroll installed beside this one, the module
  loaded last replaced the other's definition of the model whole, so the Czech
  refusal of last year's annual figures from 2027 was lost. The views, the
  menu and the access rules move there too; an update installs the new module
  and keeps the parameters, their values and the columns. The Czech guard is
  now ``_check_parameter_value``. On 18.0 as 18.0.1.23.0
  (18.0 ``dcfd0667c``).

- **19.0.1.27.0 (2026-12-21):** a bonus for a period longer than a calendar
  quarter counts by its shares in the average earnings (§ 358 zákoníku práce).
  The *Bonus* input has *Quarters Covered* (``l10n_cz_bonus_quarters``, 1 by
  default): each quarter from the one of payment counts one share, weighed by
  the hours worked out of the working-time fund, at most whole. It used to
  count whole in the quarter of payment. Payslips already confirmed keep 1. A
  refund takes its shares back. Pay and deductions do not change. Update the
  base modules of both countries together with this one (``-u
  l10n_sk_hr_payroll_base,l10n_cz_hr_payroll_base``). On 18.0 as 18.0.1.22.0
  (18.0 ``a23fe316d``).

- **19.0.1.26.0 (2026-12-20):** a one-off taxable bonus (odměna, prémie). The new payslip input
  *Bonus* (code ``BONUS``) becomes a payslip line of its own, rule ``BONUS``, inside gross pay: both
  insurances, the tax, the child tax bonus and net pay follow it. Absences do not reduce it. It
  counts in the average earnings of the next quarter (§ 353 odst. 1 zákoníku práce) and in the wage
  compared with the minimum wage (§ 111 odst. 1). It is posted with the gross wage. An upgrade adds
  the input and the rule; a database where a rule or an input with the code ``BONUS`` was made by
  hand must drop its own, or the bonus is paid twice. Not handled: a bonus for a period longer than
  a quarter (§ 358) counts whole in the quarter it is paid in.

- **19.0.1.25.0 (2026-12-19):** a health minimum-base top-up paid through another employer. An employee with more than one employer pays the top-up through the employer they choose (§ 3 odst. 10 zákona č. 592/1992 Sb.). The new field *Health minimum base topped up at another employer*, next to *State-insured person*, says the employee chose another one; the payslip then adds no top-up. It skips the whole top-up, including one this employer would owe for an obstacle on its own side.

- **19.0.1.24.0 (2026-12-10):** the statutory figures of **2023 and 2024**, so a payroll history
  from 2023 can be computed: every one of the Czech rule parameters is dated 1. 1. 2023 and 1. 1.
  2024 (the social discount also 1. 2. 2023), each with its source in a comment and in
  ``docs/cz_payroll_legal.md`` section 11. Until now 50 of them started in 2025 and every 2023 or
  2024 payslip stopped with "No rule parameter". What the years differ in is carried by the values:
  the employee's social premium 6.5 % in 2023 (no nemocenské pojistné until zák. č. 349/2023 Sb.),
  the 23 % band at 4x the average wage a month in 2023 and 3x from 2024, a DPP insured only above 10
  000 Kč and withheld up to it, no social discount in January 2023 (zák. č. 216/2022 Sb. from
  February), the garnishment share of two thirds with no energy flat; the garnishment parameters
  also get the 2025 values they lacked. The input-driven garnishment rounds the protected amount to
  six places before rounding it up, so that two thirds cannot tip a crown (2025, five dependants: 29
  310 Kč, not 29 311). The annual reconciliation caps penzijní spoření and životní pojištění at 24
  000 Kč each for 2023 (§ 15 odst. 5 and 6 ZDP as worded then) and at 48 000 Kč together from 2024.
  Not modelled for those years: the student relief of 2023 and the školkovné.

- **19.0.1.23.1 (2026-11-22):** the employee form offers the salary structures shipped here. OCA
  payroll limits the *Salary Structure* field to the structures of the
  employee's own company, and the shipped ones belong to no company, so
  none could be picked and typing a name created an empty structure.
  Found by opening the form in a browser.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- Port the 2027 values, ``l10n_cz_garnish_parameter()`` and the fallback
  rule change to 18.0 (``hr.contract`` engine; the rule reads
  ``payslip.rule_parameter`` there too). Owed since 2026-12-28.

Owed to the 18.0 branch: 19.0.1.26.0 (2026-12-20: the ``BONUS`` input and rule, and
the bonus in the average earnings).
DISCHARGED 2026-12-20 by e44320164 on 18.0 (18.0.1.21.0) — do not port this again.

Owed to the 18.0 branch: 19.0.1.23.0 (2026-11-21: the public holiday inside
a sickness, the meal allowance above its exempt limit) and all the
corrections of 19.0.1.22.0 (2026-11-21), the
rounding, the tax base and the annual reconciliation included, and for the
engine seam:
worked days cut at the contract end, the public holiday inside a leave
(``_l10n_cz_leave_pieces``), the meal days, BASIC in hellers, summed inputs
and the reliefs of the month's first day. On 18.0 the contract is
``hr.contract``, so the relief reads the contract in force on the first day.

DISCHARGED 2026-11-09 by af36f8dc on 18.0 (merged as 078362f2), with the
rest of 19.0's Czech payroll since August — do not port this again.

Owed to the 18.0 branch, which carries this module with NONE of the
following (checked 2026-11-08: no 2027 value and no
``l10n_cz_wh_tax_dependent`` in its rule parameters). Without them an
18.0 payroll for January 2027 runs on the 2026 figures and still withholds
tax on small agreements:

- 1e30418b: no withholding tax from January 2027
  (``l10n_cz_wh_tax_dependent``).
- f239ad96: ``PAR6BASE``, the separate base of § 6 odst. 4 from 2027, and
  the 2027 DPP amount and rozhodný příjem.
- 4ff8086b: the other 2027 figures; small-scale employment withheld up to
  2026; the limits on TAXBASE; no negative withholding.

On 18.0 the salary-rule localdict names the contract ``contract`` on both
engines (19.0 Enterprise: ``version``).

DISCHARGED 2026-11-10 by 713e20d6 on 18.0 (merged as bdd84c1d) — do not
port this again.

Owed to the 18.0 branch: the child tax benefit month by month
(19.0.1.20.0, 2026-11-09). 18.0 keeps the
children's counts on ``hr.contract``; the month helpers go on the contract,
and the reconciliation reads the contract in force on each month's first day
instead of ``_get_version``.

[19.0.1.23.0] — 2026-11-21
--------------------------

Fixed
~~~~~

- **A public holiday inside a sickness or a quarantine is a day of the
  sickness.** § 192 odst. 1 of the Labour Code gives the employer's
  compensation "za dny, které jsou pro zaměstnance pracovními dny, a za
  svátky, za které jinak přísluší zaměstnanci náhrada mzdy nebo se mu plat
  nebo mzda nekrátí". The holiday was paid as wage and left out of the
  compensated hours. Wage 50 000, sickness 1 to 9 January 2026: the wage was
  36 363.64 (128 of 176 hours) with 48 hours compensated; it is 34 090.91
  (120 hours) with 56 hours compensated. After the first 14 calendar days
  the holiday earns neither. Dovolená keeps the holiday out of the leave
  (§ 219 odst. 2) as before, and nothing changes for unpaid leave, family
  care and maternity, parental or paternity leave, which no provision
  settles this way.
- **A meal allowance in money above the exempt limit is paid, taxed and
  insured.** § 6 odst. 9 písm. b) of the Income Tax Act exempts the
  allowance up to 70 % of the upper meal limit for a shift (129.50 Kč in
  2026). The rule paid ``min(allowance, limit)``, so the part above the limit
  was not paid at all. The ``MEAL`` line stays the exempt part; the new line
  ``MEALTAXABLE`` (*Meal Allowance above the Exempt Limit*) carries the rest.
  It is taxable income, so it is added to ``TAXBASE``, and income that is
  not exempt from the tax is in both assessment bases (§ 5 odst. 1 zák.
  589/1992 Sb., § 3 odst. 1 zák. 592/1992 Sb.): it is added to the social
  base, with the count towards the annual maximum and the 5 % discount, to
  the health base and to the income tested against the insurance limit of a
  DPP or DPČ. It is no wage: it stays outside ``GROSS`` and is paid out at
  net pay like the exempt part. Neither part is rounded, the statute gives
  no rounding. 150 Kč a shift, 21 shifts, wage 50 000: 3 150 paid (was
  2 719.50), 430.50 above the limit, social base 50 431, health premium on
  50 430.50, advance on 50 500, net pay 42 294. The net wage a garnishment
  is computed from does not include the allowance, and is lowered by the
  tax and insurance on the part above the limit.

[19.0.1.22.0] — 2026-11-21
--------------------------

Fixed
~~~~~

- **The employee's social insurance premium is rounded up to whole crowns**
  (§ 7 odst. 3 zák. 589/1992 Sb.: "Pojistné se zaokrouhluje na celé koruny
  směrem nahoru"). A gross of 51 263 withheld 3 639.67 and the hellers reached
  the net pay, while the monthly return reported 3 640. The ``SOCIALEE`` line
  now carries the premium itself; the assessment base is the amount of the
  ``SOCIALER`` line.
- **The social assessment base is rounded up to whole crowns** (§ 5d: a gross
  of 30 000.40 is insured on 30 001), on the payslip, in the count towards
  the annual maximum and in the employer's 5 % discount line, whose 1.5×
  average-wage limit is rounded up as well (§ 7a odst. 3 písm. a)).
- **The income tax advance is rounded up to whole crowns** (§ 38h odst. 3
  ZDP). It showed above the 23 % threshold: 150 000 in 2026 gave 22 747.92,
  now 22 748.
- **An advance base up to 100 Kč is rounded up to whole crowns**, not to
  100 Kč (§ 38h odst. 1 ZDP).
- **The annual tax of the reconciliation is rounded up to whole crowns**
  (§ 146 odst. 1 daňového řádu): a base of 2 000 000 in 2026 gave 318 975.04,
  now 318 976.
- **Sickness compensation is not taxed.** The employer's compensation for
  the first 14 days of an incapacity is exempt from income tax up to the
  statutory minimum (§ 6 odst. 9 písm. p) of the Income Tax Act), and the
  payslip pays exactly that minimum (§ 192 odst. 2 of the Labour Code).
  19.0.1.13.0 had added it to the tax base; that change is taken back. Wage
  40 000 with 5 400 of compensation was charged an advance of 4 240 instead
  of 3 430. It is out of the tax base again, so out of the advance
  (§ 38h odst. 1), of the income test of the monthly child bonus (§ 35d
  odst. 4) and of the income of the annual tax reconciliation. Payslips
  confirmed in between keep the tax they were computed with; recompute them
  before confirming, or correct the confirmed ones. The limits that decide
  between the withholding tax and the advance (§ 6 odst. 4) still count it:
  that paragraph names no exception for exempt income. Insurance is
  unchanged: the compensation was and stays outside both bases.
- **Annual tax reconciliation: monthly child bonuses already paid are set
  off against the result** (§ 35d odst. 7; rows 28 to 32 of the form
  *Výpočet daně a daňového zvýhodnění*). The tax overpayment and the bonus
  difference were each floored at zero, so bonuses paid in months of low
  income were never taken back when the year's tax covered the whole child
  benefit. One child, six months at 15 000 and six at 60 000: the
  reconciliation paid 9 522, the Act gives 1 920. With a year's income under
  six minimum wages the monthly bonuses paid are kept (§ 35d odst. 6), an
  annual bonus under 100 Kč is not claimable (§ 35c odst. 3), the sum is paid
  only above 50 Kč and a negative sum is not collected (§ 35d odst. 8), as
  before. *Overpayment* and *Bonus top-up* now show what is left of each
  after the set-off.
- **Annual tax reconciliation: payslips taxed by the withholding tax stay
  out.** Their income is a separate tax base (§ 6 odst. 4), yet it was added
  to the annual base while the tax withheld was not counted, so it was taxed
  twice. Three months at 4 000 withheld, then nine at 40 000: refund 5 910
  instead of 7 710.
- **A negative tax base gave a positive tax line.**
  A correction month whose gross is negative left the advance rule with a
  negative base, and with sick pay beside it the § 6 odst. 4 limit can send
  such a payslip to the advance: the line then came out positive, a refund
  of tax the payslip may not make. The advance is 0 for a base that is not
  positive, as the withholding tax already was.

Each of the following gave a different payslip than the Enterprise engine on
the same input; the parity scenarios of ``l10n_cz_hr_payroll_parity`` now hold
both engines to one figure.

- **A leaver was paid the whole month.** The worked days ran to the end of
  the period whatever the contract end: a salary of 50 000 ending on
  15 January 2026 paid 50 000.00. They now end with the contract, 88 of 176
  hours, 25 000.00. The same cut applies to a contract version replaced
  inside the month.
- **A leave that touches a public holiday of the working calendar.** A
  leave beginning on the holiday was filed whole as the holiday: dovolená,
  sickness or unpaid leave of 1-9 January 2026 paid the full wage, with no
  leave, no náhrada and no sick pay. A leave beginning before the holiday
  counted the holiday as leave: dovolená over Easter 2026 was 64 hours
  instead of 48. Each piece of time off now goes to the leave that covers
  it, and a public holiday is the holiday whatever lies over it: it is not
  counted into dovolená (§ 219 odst. 2 ZP) and a monthly wage is not reduced
  for it (§ 115 odst. 3 ZP). Dovolená of 1-9 January: 36 363.64 + 14 400.00
  at an average of 300.
- **The meal allowance was paid for every scheduled day**, days of leave,
  sickness and public holidays included. It is paid per shift worked
  (§ 6 odst. 9 písm. b) ZDP): 129 Kč with two days of leave in June 2026 is
  2 580.00, not 2 838.00.
- **The basic wage reached the bases unrounded.** 30 000 with three days of
  leave showed a gross of 30 000.00 and computed the health premium and the
  tax from a fraction of a heller more: 1 351 and 4 515 instead of 1 350 and
  4 500. ``BASIC`` is now in hellers.
- **Several inputs of one code were not added up.** Two deductions of 500
  and 300 deducted 300. ``DEDUCTION``, ``REIMBURSEMENT``, ``ATTACH_SALARY``,
  ``ASSIG_SALARY`` and ``CHILD_SUPPORT`` now sum their input lines.
- **The disability and ZTP/P reliefs follow the first day of the month**
  (§ 35ba odst. 3 ZDP: "na jehož počátku"). A disability entered on a
  contract version dated 15 March counted in March on a payslip computed on
  that version; it now counts from April, and one that ends inside a month
  still counts for that month.

Added
~~~~~

- **Annual tax reconciliation: *Declaration made after the year (§ 38k
  odst. 7)*.** When the employee makes the taxpayer declaration for the year
  afterwards, by 15 February, tick it: the income taxed by the withholding
  tax then enters the reconciliation and the tax withheld counts with the
  advances.

[19.0.1.20.1] — 2026-11-10
--------------------------

Fixed
~~~~~

- **Updating the module failed with approved leave, and reset company
  settings.** Reloading the starter leave types rewrote their
  ``request_unit``, which recomputed approved absences and failed the
  native leave state check, and overwrote each company's own choices. The
  starter leave types are now installation defaults (``noupdate``); the
  accrual plans stay updatable. The same defect as cssk-public#40 in the
  Slovak engines.

[19.0.1.20.0] — 2026-11-09
--------------------------

Fixed
~~~~~

- **The child tax benefit is counted month by month.** The annual tax
  reconciliation multiplied today's child counts by twelve, so a child born
  in September was reconciled as twelve months instead of four, and a child
  who left the household in the spring as the whole year. It now adds up
  each month: the employee's child records, or else the counts of the
  version in force on the month's first day. The payslip reads the same
  month's children.
- **A ZTP/P child is doubled at its own order's amount**, not at the first
  child's (§ 35c odst. 7 ZDP), when the children are recorded.
- **The monthly child bonus is paid only from 50 Kč** (§ 35d odst. 4 ZDP);
  a smaller one is left to the annual reconciliation.

Added
~~~~~

- The children list on the employee's *Payroll* tab.

[19.0.1.19.0] — 2026-11-09
--------------------------

Fixed
~~~~~

- a payslip using the meal limit or a garnishment amount refuses last year's figure from 2027; a payslip without a meal allowance no longer reads the limit.

[19.0.1.18.0] — 2026-11-09
--------------------------

Fixed
~~~~~

- the insurance limit of a DPP or DPČ counts all of the person's agreements of that kind in the month; confirming is refused while a payslip is on the wrong side of it.

[19.0.1.17.0] — 2026-11-09
--------------------------

Added
~~~~~

- the working pensioner discount, 6.5 % of the assessment base rounded up (rule ``SOCIAL_PENSIONER``).

[19.0.1.16.1] — 2026-11-09
--------------------------

Fixed
~~~~~

- From 2027 the separate base of § 6 odst. 4 and its advance are rounded up to
  whole crowns (§ 6 odst. 18). They were rounded up to 100 Kč, which withheld
  up to about 15 Kč too much.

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

19.0.1.11.0 (2026-08-07)
========================

* Completed the Czech absence set against the Slovak one: study leave, paid
  and unpaid (§ 232 zvyšování kvalifikace), and karanténa. Both had gone into
  the Slovak module first, leaving the two countries out of step on absences
  that exist in both labour codes — the same gap as dárcovství krve a day
  earlier. § 232 ships both variants because paid study leave depends on the
  employer having agreed to the qualification increase; karanténa carries the
  ``CZSICK`` code because the money is identical to a nemoc.

19.0.1.10.0 (2026-08-07)
========================

* Added the **překážky z důvodu obecného zájmu**: dárcovství krve (§ 203),
  výkon veřejné funkce (§ 201) and jiné úkony v obecném zájmu (§ 202). All are
  paid at průměrný výdělek, so they carry the ``CZOBSTACLE`` code and need no
  money rule.
* Dárcovství krve in particular closes an asymmetry introduced a day earlier,
  when the Slovak § 138 counterpart was added and the Czech one was not.
* Vojenské cvičení (§ 204) is deliberately absent — who pays and who
  reimburses is question 7 in the practitioner document.

19.0.1.9.1 (2026-08-07)
=======================

* ``_l10n_cz_probable_hourly`` now falls back to the employee's own calendar
  when the version has none, as the Enterprise engine has always done. Without
  it the method returned 0.0, which floors to the minimum wage and pays every
  náhrada at that. Found by the engine-seam audit.

19.0.1.9.0 (2026-08-06)
=======================

* **Mateřská, rodičovská and otcovská can now be recorded.** They had no leave
  type, so there was no way to put one on a payslip. Three new types with
  their own payroll codes (``CZMATERSKA`` / ``CZRODICOVSKA`` / ``CZOTCOVSKA``).
  The employer pays NOTHING — PPM, rodičovský příspěvek and otcovská are dávky
  of ČSSZ — so they behave like OČR: BASIC prorates down, no náhrada.
* Kept apart from the OČR code because the ČSSZ filings and the ELDP vyloučené
  doby have to tell them apart.

19.0.1.8.0 (2026-08-06)
=======================

* **Employer-side obstacles are no longer all paid at the full průměrný
  výdělek.** §§ 207-209 had no leave type of their own, so a prostoj had to be
  booked as the § 199 paid obstacle — which pays 100 % — overpaying it by a
  fifth, and a short-time month by two fifths. Each reason now has its own
  leave type, worked-day code and dated percentage:

    - ``CZPROSTOJ`` § 207 a) prostoj — nejméně 80 %
    - ``CZPOVETRNOST`` § 207 b) nepříznivé povětrnostní vlivy / živelní
      událost — nejméně 60 %
    - ``CZJINEPREKAZKY`` § 208 jiné překážky — 100 %
    - ``CZCASTECNA`` § 209 částečná nezaměstnanost — nejméně 60 %

  The percentages are statutory MINIMA that a collective agreement or an
  internal rule may raise, so they are dated ``hr.rule.parameter`` records
  rather than literals in a rule body. One new rule ``PREKAZKANAHRADA`` sums
  them; it is insurable and taxable and rolls into GROSS. The § 199 obstacle is
  unchanged and still paid in full.
* The four codes join ``CZ_ABSENCE_CODES``, so they prorate BASIC down and are
  excluded from the průměrný-výdělek denominator like every other absence.

19.0.1.7.0 (2026-08-05)
=======================

* The §15 odst. 1 gift-deduction ceiling moved from a ``0.30`` literal in
  Python to the ``l10n_cz_gift_max_pct`` rule parameter. The statutory 15 % has
  been temporarily doubled to 30 % since 2020 and the extension keeps being
  rolled forward, so it is exactly the kind of figure that must be data.

19.0.1.6.0 (2026-08-05)
=======================

* **The one genuinely annual paid obstacle now accrues.** Doprovod zdravotně
  postiženého dítěte do zařízení (6 pracovních dnů/rok, NV 590/2006) gets its
  own leave type and accrual plan, so the cap is granted on 1 January and
  enforced at booking — the CZ counterpart of the SK §141 ZŤP allowance.
* **Everything else deliberately stays plan-less, and now says so.** Both OČR
  limits are a podpůrčí doba PER CASE (9/16 kalendářních dnů, § 39; 90 dnů,
  § 41a), and doprovod k lékaři is max 1 den PER TRIP. A yearly accrual would
  cap the second case of the year at zero, so those types are allocated per
  case instead; the file header now records the reasoning.

19.0.1.5.0 (2026-07-27)
=======================

* **Wage garnishment now delegates to the garnishment register.** When
  ``l10n_cssk_hr_payroll_garnishment_base`` is installed, the ``GARNISHMENT``
  rule applies the full § 279/§ 280 o. s. ř. waterfall across every execution
  order on file for the employee — maintenance first out of the second third
  (pro rata by current maintenance, disregarding arrears), everything else
  strictly by pořadí with pro-rata satisfaction at equal rank, and the fully
  seizable part above the limit joining the second third only as far as the
  priority claims need it. The single-claim, input-driven computation remains
  as a fallback for databases that have not adopted the register.
* Precedence: the register is used only for employees who actually have an
  order on file. Installing ``l10n_cssk_hr_payroll_garnishment_base`` does not
  disable the input-driven path for everyone else, so a site can migrate
  employee by employee. Where an employee has both, the register wins and the
  payslip inputs are ignored.

19.0.1.4.3 (2026-07-07)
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

19.0.1.4.2 (2026-07-07)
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

19.0.1.4.1 (2026-07-07)
=======================

* Made the leave accrual-plan ``name`` translatable. Core Odoo defines
  ``hr.leave.accrual.plan.name`` as a non-translatable ``Char``; a small model
  inherit (``models/hr_leave_accrual_plan.py``) redefines it with
  ``translate=True`` so the statutory dovolená plans ship an English source term
  and a Czech (cs) translation, like every other user-facing name. Normalized
  the four plan names to clean English (e.g. ``Statutory annual leave — 4 weeks
  (160 h/year)``, ``Annual leave — 4 weeks, full entitlement on 1 Jan (160 h)``)
  and added their Czech translations in ``i18n/cs.po``.

19.0.1.4.0 (2026-07-07)
=======================

* Country-scoped the payroll and time-off configuration, like the accounting
  localization: ``hr.payroll.structure`` gains a ``country_id`` (and its
  ``company_id`` is relaxed to optional so a structure can be country-global);
  the shipped salary structure is set to country CZ with no company, and every
  CZ leave type carries country CZ (company left empty). Global record rules
  now filter the salary-structure list, the time-off configuration and the
  ``struct_id`` selection to the country of the user's active company, so a CZ
  company only sees CZ (and country-global) config. Accrual plans have no
  ``country_id`` in core and are scoped indirectly through their
  (country-scoped) leave type.

19.0.1.3.2 (2026-07-06)
=======================

* English source strings + Czech translation: all user-facing source strings
  (field labels, help tooltips, selection options, salary rules / categories,
  rule parameters, leave and accrual-plan record names) rewritten to clean
  English with no mixed-language content; shipped ``i18n/<module>.pot`` and a
  complete Czech ``i18n/cs.po``.

19.0.1.3.1 (2026-07-06)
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

19.0.1.3.0 (2026-07-06)
=======================

* Statutory Czech annual-leave (dovolená) accrual plans, attached to the
  CZ holiday time-off type. Two ``hr.leave.accrual.plan`` records model the
  hours-based entitlement in force since 1.1.2021 (zákoník práce § 212–§ 213):
  ``accrual_plan_cz_holiday_4w`` (minimum výměra 4 týdny = 160 h/rok) and
  ``accrual_plan_cz_holiday_5w`` (5 týdnů = 200 h/rok). Each carries one weekly,
  worked-time-based level that accrues 1/52 of (weekly hours × výměra) per worked
  week (§ 213 odst. 4), i.e. 3.076923 h / 3.846154 h per week, with year-start
  carry-over of unused leave (§ 218). ASSUMPTION (human-verify): the plans are
  calibrated for the standard full-time 40 h/týden; for other weekly hours an
  admin must scale ``added_value`` pro rata, since Odoo accrual cannot read the
  contract's weekly hours. Plans are generic (no time_off_type_id) so an admin
  assigns one when creating an employee allocation. A demo start-of-year
  allocation (20 days = 4 týdny = 160 h) is added to the demo holiday type.

19.0.1.2.0 (2026-07-05)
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

19.0.1.1.0 (2026-07-05)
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

19.0.1.0.0 (2026-07-05)
=======================

* Initial port to Odoo 19.0. Functionally identical to 18.0.1.0.4; the only
  changes are the ones required by the payroll engine's move from
  ``hr.contract`` to ``hr.version``: the Czech payroll fields now live on
  ``hr.version`` (added to ``_get_whitelist_fields_from_template``), the
  employee mirrors relate via ``version_id`` (inherited), and the form view
  extends the ``hr.version`` contract-template form. Salary-rule Python, the
  dated ``hr.rule.parameter`` mechanism and the absence/leave integration are
  unchanged.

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
