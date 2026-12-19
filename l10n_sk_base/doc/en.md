---
title: Slovak Base Localization (DIČ)
summary: Brings in Odoo's own Slovak DIČ field and carries a DIČ kept in older fields over to it, so every Slovak module reads one number.
verified: 19.0.3.0.0
---

## What it is for {#purpose}

A Slovak business has up to three identifiers, and they are different
numbers:

| Identifier | Meaning | Field in Odoo |
|---|---|---|
| **IČO** | *identifikačné číslo organizácie*, company registry number | *Company ID* (`company_registry`) |
| **DIČ** | *daňové identifikačné číslo*, tax identification number assigned on registration for income tax, ten digits | **DIČ** |
| **IČ DPH** | *identifikačné číslo pre daň*, VAT number, usually `SK` followed by the DIČ | *Tax ID* / VAT (`vat`) |

Someone registered for income tax but not for VAT has a DIČ and **no IČ DPH**,
which is why the DIČ needs a field of its own.

Since December 2026 Odoo has that field itself, in its *Slovak - E-Invoicing
(Peppol)* module (`l10n_sk_peppol`): a **DIČ** on every contact, and the
company's **DIČ** as the same value on its own contact. This module used to
add both and now installs Odoo's module instead, so that all our Slovak modules
read the one field Odoo's Peppol uses as well: the Slovak invoice layout prints
it, and the income-tax returns, financial statements, payroll declarations and
other Slovak returns put it into their XML. With
[module:partner_autocomplete_orsf_sk](module:partner_autocomplete_orsf_sk) it
is filled from the state registers.

The Czech Republic needs no such field: there *DIČ* is the VAT number, which
Odoo's VAT field already holds.

## Legal background {#legal}

The tax administrator assigns the DIČ when a taxable person registers, and the
person must quote it in all dealings with the administrator —
[§ 67 ods. 7 of the Tax Procedure Code No. 563/2009 Z. z.](law:sk/2009/563#paragraf-67.odsek-7).

## Where to enter it {#usage}

- **Contacts.** On a contact whose country is Slovakia, the **DIČ** field
  appears next to the VAT number. It belongs to the company, not to its
  individual contact persons: a person under a company shows and uses the
  company's DIČ, the same way Odoo treats the VAT number.
- **Your company.** *Settings → Companies → your company*: the **DIČ** field,
  shown when the company's country is Slovakia. It is the DIČ of the company's
  own contact, so entering it in either place changes both.

**Odoo fills an empty DIČ from the IČ DPH**, the VAT number without its `SK`.
That is right for almost every VAT payer, but check the number where it
matters — on your own company, and on contacts you invoice through Peppol,
where the DIČ is the address the invoice is delivered to. A DIČ you enter is
never replaced.

The field is not validated; type the ten digits as issued.

## Upgrading {#upgrade}

Upgrading this module installs Odoo's `l10n_sk_peppol`, which needs Odoo 19.0
from 4 December 2026 or later; pull the Odoo source first. The DIČ values
already recorded stay where they are, because Odoo's field has the same name
as ours had.

On a first installation the module also collects a DIČ kept in older places —
the shared field of the old CZ/SK core, or the company field that some Slovak
payroll modules kept on their own — and moves it to the DIČ field. It replaces
an empty DIČ, or one Odoo has just filled from the IČ DPH; a value entered by
hand is never overwritten. Nothing needs to be done by hand.

## Limitations {#limitations}

- No format check: the DIČ is not checked for length, digits or agreement
  with the IČ DPH.
- The field is shown only for contacts and companies whose country is
  Slovakia.
- Odoo's own Slovak translation labels the VAT number field *DIČ* on some
  screens. Do not confuse it with this field: the VAT field holds the IČ DPH
  with the `SK` prefix.
