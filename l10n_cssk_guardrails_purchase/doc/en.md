---
title: CZ/SK Statutory Guardrails — Purchase
summary: Warns on a vendor bill that bills more than was received on its purchase order, or at another price than ordered, and says what to check.
verified: 19.0.1.0.0
family: l10n_cssk_guardrails#purchase
---

This module installs itself when both the statutory checks ([module:l10n_cssk_guardrails](module:l10n_cssk_guardrails)) and Purchase with Inventory (`purchase_stock`) are installed. It adds two accounting checks for vendor bills created from a purchase order. Both show on the bill's warning once the company switches **Statutory warnings on documents** on, and in the period sweep.

### Billed quantity not received {#bill-qty-not-received}

A bill line for goods whose purchase order line has been billed for more than was received. In the accountant's words: after matching the purchase order with the bill, the quantity and the amounts do not reach the bill, because the goods have not been received.

Quantities are compared in the order line's unit of measure, for this bill and the order line's earlier bills together, so the bill that goes over is the one reported. Services, and order lines whose received quantity is entered by hand, are left alone.

What to check:

- **Inventory**: has the receipt been validated? Validate it with the quantities actually received.
- If less was delivered than billed, the bill should carry only the received quantity: reset it to draft and correct the quantity, or ask the supplier for a credit note.
- **Product › Purchase › Control Policy**: with *On received quantities* Odoo proposes on the bill only what has been received.

### Billed price differs from the purchase order {#bill-price-not-po}

A bill line whose unit price after discount differs from its purchase order line's by more than the currency's rounding. The order's price is converted to the bill's unit of measure. A bill in another currency than the order is left alone.

What to check: which price is right? If the supplier's, correct the purchase order (and the vendor pricelist on the product, for the next orders) and create the bill from the order again. If the order's, ask the supplier for a corrected invoice or a credit note.

These checks make the books and the stock valuation wrong, not a VAT filing, so no filing readiness panel lists them.

Where Odoo Enterprise's 3-way match (*Release to Pay*) is installed, both checks follow its verdict on each bill line instead: see [module:l10n_cssk_guardrails_3way_match](module:l10n_cssk_guardrails_3way_match).
