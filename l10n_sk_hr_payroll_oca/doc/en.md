---
title: Slovak Payroll (OCA)
summary: The Slovak monthly payslip for the OCA payroll app on Odoo Community — a complete salary structure for a pracovný pomer and the three dohody.
verified: 19.0.1.34.1
family: l10n_sk_hr_payroll_base#engines
---

A complete Slovak salary structure for the OCA `payroll` app: four structures, one per employment form, sharing one rule set — social and health insurance, the tax base, the non-taxable part per taxpayer, the progressive income tax, the child tax bonus, holiday and obstacle pay at average earnings, employer sick pay, garnishments and the meal allowance. It also ships the dated rule parameters the rules read, Slovak time-off types with a *Slovak Payroll Code* and accrual plans, and the annual tax reconciliation. The Slovak fields appear on the employee form, *Payroll* tab, and on contract templates; the rule parameters are under *Payroll → Configuration → Rule Parameters*.

Install it on purpose; it needs the OCA `payroll` module and works on Odoo Community. For posting to the general ledger add the OCA accounting bridge; for wage surcharges the surcharges family.

A tax-relevant pension drawn on 1 January also affects monthly allowance eligibility. Record *Draws a tax-relevant pension* on the native version effective from the pension award date, using the retained taxpayer declaration. Monthly payroll reads the version in force on 1 January of its own year. A January pensioner receives no monthly NČZD even if the declaration is signed and the pension is small. A May 2026 award keeps the 2026 monthly allowance and removes it from January 2027, without editing the May version or preventing a December 2026 recomputation. Disability, widow's and orphan's pensions alone do not set this flag. A relevant insurance pension without the flag on the January version stops a monthly claim with a plain message before salary rules run. For a genuine midyear hire without a January version, or a rehire whose earlier employment ended before 1 January, the first version of the new employment records the January pension status declared at hiring. Do not backdate employment; a later award remains a later fact. A version later than the payslip or belonging to a later year cannot establish that status. Statutory parameters and tax bands remain unchanged.

