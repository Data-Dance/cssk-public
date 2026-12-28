---
title: Factored Vendor Bills
summary: Pay a supplier's bill to the factoring company it was assigned to, while the bill, its VAT and the payable stay with the supplier.
verified: 19.0.1.0.0
---

## What it is for {#purpose}

A supplier who sells its invoices to a factoring company (factoring, *postúpenie pohľadávky*, *postoupení pohledávky*) sends you a notice of assignment and asks you to pay into the factoring company's account from then on. Once you have the notice, paying the supplier no longer settles the debt: only payment to the factoring company does ([§ 526 ods. 1 Občianskeho zákonníka](law:sk/1964/40#paragraf-526.odsek-1); in the Czech Republic the [občanský zákoník](law:cz/2012/89) rules on *postoupení pohledávky* work the same way).

Nothing else changes. The supplier made the supply, so the supplier stays the bill's partner: the purchase VAT, the VAT return and control statement, and the payable all remain the supplier's. Only the account the money goes to is different.

Odoo on its own offers only the supplier's own bank accounts on a bill. The usual workaround, copying the factoring company's IBAN onto every supplier it factors for, hides who the account belongs to and has to be corrected in every copy when the factoring company changes it. This module records the factoring where it belongs instead.

It depends on Odoo's `account` only.

## Setting it up {#setup}

1. Open the factoring company as a contact and tick **Factoring Company** on its *Invoicing* (Sales & Purchase) tab. Add its bank account to it, and mark the account as trusted if your payments require that.
2. Optionally, on a supplier that factors all its invoices, set **Factored By** to the factoring company and **Factored Since** to the date from the notice. New bills from that supplier then start as factored.

## On the bill {#bill}

A vendor bill has a **Factored** checkbox next to the recipient bank account.

- Ticked, the bill asks for the **Factoring Company**, and the recipient bank account is chosen from that company's accounts instead of the supplier's.
- A blue banner on a factored bill says whom to pay and into which account.
- A bill from a supplier with a *Factored By* default starts ticked, if the bill date is not before *Factored Since*. You can untick it on any single bill the supplier did not assign, and tick it on a single bill of a supplier who has no default.
- Changing the supplier's default never touches existing bills: each bill keeps what it was confirmed with.
- A duplicated bill keeps its factoring, as it keeps its recipient account.

Credit notes and customer invoices are not affected.

## What is checked {#checks}

- A factored bill **cannot be confirmed** without a factoring company, or with a recipient account that does not belong to its factoring company. The same applies when the account of a confirmed factored bill is changed, and the factoring of a confirmed bill can only be changed after resetting it to draft.
- A bill whose recipient account belongs neither to the supplier nor to its factoring company shows a **yellow warning** with the account holder. If the supplier assigned the bill, mark it as factored; otherwise check the account before paying: a changed IBAN on an invoice is a known fraud.

## Paying {#paying}

- **Register Payment** proposes the bill's own account, so a factored bill is paid to the factoring company. The payment's partner is still the supplier, and its reference is the supplier's invoice number, which is what the factoring company matches on.
- Paying several bills of one supplier together keeps factored and unfactored bills in separate payments, because they go to different accounts.
- On a payment entered by hand, any factoring company's account can be chosen for a supplier as well as the supplier's own.
- Payment orders and batch payments take the account from the bill or the payment, so they follow the same rule.

## With AI extraction {#ai}

With [AI extraction](module:account_invoice_ai_extract), a bill whose document prints an account of a factoring company is marked as factored to that company automatically. The account is not copied onto the supplier, and it is never used to recognise the supplier. If a supplier's bill is factored by default but its document prints none of the factoring company's accounts, the bill keeps the factoring company's account and the chatter asks you to check whether this invoice was assigned.

## Good to know {#notes}

- **Czech Republic:** paying a VAT payer by transfer to an account other than its own account published by the tax administrator is one of the grounds on which the recipient may be liable for the supplier's unpaid VAT ([§ 109 ZDPH](law:cz/2004/235#p109)). A factoring company's account is not the supplier's published account, so keep the notice of assignment with the bill and agree the practice with your accountant.
- Attach the notice of assignment to the supplier or to the bill; the module does not ask for it.
