---
title: CZ/SK Statutory Guardrails — Control Statement
summary: The control statement's readiness panel (KV DPH / KH) lists what the statutory checks found in its period, rule by rule, with the documents to fix.
verified: 19.0.1.0.1
family: l10n_cssk_guardrails#filing-panels
---

This module installs itself when both the statutory checks ([module:l10n_cssk_guardrails](module:l10n_cssk_guardrails)) and our control statement ([module:l10n_cssk_kv_kh_base](module:l10n_cssk_kv_kh_base): the Slovak kontrolný výkaz DPH and the Czech kontrolní hlášení) are installed. The statement's readiness panel then gains one line per check that found something in its company and period:

- domestic VAT charged to an EU business: the document lands on a domestic-supplies row it does not belong on;
- an EU supplier's bill without self-assessed VAT: it is missing from the reverse-charge rows (SK B.1, CZ A.2);
- a VAT number prefix that does not match the partner's country: those rows quote the counterparty's VAT number;
- an invoice line without a tax: it reaches no row of the statement;
- a tax that differs from the one Odoo proposes from the product and the fiscal position: the document may land on the wrong row.

The statement selects by tax configuration, not by tax tags, so the untagged-tax check does not concern it, and it carries no intra-EU supplies, so the exemption checks do not either.

Each line says how many documents or partners are concerned, quotes the first few and says how to fix them. With one record the link opens it; with more, **Open the findings** brings the period's findings up to date and opens them, grouped by rule.

### What the panel leaves out {#left-out}

- findings dismissed with a reason, as long as the data they judged has not changed;
- rules switched off for the company (**Statutory checks › Statutory check rules**), and rules not valid in the period;
- notes of the *info* kind.

### Never blocking {#advisory}

Every line is marked **Check**: the export refuses exactly what it refused before. The lines show while the statement is in progress (draft, preview, exported), not on a submitted one; a correction is filed as a new statement, where they show again.
