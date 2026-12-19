---
title: SK Statutory Payments
summary: Slovak recognition rules for tax, social and health insurance, wage and transaction-tax payments on bank statements.
verified: 19.0.1.0.0
---

## What it is for {#purpose}

The Slovak rules for [CZ/SK Statutory Payments](module:l10n_cssk_statutory_payment):
how a Slovak bank line shows that it pays a tax, social or health insurance,
wages or the financial transaction tax, which period it pays, and whether it
can be booked without anyone looking.

## Taxes: the account names the tax {#taxes}

A tax is paid to the taxpayer's own account at the Štátna pokladnica (bank
code 8180). The account number is a six-digit **prefix that names the tax**
followed by the ten-digit **osobný účet daňovníka (OÚD)**
([vyhláška č. 378/2011 Z. z.](law:sk/2011/378)):

| Prefix | Tax | Type |
|---|---|---|
| 500240 | daň z pridanej hodnoty | VAT |
| 500259 | preddavky na daň zo závislej činnosti | Wage tax advances |
| 500267 | daň vyberaná zrážkou | Withholding tax |
| 500224, 500232 | daň z príjmov právnických osôb | Income tax |
| 500208, 500216 | daň z príjmov fyzických osôb | Income tax |
| 501120, 501139 | zabezpečenie dane (§ 44) | Tax security (§ 44) |
| 501163 | daň z motorových vozidiel | Road tax |
| 501403 | daň z finančných transakcií | Financial transaction tax |
| 501219, 501382, 501390, 501411 | daň z poistenia, osobitný odvod, daň zo sladených nápojov, dorovnávacia daň | Other taxes (suggested, not booked automatically) |

The **variable symbol** gives the period, not the tax: `1100` (an advance or
a security), `1700` (a tax from a return, or withheld) or `8100` (an advance
paid by the employee) followed by `MMRRRR`, where MM is a month (01–12), a
quarter (41–44) or the whole year (00, 99). VAT for June, a wage-tax advance
for June and a road-tax advance for June all carry `1100062026`; only the
account prefix tells them apart, which is why these rules look at the account.

**Someone else's tax.** The ten digits after the prefix name the taxpayer. Set
the company's own OÚD in **Accounting → Settings → Bank & Cash** and a tax
paid to another taxpayer's account (the owner's personal income tax paid from
the company's account, say) is still recognised but never booked
automatically, since it is not the company's tax.

## Social and health insurance {#insurance}

- **Sociálna poisťovňa** ([zákon č. 461/2003 Z. z.](law:sk/2003/461)): an
  account at the Štátna pokladnica with constant symbol `3118` (`3114` when
  paying on a decision); the specific symbol carries the period `MMRRRR`.
  Constant symbol `1118` is a penalty, recognised as *Penalties and default
  interest* and never booked automatically.
- **Health insurers** ([zákon č. 580/2004 Z. z.](law:sk/2004/580)): VšZP,
  Dôvera and Union by name at the Štátna pokladnica; the specific symbol
  carries the period.

## Wages and the transaction tax {#other}

- **Wages**: constant symbol `0038` or `0138`, the Czechoslovak banking
  convention for a wage transfer (a convention, not a statute: as reliable as
  the payroll that set it); payroll software usually puts the month in the
  variable symbol as `0000MMRRRR`.
- **Daň z finančných transakcií** withheld by the bank
  ([zákon č. 279/2024 Z. z.](law:sk/2024/279)): variable symbol `999`,
  constant symbol `8148`, specific symbol `RRRRMM`, or the bank's own label
  "Transakčná daň …". Booked as an expense (538), not a liability.

## Suggestions only {#suggestions}

These rules give a type but never book by themselves, because a name or a
word is not proof:

- a payee named Sociálna poisťovňa, a health insurer or the Finančná správa
  without its account (older statements often carry no counterparty account);
- "Cestná daň" or "daň z motorových vozidiel" in the label;
- a bank fee ("Poplatok …", "Vedenie účtu …") with no counterparty account;
- a payment to an employee's bank account (it may be an expense
  reimbursement, not a wage) or "mzda" / "výplata" in the label.

Select them under **Statutory payments**, check, and use **Book statutory
payments**.
