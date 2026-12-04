---
title: Incoming Bill Check
summary: Vendor bills that arrive by e-mail, as an e-invoice or through AI extraction wait for a person to check them before they are posted.
verified: 19.0.1.0.0
---

## What it is for {#purpose}

A vendor bill that somebody types in has been looked at by the person typing it. A bill that arrives by itself has not: it came through the bills e-mail address, as a Peppol e-invoice, or was read from a PDF by AI extraction, and what it says about the supplier, the due date, the bank account and the total is whatever the sender or the reader put there.

This module marks every such bill **To Check** and keeps it marked until somebody has compared it with the document. It adds nothing to bills entered by hand.

It depends on Odoo's `account` only, so it works on Community and Enterprise and without the rest of the Czech/Slovak localization.

## Which bills are marked {#channels}

| Arrived through | When |
|---|---|
| E-mail | the bill was created by a message sent to a purchase journal's e-mail alias |
| E-invoice (Peppol) | the bill was created from a received Peppol document, by [our Peppol modules](module:edi_base_peppol) or by Odoo's own Peppol |
| AI extraction | [AI extraction](module:account_invoice_ai_extract) filled the bill in, including a bill you uploaded yourself |

A bill that came by e-mail and was then read by AI extraction stays *E-mail*. If AI extraction reads a bill again after somebody checked it, the bill is marked again, because the reading replaced the lines that person looked at.

Customer invoices are never marked, and neither is a bill you create or upload by hand without AI extraction.

## Checking a bill {#checking}

A marked bill shows a yellow banner above the form with how it arrived and the points worth a look:

- **the supplier was not recognised**, or this is the **first bill** from the supplier;
- the **bank account is new for the supplier**: it is on none of their earlier posted bills and nobody has marked it as trusted. A changed bank account on an otherwise ordinary invoice is the usual shape of invoice fraud, so confirm it with the supplier through a contact you already have, not through the one on the invoice;
- the **due date has passed**, differs from the date the **document itself states** (e-invoices), or differs from what the **supplier's payment terms** give;
- the **total the document states** differs from the total of the bill's lines (e-invoices and AI extraction);
- the bill has **no lines**, or lines **without a tax**.

A duplicate supplier reference is reported by Odoo's own banner, as on any bill.

Correct what needs correcting, then do one of three things; each removes the mark:

- **Mark as Checked** leaves the bill in draft for whoever posts it;
- **Confirm** posts it;
- **Cancel** cancels it.

Who removed the mark, and when, is in the bill's history. Resetting a posted bill to draft does not mark it again.

## Finding the bills to check {#finding}

- The purchase journal's card on the Accounting dashboard shows **N To Check**; the link opens them.
- The bills list has the filters **To Check** and **Arrived Automatically**, and can be grouped by **Arrived Through**.
- The columns *To Check* and *Arrived Through* can be switched on in the list.

## Automatic posting {#autopost}

Odoo can post a supplier's bills by itself (*Auto-post bills* on the contact set to *Always*). A marked bill is **not** posted that way: posting removes the mark, so the bill would be booked without anybody having seen it. The bill says so in its history, and is posted the ordinary way once checked.

## Limitations {#limitations}

- The points in the banner are prompts, not a verification. A bill with no points still has to be compared with the document.
- The document's own total and due date are read from UBL and CII e-invoices and from AI extraction. For a PDF that arrived by e-mail and was not read by AI extraction there is nothing to compare with.
- The mark is removed for the whole bill by one person; there is no second approval step. Odoo's own *Review* of posted entries is separate and still available.
