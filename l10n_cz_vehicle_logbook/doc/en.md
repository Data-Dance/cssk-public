---
title: CZ Vehicle Logbook and Travel Orders
summary: A trip log per vehicle and domestic and foreign travel orders, approved before the trip and settled after it, with the advance, stravné, kapesné, the per-kilometre rate and the fuel reimbursement of part seven of the Czech Labour Code and the decrees for 2026 and 2027.
verified: 19.0.1.1.0
---

## What it does {#purpose}

The logbook records each trip of a vehicle: driver, times, route, purpose and
odometer. A travel order follows the trip in two steps, as the
[Labour Code](law:cz/2006/262) does: the employer sets the conditions of the
trip in writing before it (§ 153), and the employee hands in the documents
for the settlement after it (§ 183). The order computes the stravné of each
calendar day and, for an employee's own vehicle, the basic per-kilometre
rate and the fuel.

It follows the rules for employers outside the public sector (part seven,
hlava II of the code): the amounts of the decree are minimums, and this
module pays the minimums.

## From order to settlement {#process}

1. **Draft.** The employee, or an expense officer for them, fills in the
   purpose, place of departure, destination, planned times, transport and the
   advance they need, under *Expenses › Business Travel › My Travel Orders*.
2. **To Approve.** *Submit* sends the order to the approver: the employee's
   expense approver, otherwise the department manager, otherwise the manager.
   The approver gets an activity and sees the expected allowance.
3. **Approved.** *Approve* records the planned times and who approved the
   order and when, which is what the printed *Cestovní příkaz* shows. An
   advance becomes an approved employee advance for accounting to post and
   pay. The employee gets an activity to hand in the settlement within
   10 working days of the return (§ 183 odst. 3).
4. **Settlement to Approve.** Back from the trip, the employee enters the
   actual times, the border crossings, the free meals of each day, the
   kilometres, and the tickets, accommodation and other costs on the *Other
   Costs* tab, each an expense with its receipt. *Submit Settlement*
   recomputes the days and sends it to the approver, who has 10 working days
   to settle it (§ 183 odst. 5). *Return for Correction* sends it back.
5. **Settled.** *Approve Settlement* turns the allowances into one approved
   expense and approves the other costs with it. When an advance was paid,
   these expenses clear it: accounting posts them through the clearing
   journal, the employee is paid what exceeds the advance, and an unused
   remainder is recorded with *Return Advance* on the advance. The printed
   *Vyúčtování pracovní cesty* shows the result.

*Cancel Trip* withdraws an order whose trip does not take place. Once the
advance is booked, settle the order with no days instead, so the advance is
returned.

## Who can do what {#access}

- An employee sees and enters only their own orders, and submits them.
- The approver, the department manager and the manager see their team's
  orders and approve or refuse them. Nobody approves their own trip, not even
  an expense manager.
- After approval the order stays as approved; only the employee, or an expense
  officer, enters the trip as it went. A submitted order or settlement cannot
  be changed until it is approved or sent back.
- Expense officers see all orders, reopen an approved one before its advance
  is booked, and can reassign the approver.

## What a day earns {#allowances}

**Stravné** (§ 163). Each calendar day of the trip earns the amount of its
band: 5 to 12 hours, over 12 to 18 hours, over 18 hours; under 5 hours
nothing. Each free breakfast, lunch or dinner takes **70 %, 35 % or 25 %**
of the day's stravné off, by the band, never below zero. The employer may
set a lower reduction before the trip; the module applies the highest, which
is what the code does when nothing was set.

A trip that falls into **two calendar days** is taken as one duration where
that earns more (§ 163 odst. 4): 20:00 to 04:00 is four hours on each day
and nothing day by day, eight hours and one stravné together. Such a trip
is one row, on its first day, and every free meal of the trip is ticked
there. This applies inside the country only (§ 166 odst. 1).

**Own vehicle** (§ 157, § 158). Used at the employer's request, it earns
the basic rate for each kilometre (a passenger car, a single-track vehicle
or tricycle, or twice the car rate for a truck, a bus or a tractor; a
trailer adds 15 %) and the fuel: kilometres × the consumption of the
vehicle's technický průkaz × the price. The price is the one on the
purchase receipt, the average where there are several; leave it empty and
the decree's average price of the chosen fuel on the day the trip began is
used (§ 158 odst. 3), and the form shows which price was applied.

**The payout.** What the employee is paid, or returns, in Czech crowns is
rounded **up to whole crowns** (§ 183 odst. 3 and 5).

## The rates {#rates}

*Business Travel › Travel Rates* holds the domestic amounts with the day
they apply from. The module ships the three sets of 2026 and the set of 2027:

| From | Stravné | Per km | Fuel (95 / 98 / diesel / kWh) | Source |
|---|---|---|---|---|
| 1. 1. 2026 | 155 / 236 / 370 Kč | 5,90 / 1,60 Kč | 34,70 / 39,00 / 34,10 / 7,20 Kč | vyhláška č. 573/2025 Sb. |
| 1. 6. 2026 | the same | the same | diesel 44,50 Kč | as amended by č. 78/2026 Sb. |
| 1. 10. 2026 | the same | the same | petrol 95 at 41,80 Kč | as amended by č. 175/2026 Sb. |
| 1. 1. 2027 | 162 / 245 / 385 Kč | 6,00 / 1,60 Kč | 39,70 / 43,30 / 44,90 / 6,50 Kč | vyhláška č. 301/2026 Sb. |

