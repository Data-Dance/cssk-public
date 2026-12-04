---
title: Slovak Payroll
summary: The Slovak payroll family in one place — the monthly payslip for a pracovný pomer and the three dohody on either Odoo Enterprise Payroll or the OCA payroll app, with dated statutory rates, leave, the annual tax reconciliation and posting to the general ledger.
verified: 19.0.1.7.1
---

## What it is for {#purpose}

Slovak payroll is delivered as a family of modules. This page describes the
family as a whole; the individual add-ons have short pages that point back
here.

| Module | What it does |
|---|---|
| [module:l10n_sk_hr_payroll_base](module:l10n_sk_hr_payroll_base) (this module) | The four employment forms and one table saying which contributions and entitlements apply to each. Engine-neutral, no screens of its own. |
| [module:l10n_sk_hr_payroll_ee](module:l10n_sk_hr_payroll_ee) | The Slovak payslip on **Odoo Enterprise Payroll**, as an overlay on Odoo's own `l10n_sk_hr_payroll`. |
| [module:l10n_sk_hr_payroll_oca](module:l10n_sk_hr_payroll_oca) | The same payslip on the **OCA payroll app** (`payroll`), for Odoo Community. |
| [module:l10n_sk_hr_payroll_account_ee](module:l10n_sk_hr_payroll_account_ee), [module:l10n_sk_hr_payroll_account_oca](module:l10n_sk_hr_payroll_account_oca) | Posting payslips to the Slovak chart of accounts, one per engine. |
| [module:l10n_sk_hr_payroll_surcharges](module:l10n_sk_hr_payroll_surcharges) | Wage surcharges (*mzdové zvýhodnenia*) and the minimum wage claims of the six *stupne náročnosti*. |
| The statutory reports | See [Reports to the authorities](#declarations). |

The base module itself holds the employment forms and the applicability
table. It installs automatically as a dependency of the engine modules, and
you meet it only through them.

## Choosing an engine {#engines}

Both engines compute the same payslip from the same statutory figures, and the
development tests run identical cases through both and compare the results.
The choice is about which payroll application you run, not about the Slovak
rules.

| | Enterprise (`_ee`) | OCA (`_oca`) |
|---|---|---|
| Payroll app | Odoo Enterprise *Payroll* (`hr_payroll`) with Odoo's Slovak localization `l10n_sk_hr_payroll` | OCA `payroll`, works on Community |
| How it is built | Overlay: Odoo's Slovak structure is kept, its rules are corrected in place and missing rules are added | A complete Slovak salary structure of its own |
| Employment form chosen by | the **structure type** (one per form, all over one structure) | the **salary structure** (one per form, sharing one rule set) |
| Slovak fields shown on | the employee form, *Payroll* tab, group **Slovak Payroll (Data Dance)** | the employee form, *Payroll* tab, and the contract template form: groups **Slovak Payroll**, **Meal Allowance (Slovakia)**, **Agreement (Slovakia)**, **Garnishment (Slovakia)** |
| Absences reach the payslip through | work entry types (*DOVOLENKA*, *PN*, *OCR*, …) | the **Slovak Payroll Code** on the time-off type |
| Income tax on the payslip | two lines (19 % band and the higher bands) plus an *NČZD* line | one line, *Income Tax (advance)* |
| Statutory rates visible at | *Payroll → Configuration → Salary → Rule Parameters* | *Payroll → Configuration → Rule Parameters* (payroll managers) |
| Installs | automatically, when `l10n_sk_hr_payroll` is installed | on purpose |

The Enterprise overlay depends on Odoo's own module and fixes it rather than
replacing it: income tax is computed on the tax base instead of on gross pay,
the health insurance rates are dated, and the non-taxable part, the child tax
bonus, the ZŤP rates, the health minimum-premium top-up, progressive tax bands
and a meal allowance model are added.

## Legal background {#legal}

The figures the payslip uses come from these acts. Paragraph references below
were checked against the consolidated texts in force in October 2026.

- **Employment forms.** A dohoda o vykonaní práce may cover at most 350 hours
  in a calendar year
  ([§ 226 ods. 1 Zákonníka práce](law:sk/2001/311#paragraf-226.odsek-1)), a
  dohoda o pracovnej činnosti at most 10 hours a week
  ([§ 228a ods. 1](law:sk/2001/311#paragraf-228a.odsek-1)), a dohoda o
  brigádnickej práci študentov at most 20 hours a week on average
  ([§ 227 ods. 2](law:sk/2001/311#paragraf-227.odsek-2)).
- **Which funds apply.** Sickness and unemployment insurance cover a
  *zamestnanec* with a regular monthly income
  ([§ 4 ods. 1 zákona o sociálnom poistení](law:sk/2003/461#paragraf-4.odsek-1));
  irregular income is pension-insured only
  ([§ 4 ods. 2](law:sk/2003/461#paragraf-4.odsek-2)). A DoVP or DoPČ holder
  with a starobný, predčasný starobný, invalidný or (at pension age)
  výsluhový dôchodok is pension-insured only as well
  ([§ 4 ods. 1 písm. b)](law:sk/2003/461#paragraf-4.odsek-1.pismeno-b)).
  Unemployment insurance never covers a starobný, predčasný starobný or
  over-70 % invalidný pensioner
  ([§ 19 ods. 3](law:sk/2003/461#paragraf-19.odsek-3)), and after a
  starobný or predčasný starobný dôchodok neither side pays disability
  insurance ([§ 128 ods. 3](law:sk/2003/461#paragraf-128.odsek-3)). The
  short-time work contribution is paid for a pracovný pomer only
  ([§ 128 ods. 1 písm. g)](law:sk/2003/461#paragraf-128.odsek-1.pismeno-g));
  an employer who does not pay it pays unemployment insurance at 1 % instead
  of 0.5 % ([§ 136](law:sk/2003/461#paragraf-136)). A statutory body or its
  member with at least a 50 % share is not a *zamestnanec* for guarantee
  insurance ([§ 4 ods. 4](law:sk/2003/461#paragraf-4.odsek-4)).
- **Social insurance rates** are set in
  [§§ 130–137](law:sk/2003/461#paragraf-130); the assessment base is capped
  at 11 times one twelfth of the general assessment base of the year two
  years earlier, except for accident insurance
  ([§ 138 ods. 10](law:sk/2003/461#paragraf-138.odsek-10)). Each premium is
  rounded down to the cent
  ([§ 129 ods. 2](law:sk/2003/461#paragraf-129.odsek-2)). On an agreement
  designated for it the base is reduced by the
  *odvodová odpočítateľná položka* of 200 € a month, 300 € from 2027
  ([§ 138a](law:sk/2003/461#paragraf-138a)). A DoBPŠ holder and a pensioner
  on a DoVP or DoPČ may designate one agreement a month; from 1 January 2027
  so may a person on maternity, paternity or parental leave
  ([§ 227a](law:sk/2003/461#paragraf-227a)).
- **Health insurance rates** are 5 % for the employee (2.5 % for a person with
  a disability) under
  [§ 12 ods. 1 zákona o zdravotnom poistení](law:sk/2004/580#paragraf-12.odsek-1),
  and 11 % for the employer (5.5 %) under the transitional provisions
  [§ 38ezg ods. 4](law:sk/2004/580#paragraf-38ezg.odsek-4) (2024–2025) and
  [§ 38ezk](law:sk/2004/580#paragraf-38ezk) (2026–2027). The monthly
  *odpočítateľná položka* is 380 €, reduced by twice the income above 380 €
  and nil from 570 €
  ([§ 16 ods. 16 and 17](law:sk/2004/580#paragraf-16.odsek-16)). The
  monthly *minimálny preddavok zamestnanca* is set in
  [§ 16a](law:sk/2004/580#paragraf-16a), the annual *minimálne poistné* in
  [§ 13b](law:sk/2004/580#paragraf-13b).
- **Income tax.** The monthly advance is computed from the taxable wage less
  the employee's insurance and one twelfth of the non-taxable part per
  taxpayer ([§ 35 ods. 1 zákona o dani z príjmov](law:sk/2003/595#paragraf-35.odsek-1));
  the non-taxable part is 21 times the subsistence minimum, reduced above a
  threshold — by a quarter of the tax base up to 2025 and by a third from
  2026 ([§ 11 ods. 2](law:sk/2003/595#paragraf-11.odsek-2)); the bands are in
  [§ 15](law:sk/2003/595#paragraf-15); the child tax bonus is 100 € a month
  for a child under 15 and 50 € from 15 to 18
  ([§ 33 ods. 1](law:sk/2003/595#paragraf-33.odsek-1)), limited to a
  percentage of the tax base ([§ 33 ods. 6](law:sk/2003/595#paragraf-33.odsek-6))
  and reduced for high earners ([§ 33 ods. 11](law:sk/2003/595#paragraf-33.odsek-11)).
  The annual reconciliation is [§ 38](law:sk/2003/595#paragraf-38).
- **Minimum wage.** The hourly minimum wage is 1/174 of the monthly one
  ([§ 2 ods. 2 zákona o minimálnej mzde](law:sk/2007/663#paragraf-2.odsek-2)).
- **Wage replacements and meals.** Average earnings use the previous calendar
  quarter, with probable earnings below 21 days or 168 hours
  ([§ 134 ods. 3 Zákonníka práce](law:sk/2001/311#paragraf-134.odsek-3)) and
  the minimum wage as a floor ([§ 134 ods. 5](law:sk/2001/311#paragraf-134.odsek-5));
  employer-side obstacles are paid at the rates of
  [§ 142](law:sk/2001/311#paragraf-142); the meal contribution follows
  [§ 152 ods. 3 and 4](law:sk/2001/311#paragraf-152.odsek-3); annual leave is
  [§ 103](law:sk/2001/311#paragraf-103).

## Setting it up {#setup}

1. Install the engine module: on Enterprise, [module:l10n_sk_hr_payroll_ee](module:l10n_sk_hr_payroll_ee)
   installs itself together with Odoo's *Slovakia - Payroll*; on Community,
   install [module:l10n_sk_hr_payroll_oca](module:l10n_sk_hr_payroll_oca).
   Add the accounting bridge if payslips should be posted (see
   [Posting to the general ledger](#accounting)).
2. The company must be in Slovakia. The Slovak time-off types are visible only
   to Slovak companies, and on the Enterprise engine so are the Slovak
   employee fields.
3. Choose the **employment form** on each contract by its structure type
   (Enterprise) or salary structure (OCA):

   | Employment form | Enterprise structure type | OCA salary structure |
   |---|---|---|
   | pracovný pomer | *Slovakia: Employee* | *Slovakia: Regular Pay* |
   | dohoda o vykonaní práce (DoVP) | *Slovakia: DoVP (agreement to perform work)* | *Slovakia: DoVP (agreement to perform work)* |
   | dohoda o pracovnej činnosti (DoPČ) | *Slovakia: DoPČ (agreement on work activity)* | *Slovakia: DoPČ (agreement on work activity)* |
   | dohoda o brigádnickej práci študentov (DoBPŠ) | *Slovakia: DoBPŠ (student work agreement)* | *Slovakia: DoBPŠ (student work agreement)* |

   The **Agreement Type** field follows the choice. A contract may not claim a
   different agreement type than its structure (type); Odoo refuses to save it
   and tells you to change the structure instead.
4. Fill in the employee's Slovak data, described below.

## Employee and contract data {#employees}

| Field | What it does |
|---|---|
| Tax Declaration Signed | The employee signed the *vyhlásenie* with this employer: the monthly non-taxable part and the child tax bonus are applied. Only one employer at a time may apply them, and the declaration is given to the employer once ([§ 36 ods. 6](law:sk/2003/595#paragraf-36.odsek-6)): where one person has several employee records in the company (an employment and an agreement, recognised by the same birth number), the box can be ticked on one of them at a time. |
| Children < 15y (tax bonus), Children 15–17y (tax bonus) | Number of children for the child tax bonus. |
| ZŤP / Disabled | Halves the health insurance rates (employee and employer). |
| Claim Health OOP | Claims the health *odpočítateľná položka* for a low earner. Shown only for a pracovný pomer. |
| Agreement Type | Set by the structure (type); see [Setting it up](#setup). |
| Regular monthly income | Shown on agreements. Decides the social insurance funds: without a regular income only old-age and disability insurance are paid. Defaults to *off* for a DoVP and *on* for a DoPČ and DoBPŠ; change it to match the agreement. A DoBPŠ never pays sickness or unemployment insurance, whatever this says. |
| Agreement Hours Warning | Appears when the contract's working calendar exceeds the ceiling for the agreement: 350 hours a year for a DoVP (estimated as weekly hours × 52), 10 hours a week for a DoPČ, 20 for a DoBPŠ. |
| Hourly Wage (SK) | OCA engine only: pays the basic wage as worked hours × this rate instead of the monthly wage. The Enterprise engine uses Odoo's own *Wage Type: Hourly* and *Hourly Wage*. |
| Agreement Wage Warning | Appears when the hourly rate of a dohoda is below the minimum hourly wage in force today ([§ 119 ods. 1](law:sk/2001/311#paragraf-119.odsek-1), extended to dohody by [§ 223 ods. 2](law:sk/2001/311#paragraf-223.odsek-2)). A warning only; the payslip is not topped up. |
| Pension granted (SK) | The dôchodok the worker has been granted, if any. A DoVP/DoPČ holder with any of them pays no sickness or unemployment insurance; a starobný, predčasný starobný or over-70 % invalidný pensioner pays no unemployment insurance on any form; after a starobný, predčasný starobný or (at pension age) výsluhový dôchodok neither side pays disability insurance. Survivors' pensions are not listed: they change nothing. |
| OOP Agreement | Reduces the old-age, disability and reserve fund base by up to 200 € a month (300 € from 2027) on the agreement the worker designated for it. Sickness and unemployment insurance stay on the full base. |
| OOP Ground | *Pensioner or student*, or *Maternity, paternity or parental leave*. The second exists on a DoVP or DoPČ only and has effect from January 2027. |
| OOP Notice Received | The day the worker notified the claim in writing and, on the ground of leave, proved the leave with the confirmation of the employer the leave is taken with. Required on the ground of leave. When filled in, the OOP applies from the start of the agreement if the notice came no later than that day, otherwise from the following month ([§ 227a ods. 3](law:sk/2003/461#paragraf-227a.odsek-3)); left empty on the other ground, it applies while the box is ticked. |
| Leave Ends (OOP) | On the ground of leave: the last day of the leave, which the worker reports at least eight days ahead. The OOP stops with the month of that day ([§ 227a ods. 4](law:sk/2003/461#paragraf-227a.odsek-4)). |
| Health-insurance exempt (štátny poistenec) | On an agreement: no health insurance at all, for a student or pensioner insured by the state. |
| Guarantee-insurance exempt (≥50% statutory owner) | No guarantee insurance for a statutory body with at least a 50 % share. |
| Taxed Together With | Another employee record of the same person in the company, on whose payslip the income tax of this record is computed; see *Several records of one person* below. Empty: the record is taxed on its own. |
| Meal Allowance Type, Meal Days / Month | *None*, *Meal voucher* or *Financial contribution*, and the number of days (0 = the days of the payslip with more than four hours worked). |
| Meal also for a Shift of Four Hours or Less | For an employer who provides the meal on a shorter shift too ([§ 152 ods. 9](law:sk/2001/311#paragraf-152.odsek-9)): a day counts when any work was done on it. Off by default; not used when *Meal Days / Month* is set. |
| Garnishment Dependents | Dependants raising the non-seizable amount of a wage garnishment. |

On the OCA engine the contract additionally carries per-day overrides of the
meal amounts. The Enterprise engine reuses Odoo's own meal voucher amounts for
that purpose.

## How the payslip is computed {#payslip}

In the order the rules run:

1. **Basic wage.** The contract wage, reduced in proportion to the hours of
   absence in the period.
2. **Wage replacements** at average earnings: *Holiday Pay* for leave hours
   (pracovný pomer only), *Paid Work Obstacle Pay* for § 141 obstacles and
   *Employer Work Obstacle Pay (§ 142)* at 100 %, 50 %, 100 % or 60 % for the
   four employer-side reasons. Average hourly earnings are taken from the
   validated payslips of the previous calendar quarter; with fewer than 168
   hours worked there the module uses the contract wage over the period's
   scheduled hours, and never less than the minimum hourly wage.
3. **Wage surcharges and the minimum wage top-up**, when
   [module:l10n_sk_hr_payroll_surcharges](module:l10n_sk_hr_payroll_surcharges)
   is installed.
4. **Gross pay.** Each wage component above is the exact result of its
   formula for the whole period, rounded up to the cent once: the wage paid
   out is rounded upward
   ([§ 130 ods. 1](law:sk/2001/311#paragraf-130.odsek-1)) and the Code has
   no rule for a single component, so none loses a fraction of a cent. A
   whole month at the full wage is exactly the wage; a month with paid leave
   can be a cent above it.
5. **Social insurance**, employee and employer, each fund on the capped base
   and rounded down to the cent. Sickness and unemployment insurance apply
   only with a regular income, and the *Pension granted* field takes them
   (and the disability premium) away where the law does — see
   [What it is for](#purpose). The short-time work contribution is paid for
   a pracovný pomer only; on a dohoda the employer's unemployment rate is
   1 % instead. Accident insurance is uncapped. For a partial employment
   month, the employee limit uses the monthly maximum divided by the month's
   calendar days, rounded down to cents, then multiplied by insured days
   ([§ 138(13)](law:sk/2003/461#paragraf-138.odsek-13)). For five days in March
   2026: 16,764 / 31 → 540.77 per day → 2,703.85. A full month keeps the whole
   monthly limit; the employer's limit is not prorated by this provision.
6. **Health insurance** on the full gross pay, at the standard or ZŤP rate,
   with the *odpočítateľná položka* if claimed. A state-insured agreement
   worker pays none.
7. **Health Insurance Minimum Top-up**: if employee and employer premium
   together fall below the premium on the subsistence minimum (the *minimálny
   preddavok*), the difference is deducted from the employee. There is none
   for a ZŤP employee or a student on a DoBPŠ, and the minimum is reduced in
   proportion to the days of sick leave (the *PN days* input, or else the
   days of the sick leave) and the days outside the contract.
8. **Income Tax Base** = gross pay − employee social and health insurance.
9. **Non-taxable part** (NČZD): the full monthly amount when the declaration
   is signed. The reduction for high incomes is left to the annual
   reconciliation, as § 35 ods. 1 prescribes.
10. **Income tax advance** by the progressive bands of the period.
11. **Child Tax Bonus**: per child by age, each child's bonus reduced above
    the monthly threshold, then limited to the percentage of the tax base for
    the number of children.
12. **Wage Garnishment**, **Sickness Income Compensation** and the **Annual
    Tax Settlement**, when present (see below).
13. **Meal allowance**: the employer contribution and, for vouchers, the
    employee's share.
14. **Net pay.**

**Sickness.** *Sickness Income Compensation* pays the employer's part of sick
leave: 25 % of the daily assessment base for days 1–3 and 55 % from day 4, up
to day 10 in 2025 and day 14 from 2026, with the base capped. The sick days come
from the PN leave or the *Sick-leave days (PN)* input.

The **daily assessment base (DVZ)** of a PN leave is determined from the
confirmed payslips of the decisive period
([§ 8 zákona 462/2003](law:sk/2003/462#paragraf-8),
[§ 54 zákona 461/2003](law:sk/2003/461#paragraf-54)): the previous calendar
year for an employment running since 1 January of that year, otherwise from
the start of the employment to the end of the month before the sickness. The
sickness assessment bases of those payslips are divided by the days of the
period, less the days of approved sick, nursing, maternity, paternity,
parental and unpaid leave, and cut to four decimals.

For a new employee ([§ 8 ods. 4 and 6](law:sk/2003/462#paragraf-8)):

- **under 90 days of employment** the period runs from its start to the day
  before the sickness. The part of the month of the sickness is taken from
  that month's own payslip, when the sickness lasts to the end of the month
  (or of the employment), so that everything earned in that month was earned
  before it;
- **sick on the first day**, or with no base in the period, the base is the
  one premium would be paid on in the month the sickness began: the monthly
  wage (for an hourly wage the rate over the month's scheduled hours), under
  the monthly maximum, over the days of that month.

Enter the *Sick-leave daily assessment base (DVZ)* input to override it. **The
input is required** whenever the payslips cannot answer:

- a month of the decisive period has no confirmed payslip here (the months
  before payroll ran in this database), a part-month payslip, two payslips,
  or a refund;
- an employee of under 90 days was back at work in the month the sickness
  began: what was earned before the sickness is then on no payslip;
- the sickness begins on the first day of an employment that started inside
  a month: the Act names no divisor for a month insured in part;
- the sick days come from the *Sick-leave days (PN)* input instead of a leave.

No sick pay is computed without the base, and the payslip says so: it names
the employee, the sickness and the input, and it cannot be confirmed until
the input is entered.

The employment's start date stands for the start of the sickness insurance;
a strike and a rehabilitation benefit are not excluded from the period.

**Garnishment.** With
[module:l10n_cssk_hr_payroll_garnishment_base](module:l10n_cssk_hr_payroll_garnishment_base)
and an order on file, the order register computes the deduction. Otherwise
enter the outstanding debt as the *Wage Garnishment (ordinary claim)* or
*Wage Garnishment (priority claim)* input: one claim per payslip, one third
(ordinary) or two thirds (priority) of the net wage above the non-seizable
amount, and everything above three times the basic non-seizable amount.

On both paths the net wage is the gross wage less the employee's premiums
and the income tax advance
([§ 69 ods. 1 Exekučného poriadku](law:sk/1995/233#paragraf-69.odsek-1)),
plus the employer's sick pay of the month, which replaces the wage
([§ 89 ods. 1](law:sk/1995/233#paragraf-89.odsek-1)).
The child tax bonus is not wage
([§ 118 ods. 2 Zákonníka práce](law:sk/2001/311#paragraf-118.odsek-2)): the
advance deducted is the one before the bonus, and the bonus is paid on top in
full. The meal contribution, a reimbursement and the result of the annual tax
settlement are no part of the net wage either.

**Meals.** The employer contribution per day is 55 % of the meal allowance for
a 5–12 hour business trip, rounded up to the cent — the most
§ 152 ods. 3 allows per meal. With *Meal voucher* the employee pays the rest of
a voucher worth 75 % of that allowance, the minimum voucher value under
§ 152 ods. 4. With *Financial contribution* the contribution is paid out with
the net wage.

A meal day is a day on which the employee worked more than four hours
([§ 152 ods. 2](law:sk/2001/311#paragraf-152.odsek-2)). Each day of the
payslip is decided alone, from its scheduled hours less absences and public
holidays (Enterprise: from its work entries): half a day of leave on an
eight-hour day earns no meal, two hours at the doctor's keep it, two half
days do not add up to one, and a schedule of four hours a day earns none.
The second meal for a shift of more than 11 hours is not counted. A number
in *Meal Days / Month* on the contract replaces the count. An employer who
provides the meal on a shorter shift too
([§ 152 ods. 9](law:sk/2001/311#paragraf-152.odsek-9)) ticks *Meal also for
a Shift of Four Hours or Less*: every day with any work on it then earns the
meal, so a schedule of four hours a day and a day with half a day of leave
count, and a day wholly on leave or on a public holiday still does not.

**Several records of one person.** An employment and an agreement of one
person are two employee records with a payslip each.
[§ 35 ods. 1](law:sk/2003/595#paragraf-35.odsek-1) taxes the total the
employer pays the employee in the month, less the employee's premiums and one
non-taxable amount. No authority says in so many words how two relationships
at one employer are taxed, so the module infers nothing: on the record of the
agreement choose in *Taxed Together With* the record that taxes the month
for both, usually the employment, where the declaration is ticked. From then
on:

- the payslip of the linked record shows its tax base on the line *Tax Base
  Taxed on the Other Record's Payslip* and no non-taxable amount, no tax and
  no child bonus;
- the payslip of the record named adds the bases of the linked records'
  payslips of the same month (line *Tax Base Taken Over from Records Taxed
  Together*), floors the total at zero once and computes on it the one
  non-taxable amount, the advance and the child bonus with its percentage
  limit. An employment of 400 € and a DoPČ of 300 € in 2026: bases 342.40 and
  256.80, taxed alone 0.00 and 48.79, together (342.40 + 256.80 − 497.23) ×
  19 % = 19.37 €.

Compute the linked payslips first; in one batch the module does so itself.
The payslip that taxes the month is not computed while a linked payslip of
the month waits, and is not confirmed when the linked payslips no longer hold
what it took over: compute it again. Once it is confirmed, the linked
payslips of the month cannot be changed, cancelled or refunded; refund it
first. A refund and the payslip it refunds are both left out. The link cannot
be changed between the two confirmations of a month. A linked record is taxed
on its own in a month in which no contract of the other record runs.

A wage garnishment is not computed on payslips taxed together: it is deducted
from the person's whole net wage from the employer
([§ 69 Exekučného poriadku](law:sk/1995/233#paragraf-69)), which one payslip
does not hold. Without the link each record is taxed on its own, as before.

The annual tax reconciliation is made for the record that taxes the month
and covers the linked records with it. The annual report and the certificate
of income still show each employee record in a column of its own; a person
with linked records has to be put into one column there by hand until they
follow.

## Statutory figures {#rates}

All rates and amounts are dated values, so a payslip uses the figure in force
on its date. The values shipped:

| Figure | 2025 | 2026 |
|---|---|---|
| Social insurance, employee | sickness 1.4 %, old-age 4 %, disability 3 %, unemployment 1 % | same |
| Social insurance, employer | sickness 1.4 %, old-age 14 %, disability 3 %, unemployment 0.5 % (1 % on a dohoda), short-time work 0.5 % (pracovný pomer only), guarantee 0.25 %, accident 0.8 %, reserve fund 4.75 % | same |
| Maximum monthly assessment base | 15 730 € | 16 764 € |
| Health insurance, employee (ZŤP) | 4 % (2 %) | 5 % (2.5 %) |
| Health insurance, employer (ZŤP) | 11 % (5.5 %) | 11 % (5.5 %) |
| Health *odpočítateľná položka* | 380 €, nil from 570 € | same |
| Health minimum base (monthly) | 273.99 € | 284.13 € |
| Non-taxable part per taxpayer, monthly / annual | 479.48 € / 5 753.79 € | 497.23 € / 5 966.73 € |
| Tax bands (annual tax base) | 19 % up to 48 441.43 €, 25 % above | 19 % up to 43 983.36 €, 25 % up to 60 349.20 €, 30 % up to 75 010.32 €, 35 % above |
| Child tax bonus per month | 100 € under 15, 50 € from 15 to 18 | same |
| Child tax bonus limit (1 … 6+ children) | 29 / 36 / 43 / 50 / 57 / 64 % of the tax base | same |
| Child tax bonus reduced above (annual tax base) | 25 740 € | 27 432 € |
| Minimum wage, monthly / hourly | 816 € / 4.690 € | 915 € / 5.259 € |
| Meal allowance 5–12 h | 8.30 € | 9.30 € |
| Employer-paid sick leave | days 1–10 | days 1–14 |

To roll a figure forward you add a new dated value under
*Payroll → Configuration → Salary → Rule Parameters* (Enterprise) or
*Payroll → Configuration → Rule Parameters* (OCA). The annual NČZD taper and the annual bands are separate parameters
used only by the annual reconciliation.

## Time off {#leave}

The engine modules ship Slovak time-off types, each tied to the payroll code
that decides how the payslip treats it:

| Payroll code | Time-off types | On the payslip |
|---|---|---|
| DOVOLENKA | Holiday | paid at average earnings |
| PN | Sick Leave (PN), Quarantine / Isolation (karanténa) | drives the employer's sick pay |
| OCR | Family Care (OČR) | unpaid by the employer |
| NEPLATENE | Unpaid Leave, Study Leave, unpaid | unpaid |
| OBSTACLE | Paid Work Obstacle, Blood Donation, Study Leave (paid), Public Office, Civic Duty, and three capped obstacles | paid at average earnings |
| PREKAZKA_* | four employer-side obstacles under § 142 | paid at the § 142 percentage |
| MATERSKA, RODICOVSKA, OTCOVSKA | Maternity, Parental, Paternity Leave | unpaid by the employer |

On the OCA engine you can also map your own time-off types by setting their
**Slovak Payroll Code**.

**Annual leave accrual plans.** Three plans accrue leave monthly at 1/12 of
the year: *Statutory annual leave — 4 weeks (20 days)*,
*Annual leave — 5 weeks (25 days), age 33+ / parent* and
*Annual leave — 8 weeks (40 days), teaching staff*. Which one applies is a
legal fact the module cannot derive; assign it per employee through an
allocation (*Time Off → Allocations*). Three alternative plans granting the
whole year on 1 January ship archived.

**Capped leave.** *Short-term family care (OČR) — 14 days/year limit* and three
paid obstacles that require an allocation — medical examination (7 days a
year), accompanying a family member (7 days) and accompanying a disabled child
(10 days) — enforce their annual caps when the leave is booked.

**Public holidays.** Payroll and Time Off know a holiday only as a public
holiday of the working schedules (*Time Off → Configuration → Public
Holidays*);
[module:l10n_cssk_public_holidays](module:l10n_cssk_public_holidays) keeps
the Slovak ones there. It is installed with Slovak payroll on either engine
and needs the OCA module `calendar_public_holiday` in the addons path; its
scheduled action writes the holidays of the Slovak companies from the first
day of the previous month on. For a monthly wage a holiday on a usual working day is
inside the wage ([§ 122 ods. 3](law:sk/2001/311#paragraf-122.odsek-3)). A
holiday inside paid leave is not a day of leave
([§ 112 ods. 3](law:sk/2001/311#paragraf-112.odsek-3)): the leave balance and
the leave pay skip it and the wage is not reduced for it. Inside sick leave,
family care, maternity, paternity, parental or unpaid leave the day stays
that absence and no wage is due for it; the employer's sick pay runs by
calendar day ([§ 7 ods. 2 zákona 462/2003](law:sk/2003/462#paragraf-7.odsek-2)).

## Annual tax reconciliation {#tax-reconciliation}

*Payroll → Payslips → SK Annual Tax Reconciliation* (on the OCA engine
directly under *Payroll*) holds one record per employee and tax year for the
*ročné zúčtovanie preddavkov na daň*. It is the taxpayer's: where several
records of one person are taxed together, make it for the record that taxes
the month, and it gathers the payslips of all of them; for a linked record
alone it is refused. Two records with the same birth number cannot each have
one for the same year.

1. Create the record for the employee and year. With **Gather from Payslips**
   ticked, **Compute** sums the year's tax bases, withheld advances and paid
   child bonus from the payslips; untick it to enter those totals by hand.
2. Enter what only the employee's documents show: **Spouse Non-taxable Part
   (NČZD)** (the eligible amount, already reduced), **Supplementary Pension
   Contributions (DDS, 3rd pillar)** (capped at 180 €) and **Employee
   Premium**.
3. The record computes the annual non-taxable part with its reduction for high
   incomes, the annual tax by the annual bands, the annual child bonus
   entitlement, and the **Overpayment (+) / Underpayment (−)**.
4. Choose the **Settlement Payslip** — the payslip of the month in which the
   result is settled — and click **Post Settlement**. The result is added to
   that payslip as the *Annual tax reconciliation* input and the payslip is
   recomputed; an overpayment raises the net pay, an underpayment lowers it.

The employee must ask for the reconciliation by 15 February, and the employer
performs it by 31 March and settles it no later than with the April wage
([§ 38 ods. 1](law:sk/2003/595#paragraf-38.odsek-1),
[ods. 6](law:sk/2003/595#paragraf-38.odsek-6)). The module does not track
these dates. The annual health insurance reconciliation is done by the
health insurer, not by the employer, and is not part of the module.

## Posting to the general ledger {#accounting}

[module:l10n_sk_hr_payroll_account_ee](module:l10n_sk_hr_payroll_account_ee)
(Enterprise) and
[module:l10n_sk_hr_payroll_account_oca](module:l10n_sk_hr_payroll_account_oca)
(OCA) wire the Slovak salary rules to the Slovak chart of accounts, so that a
validated payslip posts a balanced journal entry:

| Account | Lines |
|---|---|
| 521000 Mzdové náklady | basic wage, holiday and obstacle pay (employee- and employer-side), reimbursements, and — when the surcharges are installed — the wage surcharges and the minimum-wage top-up (debit) |
| 331000 Zamestnanci | net pay (credit) |
| 336000 Zúčtovanie s orgánmi SP a ZP | employee social and health insurance, the health top-up, and the credit side of every employer contribution |
| 524000 Zákonné sociálne poistenie | employer contributions (debit) |
| 342000 Ostatné priame dane | income tax withheld; the child tax bonus and the annual settlement against it |
| 379000 Iné záväzky | garnishments and other statutory deductions |
| 527000 Zákonné sociálne náklady / 333000 | employer meal contribution against the payable to employees; employer sick pay on 527000 |

- **Enterprise.** Odoo's own `l10n_sk_hr_payroll_account` ships with an empty
  mapping, so on its own it posts nothing. The bridge replaces that mapping;
  Odoo then assigns the accounts per company and creates the salary journal.
  It installs itself when both Odoo's module and the Enterprise overlay are
  installed.
- **OCA.** The accounts are set per company on the salary rules when the
  module is installed, for every company already on the Slovak chart, and
  later whenever a company loads the Slovak chart. Install it on purpose; it
  needs the OCA `payroll_account` module. Choose the **Salary Journal** on the
  contract.
- **Surcharges.** The surcharge rules belong to a module the bridges do not
  depend on. They are mapped when a company is configured, and the
  surcharges module maps them itself when it is installed after the bridge,
  touching no other rule.

## Reports to the authorities {#declarations}

The filings are separate modules built on
[module:l10n_cssk_payroll_declaration_base](module:l10n_cssk_payroll_declaration_base)
and work with either engine:

| Module | Report | Filed to |
|---|---|---|
| [module:l10n_sk_hr_payroll_mvp](module:l10n_sk_hr_payroll_mvp) | Mesačný výkaz poistného a príspevkov | Sociálna poisťovňa |
| [module:l10n_sk_hr_payroll_vpp](module:l10n_sk_hr_payroll_vpp) | Výkaz poistného a príspevkov for irregular income (dohody) | Sociálna poisťovňa |
| [module:l10n_sk_hr_payroll_rlfo](module:l10n_sk_hr_payroll_rlfo) | Registration and deregistration of employees | Sociálna poisťovňa |
| [module:l10n_sk_hr_payroll_eldp](module:l10n_sk_hr_payroll_eldp) | Evidenčný list dôchodkového poistenia | Sociálna poisťovňa |
| [module:l10n_sk_hr_payroll_health](module:l10n_sk_hr_payroll_health) | Mesačný výkaz preddavkov na poistné | health insurers |
| [module:l10n_sk_hr_payroll_monthly_tax_overview](module:l10n_sk_hr_payroll_monthly_tax_overview) | Prehľad o zrazených a odvedených preddavkoch | Finančná správa |
| [module:l10n_sk_hr_payroll_annual_tax_report](module:l10n_sk_hr_payroll_annual_tax_report) | Hlásenie o vyúčtovaní dane | Finančná správa |

## Limitations {#limitations}

- **Minimum hourly wage on a dohoda** is checked only for an hourly rate
  (the OCA *Hourly Wage (SK)*, or the Enterprise hourly wage type), against
  the 40-hour figure; a lump-sum remuneration and the higher floor of an
  employer with a shorter established working week are not checked.
- **Health minimum preddavok.** It is reduced only for ZŤP, a DoBPŠ, sick
  leave and days outside the contract. Other days on which the employee is
  insured by the state (maternity, parental allowance, a pensioner) are not
  known to the module, the sick leave's working days stand in for calendar
  days when no *PN days* input is given, and the choice of an employee with
  several employers not to apply the minimum
  ([§ 16a ods. 5](law:sk/2004/580#paragraf-16a.odsek-5)) is not modelled.
- **Health *odpočítateľná položka*** is reduced for the calendar days of the
  month outside the contract
  ([§ 16 ods. 18](law:sk/2004/580#paragraf-16.odsek-18)) and reduces only the
  employee's base.
- **Sick pay.** The daily assessment base has to be entered by hand where
  the payslips on file do not determine it; see *Sickness* above.
- **Average earnings** count gross pay less the module's wage replacement
  lines, and test only the 168-hour condition, not the 21-day one.
- **Meal days.** Overtime and work on a public holiday entered as hours of a
  surcharge input have no day, so the shift they belong to is not counted
  (Enterprise counts overtime entered as a work entry). A day is a calendar
  day: a night shift scheduled over two days is two days. Worked-day lines
  typed by hand count their whole days. Use *Meal Days / Month* where the
  count has to be set.
- **Annual leave.** Unused leave is carried over without limit and never
  lapses ([§ 113](law:sk/2001/311#paragraf-113)); planning when it is taken
  is up to the employer. Until version 19.0.1.18.3 (OCA) / 19.0.1.17.5
  (Enterprise) the plans forfeited it after a year. The upgrade clears a
  pending expiry on existing allocations, but days already forfeited are not
  restored — check them. The
  § 105 entitlement for fewer than 60 worked days is not modelled.
- **Seasonal DoPČ.** The higher deduction for seasonal work is in the data but
  there is no field to mark a seasonal agreement.
- **Both engines.** The second-pillar share of the employer's old-age
  contribution is not shown separately on the payslip.
- **Enterprise overlay.** It replaces the code of Odoo's Slovak rules; after an
  Odoo upgrade, check that nothing new was added upstream.
- The figures are shipped for 2024–2026. Check them against the law before
  using a later period.

## Insurance bases kept with payroll {#recorded-funds}

Each new payslip calculation keeps the insurance bases and charges it used,
including zero charges. Older payslips are not recalculated to fill in missing
information. When an insurance declaration uses an older calculation, its
warning names the affected payslips in the form and in the chatter.

Review that warning before filing. An original declaration can use the previous
gross-based calculation. A correction first requires precise records; for older
payroll you can review the archived payroll, enter a reason and explicitly
confirm the previous calculation on the correction. The form records who
confirmed it and when. Do not recalculate filed payroll just to create records.

Both engines keep and read these records: the OCA engine for payslips
computed since 19.0.1.25.0, the Enterprise engine for payslips computed since
19.0.1.26.0 and read by the statements since 19.0.1.28.4. What that means for
each insurance statement:

| Statement | Taken from the records | A period with a payslip that has no records |
|---|---|---|
| [module:l10n_sk_hr_payroll_health](module:l10n_sk_hr_payroll_health) (dávka 514) | the employee's base after the deductible item, the item, both rates | the row is reported on gross with no deductible item, and the statement names the payslip |
| [module:l10n_sk_hr_payroll_mvp](module:l10n_sk_hr_payroll_mvp) | nothing yet: every base is the gross wage | the statement is generated as before and names the payslip |
| [module:l10n_sk_hr_payroll_vpp](module:l10n_sk_hr_payroll_vpp) | nothing yet: every base is the gross wage | an original names the payslip; a corrective statement stops until you confirm the previous calculation as described above |
| [module:l10n_sk_hr_payroll_eldp](module:l10n_sk_hr_payroll_eldp) | nothing yet | its periods end in 2025, and payslips computed then have no records: the statement is generated as before and names them |

A payslip has no usable records when it was computed before the version
above, or when its lines were changed afterwards, by hand or by the *Edit
Payslip Lines* wizard. A draft payslip gets them when it is recomputed. A
refund made with the engine's own refund is read as its original with the
opposite sign, so the two cancel out in a statement of their month; a refund
changed by hand counts as a payslip without records.