The annual difference for a small pension is settled in RZD or the personal return. Review the yearly pension, including the 13th pension, for each annual reconciliation. *Pension at 1 January (yearly)* supplies its default from the January version; a reviewed correction on the reconciliation is retained. A positive version amount without the flag is refused, and RZD refuses a January flag without a positive reviewed yearly amount or an amount without that flag. The annual reduction follows [§ 11(6)](law:sk/2003/595#paragraf-11). Monthly eligibility follows [§ 35](law:sk/2003/595#paragraf-35) and [§ 36](law:sk/2003/595#paragraf-36), together with the [Financial Administration FAQ, questions 3, 7, 9](https://podpora.financnasprava.sk/260857-Nezdanite%C4%BEn%C3%A1-%C4%8Das%C5%A5-z%C3%A1kladu-dane-na-da%C5%88ovn%C3%ADka-za-rok-2026). Retroactive awards require the historical fact and the applicable correction procedure; posted payslips are not silently rewritten.

## Hourly wage and approved absence

For hourly pay, BASIC covers the worked hours after approved absences have
been removed. Paid leave receives its separate average-earnings compensation
under [§116](law:sk/2001/311#paragraf-116), so those hours are not also paid
as ordinary hourly work. Both supported signs of the absence lines give the
same amount. For example, 176 scheduled hours at EUR 20/h with 8 hours of leave
give BASIC 3360 and leave compensation 160 when the reviewed average is 20/h.

Several time-off types can carry one *Slovak Payroll Code*: the starter types have two for unpaid leave, two for sickness and eight for a paid obstacle, and a type of your own takes the code of the absence it is. Each type keeps a worked-day line of its own on the payslip, and the rules pay a code for all its lines together, a line typed by hand included. June 2026 on 2 000 € with a day of unpaid leave and a day of unpaid leave for education: 2 000 × 160 / 176 = 1 818.19 €.

The hourly rate holds four decimals, since the minimum hourly wage and its degree claims have three ([§ 2 ods. 2](law:sk/2007/663#paragraf-2)): 176 hours at 5.259 € are 925.59 €. Without payslips of the previous quarter the probable earnings of an hourly wage are the rate itself.

In the annual tax reconciliation an underpayment of tax of 5 € or less is not withheld: it is set off against child tax bonus still to be paid, and the rest is withheld only when *Assigns a Share of Tax* is ticked ([§ 38 ods. 7](law:sk/2003/595#paragraf-38)). A child tax bonus granted during 2024 or earlier is kept when the reconciliation computes less; from the tax year 2025 the difference is taken back ([§ 33](law:sk/2003/595#paragraf-33)).

For January 2023 to December 2024 a dependent child of 18 or over has a child tax bonus of 50 € a month and counts for the percentage limit ([§ 52zzp ods. 4](law:sk/2003/595#paragraf-52zzp)); enter such children as *Children 18y+ (tax bonus to 2024)*. From January 2025 the number is ignored.

## A one-off bonus {#bonus}

Enter a bonus (odmena, prémia) as the payslip input *Bonus* (code `BONUS`), with the amount and, if you like, a description such as *Christmas bonus*. It becomes the payslip line *Bonus*, inside gross pay: it is wage ([§ 118 ods. 1](law:sk/2001/311#paragraf-118.odsek-1)), so the social insurance up to the month's maximum base ([§ 138 ods. 9](law:sk/2003/461#paragraf-138.odsek-9)), the health insurance, the tax advance and net pay all follow it, and it is posted with the wage (521). Absences do not reduce it. The payslip offers an empty *Bonus* input; left empty it makes no line. Several *Bonus* inputs are paid as one line, named after the descriptions typed on them.

The bonus counts in the average earnings of the next quarter, which take the gross wage of the quarter less the náhrady ([§ 134 ods. 1](law:sk/2001/311#paragraf-134.odsek-1)): 2 000 a month and a bonus of 600 in March 2026 give an average of (6 000 + 600) / 512 hours = 12.8906 for the second quarter. With the wage surcharges installed it also counts in the wage compared with the minimum claim ([§ 120 ods. 2](law:sk/2001/311#paragraf-120.odsek-2)).

A bonus for a period longer than a quarter, such as an annual bonus, does not count whole in one average: each quarter counts only its share ([§ 134 ods. 6](law:sk/2001/311#paragraf-134.odsek-6)). Enter in *Quarters Covered (SK)* on the input how many quarters the bonus is for: 2 for a half-year bonus, 4 for an annual one and for a bonus on a work or life anniversary; 1 is a bonus for up to a quarter. The quarter the bonus is paid in counts the first share and the following quarters the rest. Each share is reduced to the part of the quarter's working-time fund that was worked; what an absence cuts off is not carried further, and overtime does not raise it. An annual bonus of 1 200 paid in March 2026 with 2 000 a month: (6 000 + 300) / 512 = 12.3047 for the second quarter, and another 300 in each of the next three averages. Pay, insurance and tax do not depend on the number.

Correct the number on a confirmed payslip by refunding it and making a new one. A bonus paid before the payroll was kept in Odoo is not known here. Where the probable earnings are used instead of the average, the shares do not enter them.

## Annual reconciliation sources

Gathering uses confirmed (`done`) payslips of the reconciliation company and
employee, keyed by period end in the selected year. Draft, waiting and cancelled
calculations and the selected settlement payslip are excluded. This aligns the
source selection with payroll declarations. It does not establish actual
payment, statutory tax-year attribution or eligibility for employer RZD;
those still require the relevant payroll records and legal review. Extensions
retaining explicit financial replacements must also filter superseded sources.

## Average earnings sources {#average-sources}

For the determining quarter, actual average hourly earnings are used when the
employee worked at least **21 days or 168 hours**. Short part-time days count
as days; the test is not hours alone. Below both thresholds, the existing
probable-earnings fallback applies. Only confirmed payslips of the same company
and employment start supply wage and worked time. A wage-version change within
that employment keeps its history; a genuine rehire does not inherit the old
employment's average. Simultaneous employments use separate employee records,
as required by the native HR contract model.

Native credit notes subtract both their counted wage and worked time. A
refund/replacement pair therefore supplies the replacement's actual amounts
rather than two copies of the original time. Confirmed wages are distinct
from evidence of bank payment.

The default counted wage remains GROSS less the existing wage-replacement
codes. Extensions can refine `_l10n_sk_average_counted_wage`, select effective
sources through `_l10n_sk_average_payslips`, and extend worked time through
`_l10n_sk_average_worked_time`. Tax/insurance GROSS alone does not establish the
Labour Code classification of a noncash benefit. This fix does not implement
allocation of remuneration for periods longer than a quarter (§ 134 ods. 6),
all minimum-wage grades or an independently reviewed probable-wage input.

Source: [Labour Code § 134](https://static.slov-lex.sk/static/SK/ZZ/2001/311/20261202.html),
including paragraphs 1–7, verified against the published version applying from
2 December 2026. Review future amendments for each actual payroll period.

## Sickness compensation entitlement {#sickness-entitlement}

Approved PN dates determine calendar-day tiers, while the native shared `SICKNESS_COMPENSATION` applicability policy determines entitlement. A valid absence or entered DVZ alone does not confer insurance. Regular employment remains entitled even for an old-age pensioner; irregular agreements, student agreements and pensioner DoVP/DoPC agreements receive no employer sickness compensation. See [Act 462/2003](law:sk/2003/462) and [Act 461/2003](law:sk/2003/461). The statutory compensation is income-tax exempt under § 5(7)(f) of Act 595/2003, as confirmed by the [Financial Administration](https://podpora.financnasprava.sk/589698-N%C3%A1hrada-pr%C3%ADjmu-a-pr%C3%ADplatok-k-n%C3%A1hrade-pr%C3%ADjmu-pri-do%C4%8Dasnej-PN); its exclusion from taxable GROSS is retained. DVZ determination, missing/overlapping medical evidence and manual continuation inputs still require their separate review.

## Actual worked time in the average {#average-worked-time}

WORK100 is the gross scheduled time; separately recorded approved absence rows are deducted by absolute days and hours before applying the 21-day or168-hour threshold and wage/hour division. This follows the same absence-code taxonomy as BASIC, with identical results for either leave-sign setting. Refund direction remains applied once by the caller. An unsaved payslip preview excludes its persistent origin rather than passing a temporary NewId into the history domain.

## Dated sickness compensation {#sickness-dates}

Employer compensation stops at the end of the insured relationship, even if the
validated PN continues. Preserve the actual illness onset when clipping that
payment window: the first-rate days do not restart with a new month. Each native
PN episode uses the statutory employer-day limit, rates and maximum daily base
at its onset. A PN beginning in 2025 retains the ten-day regime in 2026.

The employer daily base is truncated to four decimals. The resulting monthly
compensation is rounded upward to eurocents under section 10(2) of Act 462/2003;
Decimal arithmetic avoids an extra cent from binary-float accumulation. The
existing manual fallback uses the same monetary rounding. Without the DVZ
input the base of a PN leave is determined from the confirmed payslips of the
decisive period, as the [family guide](module:l10n_sk_hr_payroll_base)
describes, and only when they cover it completely. The continuation facts of a
manual entry and a supplied DVZ still require review; a manual day count alone
does not reconstruct a medical episode.

References: [SP transition guidance](https://www.socpoist.sk/node/6844),
[MPSVR daily base](https://www.employment.gov.sk/sk/socialne-poistenie-dochodkovy-system/nahrada-prijmu-pri-pracovnej-neschopnosti/denny-vymeriavaci-zaklad.html)
and [Act 462/2003](law:sk/2003/462).

## Starter absence settings on upgrade {#leave-upgrade}

The supplied Slovak absence types are installation defaults. A module upgrade preserves the company's reviewed settings and approved absence dates. Rewriting even the same request unit can recompute dates and invoke the native protection of approved leave. The starter XML therefore uses Odoo's noupdate policy. A future change to an existing default needs an explicit migration that reviews its effect on existing absences; ordinary updates do not silently reset company configuration. The regression reloads the actual data file with approved PN and ordinary holiday records and verifies their dates, state, duration and the company's type name.

## Meal allowance from December 2026 {#meal-2026-12}

[Notice 255/2026 Z. z.](https://employment.gov.sk/showdoc.do?docid=60223) raises the 5–12 hour domestic meal allowance to EUR 9.80 from 1 December 2026. The dated payroll parameter also applies in January 2027 until a later rate takes effect. With 20 meal days and the default 55% contribution, payroll records EUR 107.80 employer contribution; a minimum 75% voucher leaves EUR 39.20 employee share. November 2026 still uses EUR 9.30 and EUR 102.40 employer contribution. Explicit contractual contributions retain their existing priority. Travel rates are supplied by the travel module separately.

## Insurance bases kept with the payslip {#recorded-funds}

Calculating a payslip also keeps the bases, rates and charges actually used
for its insurance contributions. It keeps zero amounts as well: an employer
exempt from guarantee insurance keeps a zero guarantee base, as an employee
exempt from health insurance keeps a zero health base. Later changes to the
employee card do not fill in historical payroll information.

Insurance declarations name missing or inconsistent payroll records in their
warning. Review the archived payroll before correcting an older month. Where
precise records are unavailable, enter the reviewed reason on the correction
and use **Confirm original gross-based calculation**. The confirmation and its
author appear in the chatter. Changing the reviewed sources requires another
confirmation; the originally filed copy stays available.

## Agreement OOP before the maximum {#social-oop-order}

For an eligible agreement with the pension OOP claimed, deduct it from income
before applying the employee or employer maximum. This corrects pension and
disability on both sides and the employer reserve fund. Guarantee and accident
remain based on income without that OOP; the existing guarantee maximum still
applies. For 2026 income of 17,100 EUR, OOP of 200 EUR and a maximum of 16,764 EUR,
the corrected pension base is 16,764, replacing 16,564. See
[section 138](law:sk/2003/461#paragraf-138) and the dated deduction in
[section 138a](law:sk/2003/461#paragraf-138a).

The same ordering reads the existing 2027 parameters (OOP 300 and maximum 17,820 EUR).

Employee deductions also change TAXBASE, the tax withheld (INCOMETAX) and NET.
For otherwise unchanged 2026 payslips in the 35% marginal tax band:

| Agreement and gross income | Employee insurance | TAXBASE | Tax withheld | NET |
|---|---:|---:|---:|---:|
| Old-age pensioner DoPC, 17,100 EUR | +8.00 | -8.00 | -2.80 | -5.20 |
| Student DoBPS, 19,000 EUR | +14.00 | -14.00 | -4.90 | -9.10 |

The tax deduction line is correspondingly less negative; gross income is
unchanged. These examples do not replace the employee's actual tax profile.

No rates, rounding methods, dated parameter records or health rules are changed.
An existing posted amount needs its applicable correction workflow; this change
does not recalculate historical payroll or claim cumulative independent payslips.


## Conflicting parameter definitions

The latest effective date on or before the payslip date determines a rule
parameter. If several definitions have that date, matching evaluated values
remain usable; an integer and a decimal with the same value (`1` and `1.0`)
match, a boolean and a number (`True` and `1`) do not. Conflicting values raise
an error before that parameter can be used; there is no silent choice by
database row order. Correct the conflicting
definition in Payroll → Configuration → Rule Parameters after checking its
source and effective date. Earlier and later dates remain separate. Reading a
parameter never changes stored definitions or recalculates retained payslips.
This check applies to the OCA payroll parameter model. Enterprise does not need
it: its rule parameter values carry a unique key on the parameter and the date,
so a second definition on the same date is refused when it is entered.

## Employer sick-pay ceiling

The maximum daily assessment base for employer-paid sick pay under section 8(7)–(8)
of Act 462/2003 is rounded down to four decimal places. The Social Insurance
Agency sickness-benefit ceiling follows a separate rule and must not be used
here. Employer maxima: 2024 = 85.7424, 2025 = 94.0273, 2026 = 100.2082, 2027 = 106.5205.
In 2027 the first 14 calendar days at the maximum pay 724.34 euros after the
separate upward cent rounding. This applies to native leave and manual PN input.
The 2024 maximum derives from the 2022 general assessment base of 15 648 euros.
Source: https://static.slov-lex.sk/static/SK/ZZ/2003/462/20260101.html and
https://www.socpoist.sk/nastroje-sluzby/tabulky/tabulka-vseobecneho-vymeriavacieho-zakladu
Stored payroll is corrected through its ordinary correction workflow; updating
parameters does not retrospectively certify or repost old payslips.