Each day of a trip takes the stravné in force on that day; the fuel takes
the price in force when the trip began. Add a row when a decree changes an
amount. Earlier years are not shipped: enter their amounts before settling
an earlier trip. A day in a year with no rates of its own is refused rather
than settled on the previous year's: the decree is issued for each year
and repeals the one before.

## The advance {#advance}

The employer owes an advance up to the expected allowances unless it is
agreed that none is given (§ 183 odst. 1), and the form says so. The advance
uses the *Employee Advance and Clearing* module
(`hr_expense_advance_clearing`). Installing this module points its *Employee
Advance* product at account 335000 *Pohledávky za zaměstnanci* in every
company with the Czech chart and allows reconciliation on it; set it by hand
for a company added later.

With Enterprise accounting a paid advance is *In Payment* until its bank
statement line is matched, and the unused rest can be returned only after
that.

## Foreign trips {#foreign}

A foreign travel order adds the times the trip leaves and returns to the
Czech Republic (the border crossing as the employee reports it, or the
flight, § 154) and the countries it goes to, each with its arrival time.
Each calendar day then gets:

- the **zahraniční stravné** of the state where most of the day was spent
  (§ 170 odst. 2; on a tie the better rate): the base rate for more than
  18 hours abroad in the day, **two thirds** for more than 12 hours, **one
  third** from 1 hour (§ 170 odst. 3);
- the domestic stravné for the hours inside the country;
- where the hours inside the country earn a domestic stravné of their own,
  the third needs **more than 5 hours** abroad; time abroad that earns
  nothing is added to the hours inside the country (§ 170 odst. 3 and 4).
  Six hours at home and four abroad are ten hours of domestic stravné; four
  at home and four abroad are a third of the foreign rate and no domestic
  one;
- each free meal cuts the allowance of the part of the day where it was
  provided, by 70 %, 35 % or 25 % of it (§ 170 odst. 5 abroad, § 163
  odst. 2 at home). Each meal has its own "abroad" tick, preset from the
  usual meal time (breakfast 08:00, lunch 12:00, dinner 18:00) against the
  border crossings;
- optional **kapesné** of up to 40 % of the foreign stravné before the meals
  are taken off (§ 180).

*Base rate of foreign meals (%)* lets the employer set, before the trip, a
base rate of 75 to 100 % of the decree's, rounded up to whole currency units
(§ 170 odst. 2).

The base rates of vyhláška č. 489/2025 Sb. for 2026 are shipped under
*Business Travel › Foreign Meal Rates*: the states the annex lists, its
three group rows (the island states of Australia and Oceania, the French
overseas territories, the island states of the Caribbean) spread over the
territories their footnotes name, and the row for states the annex does not
list, which a country with no rate of its own falls back to.

The rates of vyhláška č. 283/2026 Sb. for 2027 are shipped the same way.
That decree lists dependent territories under their state (a footnote gives
each the state's rate) and raises the row for states not listed to 40 EUR.
Each year's decree replaces the previous one whole, so a territory the 2026
decree listed and the 2027 one does not takes the 2027 "not listed" row, not
its 2026 rate. A trip day in a year with no foreign rates is refused.

**Exchange rate.** The allowance is converted at the Czech National Bank
rate of the day the advance was paid out, or, with no advance, of the day
the trip began (§ 183 odst. 2, § 184). The order uses the day of departure
unless you enter *Exchange rate of*; it refuses to compute when no rate is
known on that day rather than guessing one.

With an own vehicle, the **Fuel** tab splits the fuel into lines, each with
its kilometres, unit price and currency: the kilometres outside the Czech
Republic at the price and in the currency of the foreign receipt (§ 167).
The lines should add up to the trip's kilometres, and the form warns when
they do not. Without lines the single price applies to every kilometre.

## Limits {#limits}

- **Private-sector rules, at the minimums.** Higher stravné, a lower meal
  reduction or a higher per-kilometre rate agreed with employees are not
  settings; the public-sector rules of hlava III (the ranges of § 176, the
  different foreign rules of § 179) are not implemented.
- **One trip, one order.** Several foreign trips in one calendar day are not
  added up as § 170 odst. 4 says they should be.
- **A trip taken as one duration is compared on the full stravné**, before
  free meals, and has room for three free meals.
- Days are Czech calendar days, also abroad. Which part of a day a free meal
  cuts is our reading; the code says only that a free meal "during the
  foreign trip" cuts the foreign stravné.
- The advance and the settlement are in the company currency; an advance in
  a foreign currency (§ 183 odst. 2) is not handled, nor the visit of a
  family member (§ 168), nor the interruption of a trip.
- The consumption is entered as the technický průkaz gives it; the module
  does not average the figures for you.
- The 10-working-day deadlines follow the employee's working schedule:
  public holidays count as working days unless they are entered in it.
