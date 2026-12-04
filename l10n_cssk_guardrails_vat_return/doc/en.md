---
title: CZ/SK Statutory Guardrails — VAT Return
summary: The VAT return's readiness panel lists what the statutory checks found in its period, rule by rule, with the documents to fix.
verified: 19.0.1.0.1
family: l10n_cssk_guardrails#filing-panels
---

This module installs itself when both the statutory checks ([module:l10n_cssk_guardrails](module:l10n_cssk_guardrails)) and our VAT return ([module:l10n_cssk_vat_return_base](module:l10n_cssk_vat_return_base)) are installed. The return's readiness panel then gains one line per check that found something in the return's company and period:

- domestic VAT charged to an EU business;
- intra-EU 0 % goods without a valid VAT number;
- an EU partner without a country;
- an EU supplier's bill without self-assessed VAT;
- a tax without tax tags (unless the return's own check already names that tax);
- fiscal positions in the wrong order;
- an invoice line without a tax, and a tax that differs from the one Odoo proposes from the product and the fiscal position.

Each line says how many documents (partners, taxes, …) are concerned, quotes the first few and says how to fix them. With one record the link opens it; with more, **Open the findings** brings the period's findings up to date and opens them, grouped by rule, where each can be fixed or dismissed with a reason.

### What the panel leaves out {#left-out}

- findings dismissed with a reason, as long as the data they judged has not changed;
- rules switched off for the company (**Statutory checks › Statutory check rules**), and rules not valid in the period;
- notes of the *info* kind (for example, no VIES check runs in the database at all).

### Never blocking {#advisory}

Every line is marked **Check**. The export refuses exactly what it refused before; the statutory checks inform, they do not decide. The lines show while the return is in progress (draft, preview, exported). A submitted return's period is locked, so its documents are corrected by a supplementary return, where the lines show again.
