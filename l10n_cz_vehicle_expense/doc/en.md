---
title: CZ Selected Passenger Car — VAT and Depreciation Limits
summary: The 420 000 Kč cap on the input VAT of a category M1 passenger car and its technical improvements (§ 72 odst. 3 and 4 of the VAT Act) as purchase taxes that split each bill, and the 2 000 000 Kč cap on its tax depreciation (§ 30e of the Income Tax Act) handed to the depreciation register.
verified: 19.0.1.3.0
---

## What it is for {#purpose}

Since 1 January 2024 a passenger car that is a long-term asset is limited
twice in Czech tax law, and neither limit is a percentage a tax could
simply carry:

- **VAT.** The input VAT of the acquisition counts only up to
  **420 000 Kč**, and every later technical improvement of the same car
  shares that one limit.
- **Income tax.** Only the share of the tax depreciation that
  **2 000 000 Kč** bears to the entry price is a tax expense.

The module adds purchase taxes for such a car. On each bill they deduct
what is left of the car's limit and put the rest of the VAT into the cost
of the car, and the VAT return and the kontrolní hlášení report the bill
the way the tax administration asks: base in full, tax up to the limit. It
also gives the tax depreciation register its 2 000 000 Kč limit.

It is for Czech VAT payers who buy or improve passenger cars. A car bought
for resale, an operating lease taken as a lessee and any vehicle that is
not category M1 are not limited; use the ordinary taxes there.

## Legal background {#legal}

- **[§ 72 odst. 3 of the VAT Act](law:cz/2004/235).** On the acquisition
  of a *vybraný osobní automobil* that is the payer's long-term asset, the
  input VAT is taken as 420 000 Kč where the VAT charged is at least that
  much, and as the VAT charged otherwise.
- **§ 72 odst. 4.** For a technical improvement the VAT charged on the
  acquisition and on the earlier improvements is added up: nothing where
  that sum already reaches 420 000 Kč, the whole VAT where the sum
  including this improvement stays within the limit, and the VAT less the
  excess where this improvement crosses it.
- **§ 72 odst. 10.** A *vybraný osobní automobil* is a vehicle of category
  M1 that is not an ambulance or a hearse, was not acquired to run road
  transport under a concession (a taxi), and since 2025 is not a sports
  vehicle.
- **How it is reported.** The General Financial Directorate's information
  on the rule (č. j. 2032/24/7100-30116-010207, bod 8) puts the **base in
  full and the deduction up to the limit** in part IV of the return, and
  says the kontrolní hlášení carries the same in B.2. Its example: a car
  for 10 000 000 Kč with 2 100 000 Kč of VAT is on ř. 40 as base
  10 000 000 and tax 420 000, and the same on ř. 47.
- **Financial lease.** The limit applies to the lessee, for whom the car
  is a long-term asset; under an operating lease it applies to the lessor
  and the lessee's VAT on the rent is not limited (the same information,
  bod 6).
- **[§ 30e of the Income Tax Act](law:cz/1992/586).** Of the depreciation
  of a category M1 vehicle only the share 2 000 000 Kč / entry price is a
  tax expense; a technical improvement resets both figures as odst. 3
  describes.

## Setting it up {#setup}

Installing the module creates five purchase taxes in every company that uses
the Czech chart, and a company that loads the chart later gets them then:

| Tax | For |
|---|---|
| 21% G M1 (§ 72 odst. 3) | a car bought in the Czech Republic |
| 21% EU G M1 (§ 72 odst. 3) | a car acquired from another member state, self-assessed |
| 21% EX G M1 (§ 72 odst. 3) | an imported car, the tax assessed in the return (§ 23 odst. 3) |
| 21% Vehicle M1 (§ 72 odst. 3) | a new car acquired from a person not registered for VAT in another member state (§ 19), self-assessed on ř. 9 |
| 21% EX G.Custom M1 (§ 72 odst. 3) | an import whose tax the customs office assessed; the tax is owed to the office and deducted on ř. 42 |

Each of the first three is a copy of the long-term asset tax of
[module:l10n_cz_vat_return](module:l10n_cz_vat_return) for the same
purchase, so it reports on the same rows (ř. 40 or ř. 43, and ř. 47), with
one more leg for the VAT that is not deducted. The *Intra-Community* fiscal
position turns the first into the second and the *Extra-Community* one
turns it into the third. The last two are the second and the first with
the rows of their own acquisition, and no fiscal position leads to them:
pick them by hand. Do not change the legs.

Where the tax depreciation register
([module:account_asset_tax](module:account_asset_tax)) is installed and the
company has no *Tax Vehicle Depreciation Cap*, it is set to 2 000 000 Kč. A
cap already set is left as it is.

## Buying a car {#acquisition}

On the vendor bill put the car on a line booked to the asset's acquisition
account and choose **21% G M1 (§ 72 odst. 3)**. The bill's total and the
supplier's balance are those of the supplier's document. What changes is
where the VAT goes:

- up to 420 000 Kč to the input VAT account, deducted;
- the rest to the account of the bill line, as part of the cost of the car.

A bill for 10 000 000 Kč + 2 100 000 Kč deducts 420 000 Kč and adds
1 680 000 Kč to the car. A bill under the limit deducts everything and
looks like any other. Several lines with the tax on one bill share the
limit, and a discount line lowers the VAT the limit is measured against.

The VAT that is not deducted is part of the entry price, so it is in the
value the asset is created with and the § 30e share is computed on it.

## Technical improvements: one limit per car {#improvements}

Later bills need to know what the earlier ones used. Create the car under
*Accounting → Vendors → Vybrané osobní automobily (§ 72)* (a name is
enough: plate, VIN, model) and set it on every bill of the car, under
*Other Info → Vybraný osobní automobil*, the acquisition included.

