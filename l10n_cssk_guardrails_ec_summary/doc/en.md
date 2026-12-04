---
title: CZ/SK Statutory Guardrails — EC Sales List
summary: Why isn't this invoice in my EC sales list? Lists the period's documents that look intra-EU but are missing from the statement, or sit on a wrong row, each with its reason.
verified: 19.0.1.3.0
family: l10n_cssk_guardrails#adapters
---

Our EC sales list ([module:l10n_cssk_ec_summary_base](module:l10n_cssk_ec_summary_base)) reports a line only when its tax carries an **EC sales list code**. A sale that looks intra-EU but whose taxes have no code is left out silently, and the statement comes out short or empty. This module installs itself with the EC sales list and adds two rules to the statutory checks, plus a **Documents with issues** button on the statement form. The button runs both rules for the statement's period and opens the findings. The period is the statement's own, so the documents judged are exactly the ones the statement considers.

### Not in the EC sales list {#ec-not-in-statement}

A sale to a customer in another member state, or to one quoting a VAT number of one, with lines the statement leaves out. Each line has its reason:

- a 0 % tax without an EC sales list code (the usual setup gap);
- VAT charged to a customer quoting a foreign EU VAT number;
- no tax at all.

VAT charged to a customer without a VAT number is a consumer sale, rightly not listed, and is not reported. A supply exempt under a domestic exemption is legitimately 0 % and not listed; dismiss it with that reason.

### Wrong row in the EC sales list {#ec-row-wrong}

A document the statement does include, on a row that will be wrong or blocked:

- the customer has no VAT number, so the export's VIES check refuses the whole statement;
- the customer has no country;
- the customer is domestic or outside the EU.

### On the readiness panel {#panel}

The statement's readiness panel also lists, one line per rule, what the statutory checks concerning the EC sales list find in its period: the two rules above, intra-EU 0 % goods without a valid VAT number, the customers' VAT numbers (prefix against country, not confirmed in VIES, no country) and fiscal positions in the wrong order. A partner the period only bought from is not listed. Dismissed findings and rules switched off for the company are left out, every line is advisory, and nothing shows on a submitted statement. **Open the findings** opens the period's findings grouped by rule.
