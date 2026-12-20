=========
Changelog
=========

[18.0.2.1.0] — 2026-11-26
-------------------------

Added
~~~~~

Brought over from 19.0.2.0.0; with 18.0.1.2.0 this is the 19.0.2.1.0 state.

- **Two-step process**, as zákon 283/2002 Z. z. has it: the order is
  submitted and approved before the trip (§ 3), and the settlement is
  submitted and approved after it (§ 36). States Draft, To Approve,
  Approved, Settlement to Approve, Settled, Refused, Cancelled; the planned
  times and who approved and settled, and when, are kept. Orders already
  in the database keep their state (draft, approved, settled).
- **Access rules**: an employee sees their own orders, an approver the ones
  to approve and the team's, an expense officer all. The approver is
  resolved like the expense approver; nobody approves their own trip.
  Activities for the approver and, with the 10-working-day deadlines of
  § 36 ods. 7 a 8, for the employee and the approver.
- **Advance**: approving the order creates an approved employee advance
  (``hr_expense_advance_clearing``, account 335000 on the Slovak chart;
  the upgrade sets the account where the product has none). The settlement
  clears it, and the unused part is returned with Return Advance.
- **Other costs** (tickets, accommodation, parking) as expenses on the
  order, with their receipts, approved with the settlement.
- Printed **Cestovný príkaz** and **Vyúčtovanie pracovnej cesty**.

Differences from 19.0
~~~~~~~~~~~~~~~~~~~~~

Odoo 18 approves, posts and pays an expense *report*, and
``hr_expense_advance_clearing`` 18.0 keeps the advance and its clearing on
the report, so:

- The advance is an expense on a report of its own, approved with the
  order. The settlement puts the allowances and the costs the employee
  paid on one approved report, which clears the advance; costs the company
  paid directly go on a second report, since a report cannot mix the two.
- The *Expenses* button of the order opens those reports: posting, paying
  and *Return Advance* are done there.
- *Advance status* is read off the report. A report is "done" in Odoo 18
  as soon as anything was paid on it; an advance paid in part still reads
  Posted and the settlement waits for the rest.
- A cost of an order cannot be put on a report by hand (*Create Report*,
  or adding it to an existing report).
- An employee cannot reset a report that belongs to a travel order; Odoo
  18 lets them reset their own report in any state, which 19.0 does not.

[18.0.1.2.0] — 2026-11-10
-------------------------

Changed
~~~~~~~

- Ported from 19.0.2.1.0: each free meal has its own "abroad" tick instead
  of one per day, so each meal cuts the part of the day where it was
  provided (§ 5 ods. 6, § 13 ods. 7, § 16 ods. 1), each only down to zero.
  The migration copies the old per-day switch to all three meals; amounts
  do not change.

Added
~~~~~

- Ported from 19.0.2.1.0: fuel lines (§ 15) with kilometres, unit price and
  currency per part of the trip, converted at the first-of-month rate of
  § 36 ods. 6, with a warning when they do not add up to the trip.

[18.0.1.1.0] — 2026-11-10
-------------------------

Added
~~~~~

- Ported from 19.0.1.1.0: vehicle logbook, domestic and foreign travel
  orders and settlement through Expenses. Domestic meals, kilometre and
  fuel reimbursement (§§ 5, 7 zákona 283/2002 Z. z.) with the rates from
  1. 1. 2026; foreign trips with border times, countries visited, the
  domestic allowance for the hours in Slovakia (§ 16), the foreign
  allowance of the decisive country (§ 13 ods. 4, 5, 7), optional pocket
  money (§ 14) and conversion at the rate of the first day of the month
  the trip began (§ 36 ods. 6). Ships the base rates of opatrenie MF SR
  č. 401/2012 Z. z. for 193 countries and the road-transport rates of
  č. 9/2026 Z. z. from 30. 1. 2026.