Each bill then deducts what the car's posted bills left of 420 000 Kč,
counted from the VAT **charged** on them, as odst. 4 says: a car bought
with 630 000 Kč of VAT has used the limit although it deducted 420 000. The
examples of the information:

| Acquisition (VAT) | Improvement (VAT) | Deducted on the improvement |
|---|---|---|
| 2 000 000 (420 000) | 400 000 (84 000) | 0 |
| 1 000 000 (210 000) | 400 000 (84 000), then 500 000 (105 000) | 84 000, then 105 000; 21 000 is left |
| 1 500 000 (315 000) | 700 000 (147 000) | 105 000 |

The car's form shows the VAT charged, the deduction and what is left.

A bill without a car is capped on its own, which is right for a car with
one bill. A **credit note** gives deduction back only as far as the car's
VAT falls under the limit; without the car it gives back its whole VAT up
to the limit, so a credit note of a car bought over the limit needs the
car.

**When the split goes stale.** The split is made when the bill is computed.
If another bill of the car is posted before this one, or the car is set
afterwards, posting is refused; **Přepočítat limit § 72** on the bill
computes it again (setting the car does that by itself). A posted bill of a
car cannot be reset to draft while later bills of the car are posted: reset
those first.

## In the return and the kontrolní hlášení {#reporting}

- **DPHDP3:** the base in full and the deducted tax on ř. 40 (ř. 43 for an
  acquisition from another member state and for an import) and on ř. 47.
  The self-assessed tax stays in full on ř. 3, ř. 7 or ř. 9. An import the
  customs office assessed has its base in full and the deducted tax on
  ř. 42 and ř. 47, and is not in the kontrolní hlášení.
- **Kontrolní hlášení:** the bill is a B.2 row with the base in full and
  the tax up to the limit.
- A bill that deducts nothing, because the limit was used up, carries no
  base on those rows and is no B.2 row.
- **An overdue car bill** ([§ 74b](module:l10n_cz_vat_return#par74b)): the
  correction gives up the part of the unpaid VAT the bill deducted, in the
  bill's own ratio, not the whole VAT of the unpaid part.
- **DPPO:** the depreciation register computes the car's tax board on
  2 000 000 Kč where *Apply Vehicle Depreciation Cap* is ticked on the
  asset; see [the register](module:account_asset_tax#usage).

## From 2027: the limit is repealed {#repeal-2027}

Act No. 180/2026 Sb. (part three, point 9) repeals § 72 odst. 3, 4 and 10
from **1 January 2027**. The 2 000 000 Kč depreciation limit of § 30e of the
Income Tax Act stays: the same act does not touch it. The module follows the
act's transitional provisions (§ 33 odst. 4 to 6) by two dates on each bill:
the day the supply was made and the day the car, or the technical
improvement the bill is for, was made fit for use (*Uvedeno do stavu
způsobilého k užívání*, on the *Other Info* tab next to the car).

- **A supply made from 1 January 2027** is deducted in full. It is outside
  the repealed paragraphs and uses none of the car's limit.
- **A supply made from 1 January 2024 for a car or improvement made usable
  from 1 January 2027** is deducted in full as well (§ 33 odst. 5): an
  advance paid in 2026 for a car delivered in 2027, for instance. Enter the
  day it became usable before posting.
- **A car or improvement made usable before 2027** stays in the limit for
  what was deducted under it, and a later change of the deduction, such as
  a credit note in 2027, takes the limit into account (§ 33 odst. 4).
- Left empty, the day of use is taken to be the day of the supply.

**Raising a deduction claimed under the limit (§ 33 odst. 6).** A bill that
lost VAT to the limit before 2027 for a car or improvement made usable
from 1 January 2027 may have its deduction raised to the full VAT, in a
dodatečné přiznání for the period of the original deduction, **by
31 January 2027**. Enter the day of use on the posted bill: it then shows a
warning and is listed under the filter *Navýšení odpočtu u automobilu*. The
bill itself does not change. Book the VAT that went into the cost of the
car back to 343 and file the dodatečné přiznání yourself.

## Limitations {#limitations}

- **Which vehicle is limited is your decision.** The module does not know
  the category of a vehicle, the exceptions of § 72 odst. 10 or whether a
  lease is financial; it limits the bills you put the car taxes on.
- **The 21 % rate only**: no supply of a car or of its technical
  improvement carries the reduced rate. At home, from another member state
  and imported. A service from abroad and a domestic reverse charge have
  no car tax.
- **The base of an import is yours to enter.** The tax of an import is
  counted from the customs value with the duty, not from the price on the
  supplier's invoice; put the import car tax on the document where you
  book that base. On a document of the customs office, where only the tax
  is owed, enter the base with *21% EX G.Custom M1* and take it off again
  with a second line of the same account without a tax.
- **No proportional or reduced deduction.** A car used partly outside the
  business (§ 75) is reported with a proportional base, and a payer with a
  coefficient (§ 76) deducts less still; neither is computed. Nor is the
  correction of § 77a for a car that becomes a long-term asset later
  (ř. 45; repealed from 2027, but still owed for a car acquired before
  under § 33 odst. 7 of Act No. 180/2026 Sb.).
- **One car per bill.** A bill for two limited cars would give them one
  limit; enter them as two bills.
- **Bills are counted as posted, not by date.** A bill entered late for an
  earlier improvement takes what the later ones left.
- **Not reporting a bill that deducts nothing** is our reading of the
  information, which describes a deduction lower than the VAT charged.
- **Advance payments** for a car are bills of the car like any other: set
  the car on them.
