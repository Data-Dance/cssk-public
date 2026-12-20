---
title: SK Vehicle Logbook and Travel Orders
summary: A trip log per vehicle and domestic and foreign travel orders, approved before the trip and settled after it, with the advance, meal allowance, pocket money, kilometre and fuel reimbursement of zákon 283/2002 Z. z.
verified: 18.0.2.1.0
---

## What it does {#purpose}

The logbook records each trip of a vehicle: driver, times, route, purpose and
odometer. A travel order follows the trip in two steps, as zákon 283/2002 Z. z.
does: the employer sets the trip's conditions in writing before it (§ 3), and
the employee hands in the settlement after it (§ 36). The order computes the
meal allowance for each calendar day and, for an employee's own vehicle, the
kilometre and fuel reimbursement.

## From order to settlement {#process}

1. **Draft.** The employee, or an expense officer for them, fills in the
   purpose, place of departure, destination, planned times, transport and the
   advance they need, under *Expenses › Business Travel › My Travel Orders*.
2. **To Approve.** *Submit* sends the order to the approver: the employee's
   expense approver, otherwise the department manager, otherwise the manager.
   The approver gets an activity and sees the expected allowance.
3. **Approved.** *Approve* records the planned times and who approved the
   order and when, which is what the printed *Cestovný príkaz* shows. An
   advance becomes an approved employee advance for accounting to post and
   pay. The employee gets an activity to hand in the settlement within
   10 working days of the return (§ 36 ods. 7).
4. **Settlement to Approve.** Back from the trip, the employee enters the
   actual times, the border crossings, the free meals of each day, the
   kilometres, and the tickets, accommodation and other costs on the *Other
   Costs* tab, each an expense with its receipt. *Submit Settlement*
   recomputes the days and sends it to the approver, who has 10 working days
   to settle it (§ 36 ods. 8). *Return for Correction* sends it back.
5. **Settled.** *Approve Settlement* turns the allowances into one approved
   expense and approves the other costs with it. They go on one approved expense report (what the company paid directly on a second one). When an advance was paid, the report clears it: accounting posts it through the clearing journal, the employee is paid what exceeds the advance, and an unused remainder is recorded with *Return Advance* on the advance's report. The printed *Vyúčtovanie
   pracovnej cesty* shows the result.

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

## The advance {#advance}

The advance uses the *Employee Advance and Clearing* module
(`hr_expense_advance_clearing`). Installing this module points its *Employee
Advance* product at account 335000 *Pohľadávky voči zamestnancom* in every
company with the Slovak chart and allows reconciliation on it; set it by hand
for a company added later. On a foreign trip the employer must give an advance
unless the employee declines it (§ 36 ods. 1), and the form says so.

With Enterprise accounting a paid advance is *In Payment* until its bank
statement line is matched, and the unused rest can be returned only after
that.

## Foreign trips {#foreign}

A foreign travel order adds the times the trip leaves and returns to Slovakia
(the border crossing, or the scheduled flight, § 16 ods. 2) and the countries it
goes to, each with its arrival time. Each calendar day then gets:

- the domestic meal allowance for the hours spent in Slovakia that day (§ 16
  ods. 1 and § 5);
- the foreign meal allowance of the country where most hours were spent that
  day, or of the better rate on a tie (§ 13 ods. 5): 25 % of the base rate up to
  6 hours abroad, 50 % up to 12 hours, the full rate above (§ 13 ods. 4);
- each free meal cuts the allowance of the part of the day where it was
  provided: at home by 25, 40 and 35 % of the domestic over-18-hour rate
  (§ 5 ods. 6), abroad by the same shares of the full foreign base rate
  (§ 13 ods. 7). Each meal has its own "abroad" tick, preset from the usual
  meal time (breakfast 08:00, lunch 12:00, dinner 18:00) against the border
  crossings; each part is cut only down to zero, and a meal at home on a day
  with no domestic allowance cuts nothing;
- optional pocket money of up to 40 % of the foreign allowance (§ 14).

The base rates of all 193 countries of opatrenie MF SR č. 401/2012 Z. z. are
shipped under Business Travel › Foreign Meal Rates, with the special rates for
mobile workers in road transport added by opatrenie č. 9/2026 Z. z. from
30 January 2026; tick "Mobile worker in road transport" on the order to use
them. An allowance set in a foreign currency is converted at the ECB or NBS
rate valid on the first day of the month the trip began (§ 36 ods. 6), and the
order refuses to compute when that rate is missing rather than guessing one.

With an own vehicle, the **Fuel** tab splits the fuel reimbursement into lines,
each with its kilometres, unit price and currency (§ 15): at home at the
Slovak receipt, abroad at the foreign receipt (an average of several is
allowed), in euro in the euro area and in the local currency elsewhere. A
foreign currency converts at the same first-of-month rate. The ministry's
worked examples split by the fuel actually used, tank by tank; either way the
lines should add up to the trip's kilometres, and the form warns when they do
not. Without lines the single unit price applies to every kilometre.

## Limits {#limits}

Days are Slovak calendar days, also abroad. Which part of the day a free meal
cuts follows professional commentary (Mzdové centrum, 2014); no ministry text
says it outright. The advance and the settlement are in euro; a foreign-currency
advance (§ 36 ods. 5) is not handled. The fuel consumption is entered with its
increase under § 7 ods. 6 already applied. The rates are maintained under
Business Travel; the shipped set starts on 1 January 2026, with the meal
allowance of oznámenie 255/2026 Z. z. from 1 December 2026, so earlier trips
need their own rates entered first. The 10-working-day deadlines follow the
employee's working schedule: public holidays count as working days unless they
are entered in it.
