=========
Changelog
=========

All notable changes to **l10n_cssk_guardrails** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.7.0] — 2026-12-21
-------------------------

Added
~~~~~

- Rule ``BILL_SUPPLY_OTHER_MONTH``: a vendor bill or refund whose accounting
  date is in a later month than its taxable supply date (or than the bill
  date, when none is entered), so that the ledger shows the cost in the wrong
  month. Nothing is changed on the bill: the accounting date also decides the
  period of the VAT deduction unless the company is set otherwise. Once the
  month of the supply is locked, the finding is information only. On the
  document banner (by the owner's decision; its false positives have not been
  measured) and in the period sweep.

[19.0.1.6.1] — 2026-12-20
-------------------------

Fixed
~~~~~

- A stored ``SUPPLY_DATE_MISMATCH`` finding follows the document at once when
  a delivery date or a declared VAT period is entered or the invoice is sent.
  The warning on the invoice was already right, but the finding in the list
  stayed an open warning until the next sweep or a change of another date.

[19.0.1.6.0] — 2026-12-19
-------------------------

Added
~~~~~

- Rule ``SUPPLY_DATE_MISMATCH``: a customer invoice or credit note whose
  taxable supply date falls in another month than the invoice date, or differs
  from the delivery date. It also finds the Czech documents on which
  ``l10n_cz`` filled in today's date although the invoice date is earlier.
  Supplies of the previous month invoiced within 15 days are listed as
  information only. In the period sweep, on the readiness panels of the VAT
  return and the control statement, and on the document banner (by the owner's
  decision; its false positives have not been measured yet).
- The same rule questions a customer invoice dated in the first days of a
  month when nothing shows that its taxable supply date was considered: the
  supply may belong to the previous month. The number of days is a company
  setting (**Supply of the previous month**, 5 by default, 0 switches it off).
  Dismissing it on the draft holds after posting.

[19.0.1.5.1] — 2026-12-10
-------------------------

Fixed
~~~~~

- ``SALE_DOMESTIC_VAT_EU`` names the cause when a delivery address made the
  document domestic. Odoo takes the fiscal position from the delivery
  address, so a delivery contact in the home country under a customer of
  another member state gives every document to that customer the domestic
  position and domestic VAT. The customer's own record is right in every
  field, so the finding showed nothing to correct. It now names the delivery
  address and the fiscal position the document got, and asks whether the
  customer has a fixed establishment there. Found at a customer, where
  service sites had been filed as delivery addresses.
- The ``.pot`` catalogue was missing the 19.0.1.5.0 messages; re-exported.

[19.0.1.5.0] — 2026-12-05
-------------------------

Suppliers who are not VAT payers.

Added
~~~~~

- ``BILL_VAT_FROM_NON_PAYER`` (VAT, banner): a bill that deducts VAT from a
  supplier who is not a VAT payer, either under a fiscal position marked
  **Partner not a VAT payer** (``l10n_cssk_core``) or with the state register
  (``l10n_cssk_registry_verify``) showing no VAT registration. Only the VAT a
  payer charged can be deducted (SK § 49 ods. 1, § 51 ods. 1 písm. a) ZDPH;
  CZ § 72 odst. 1, § 73 odst. 1 ZDPH). Error under the position, warning on
  the register's word alone. A self-assessed tax is left alone.
- ``BILL_NON_PAYER_FPOS_VAT_PAYER`` (VAT, banner): a bill under the non-payer
  position from a supplier with a VAT number, or whom the register showed as
  registered: the VAT on it is not deducted. For a Czech contact only the register
  counts, since a Czech neplátce holds a DIČ in the VAT field as well.

Changed
~~~~~~~

- ``LINE_NO_TAX`` leaves alone the bill of a supplier the data marks as not a
  VAT payer (the non-payer position, or the register): such a supplier has no
  VAT to charge, so no line of the bill has a different answer. The rule
  itself never reads a missing VAT number as "not a payer"; the automatic
  non-payer position (``l10n_sk_vat_return``) does, for a contact without one. Its "What to check" gains a step for this
  case.
- ``FPOS_ORDER`` knows that a non-payer position matches only contacts
  without a VAT number, so placing it before the domestic position (which it
  must be) is not reported as shadowing it.

Both modules are soft dependencies, read through ``_fields``: without them
nothing changes.

[19.0.1.4.1] — 2026-12-04
-------------------------

Fixed
~~~~~

- ``LINE_TAX_OVERRIDDEN`` no longer reports a line whose tax books and
  reports exactly like the one Odoo proposes: same computation, same
  repartition (factor, account, tax grids) and the same statutory settings
  (EC sales list code, reverse-charge flags, …), differing only in name or
  in the service / goods scope. A chart that splits a rate into "23%" and
  "23% S" / "23% T" made every earlier document differ once the products
  were moved to the new taxes, although nothing on them was wrong.

[19.0.1.4.0] — 2026-12-01
-------------------------

Accounting checks, from the accountant's list of her most common errors:
the guardrails now help with accounting errors, not only VAT.

Added
~~~~~

- **Category** on every rule (``vat`` / ``accounting``, readonly, set by the
  module that ships it; the existing rules are ``vat``), shown and searchable
  on the rule list (new search view), on the findings (stored related) and
  in **Run checks** (**Only**: VAT or accounting checks).
- ``PARTNER_ACCOUNT_TYPE`` (accounting, sweep): a trading partner's
  receivable / payable account, or the company's default for contacts, of
  the wrong account type. Odoo 19 then refuses to save a new invoice with a
  message that does not name the cause (verified).
- ``INVOICE_NO_RECEIVABLE`` (accounting, banner): an invoice or bill with a
  non-zero total whose amount due is not on a receivable / payable account,
  or has no such line: Odoo sees nothing to pay on it, so it drops out of
  the payment run and the follow-up and shows as paid once recomputed (the
  stored payment state lags a later account retype). Drafts on the banner.
- ``LINE_NO_TAX`` (vat, banner, VAT return and control statement panels): a
  product line with no tax in a company that is a VAT payer (VAT number, or
  our VAT registration modules' recorded category and date). A rounding
  difference booked as a line (no product, within half a cent per line plus
  two cents, the AI extraction's band) and a down payment or an advance
  deducted (``is_downpayment``, or a negative line without a product) are
  left alone.
- ``LINE_TAX_OVERRIDDEN`` (vat, banner, same panels): a product line whose
  taxes differ from Odoo's own ``_get_computed_taxes`` (product + fiscal
  position), judged only where the product has a tax of its own for the
  document's side; down payments, lines without a product and lines with
  no tax at all (LINE_NO_TAX's) left alone. Judged against today's
  settings, documented.
- ``PAYMENT_UNMATCHED`` (accounting, sweep): a payment or bank statement
  line left on 311 / 321 while the same partner has an open document of the
  opposite sign on the same kind of account; without a partner, always.
  Core ``account`` fields only.
- "What to check" steps for each, in English, Slovak and Czech, written to
  the accountant's rule that Odoo is always right.

Changed
~~~~~~~

- The banner's intro also says not to overwrite the account by hand, and
  names the accounts among the settings Odoo works from.
- The sweep's intro mentions payments. A post-migration clears the
  wizard view's Slovak and Czech arch so the new translation replaces the
  old one on upgrade (verified on a database upgraded from 19.0.1.3.0).

[19.0.1.3.0] — 2026-12-01
-------------------------

Changed
~~~~~~~

- **What to check** instead of "how to fix": each rule's ``fix_hint`` is now
  a translatable Text of steps, one per line, pointing at the cause (contact,
  product, fiscal-position settings) and then at how to have Odoo recompute
  the document, never at overwriting the tax on the line ("Odoo is always
  right": an unexpected tax is the consequence of a setting, or of a wrong
  expectation). The banner lists the steps under each finding with a "What
  to check:" heading, escaped; its intro now says not to overwrite the tax by
  hand. The finding form and list show the steps; a readiness panel item
  carries the first step and how many more there are.
- ``SALE_DOMESTIC_VAT_EU`` no longer fires when VIES answered INVALID for the
  customer's number on or before the document date (the evidence
  ``PARTNER_VIES`` reads): the exemption cannot be applied, so the domestic
  VAT is right, and ``PARTNER_VIES`` reports the number. Never checked, or
  only Odoo's own unconfirmed flag, still fires.

Added
~~~~~

- ``cssk.guardrail.rule._fix_steps()`` and ``_reset_fix_translations()``;
  a post-migration clears the old sk/cs texts of the rules' steps (and of the
  changed ``SALE_DOMESTIC_VAT_EU`` description) so the new catalogue
  translations replace them: an upgrade loads catalogues without overwriting.

[19.0.1.2.0] — 2026-12-01
-------------------------

Added
~~~~~

- **Filings** on each rule (``filing_keys``): the filings whose readiness
  panel lists the rule's results. Set in the rule data: the VAT return gets
  the document, tax and fiscal-position rules and the EU partner without a
  country; the control statement gets domestic VAT to an EU business, the
  missing self-assessment and the VAT-number prefix; the EC sales list gets
  the intra-EU goods rule and the customers' VAT-number rules.
- ``cssk.guardrail.engine.filing_readiness_items`` and
  ``open_filing_findings``, and the ``cssk.guardrail.filing.mixin`` a filing
  bridge mixes in: one advisory readiness item per rule with live results for
  the filing's company and period, without dismissed findings, rules switched
  off for the company or not valid in the period, and ``info`` results. A
  failing rule is logged and skipped. The link runs the period's sweep for
  those rules and opens exactly the findings the panel counted.

[19.0.1.1.0] — 2026-11-30
-------------------------

Phase 2 of the statutory guardrails: the document banner and dismissals.

Added
~~~~~

- Four rules qualify for the document banner, measured on prod data
  2023–2026 (owner's triage of every finding, 2026-11-30): PARTNER_VIES (32
  findings, no false positive), SALE_DOMESTIC_VAT_EU (no finding over 70
  sales to customers in other member states), PARTNER_VAT_PREFIX and
  PARTNER_EU_NO_COUNTRY (no finding). PURCHASE_EU_NO_SELF_ASSESSMENT (3 of 7
  false) and SALE_EU_GOODS_NO_VAT_ID (no goods sold to the EU: unmeasured)
  stay in the sweep with the detect rules. The reasoning is in the rule data
  file.
- ``banner_enabled`` on a rule: a company takes a qualified rule off its own
  banner. A module update keeps that choice; ``banner`` itself is the
  module's verdict and is rewritten by an update.
- The banner re-evaluates the document on save, post and reset to draft, for
  that document and its commercial partner only, and keeps their findings up
  to date (created, re-opened when the facts changed since a dismissal,
  resolved when the rule no longer fires). A deleted draft's findings are
  resolved. A rule that fails is logged and never blocks the save.
- **Dismiss with a reason** on the banner opens the dismissal wizard on the
  banner's findings, which now lists the findings it dismisses; **Findings**
  lists everything found on the document and its partner.

Changed
~~~~~~~

- The banner shows warnings and errors only; an ``info`` result (no VIES
  check running in the database, a merely old confirmation) stays in the
  sweep.
- PURCHASE_EU_NO_SELF_ASSESSMENT leaves alone lines booked with a 0 %
  purchase tax: a supply outside the scope of domestic VAT (passenger
  transport, a service abroad with the supplier's own VAT, such as a motorway
  vignette), an exempt import, or the Czech middle person's acquisition in
  triangular trade, which the rule wrongly reported. Bills booked with no tax
  at all still fire: the data cannot tell them from a forgotten
  self-assessment.

Unchanged on purpose
~~~~~~~~~~~~~~~~~~~~

- The company switch (``res.company.cssk_guardrails_banner``) stays off by
  default and an update does not touch it: nothing shows and nothing is
  written on save until a company switches it on.

[19.0.1.0.1] — 2026-11-30
-------------------------

Changed
~~~~~~~

- TAX_NO_TAGS asks ``_tax_untagged_is_expected`` which untagged taxes are
  legitimate (a 0 % purchase tax here), so bridges can add to it.

[19.0.1.0.0] — 2026-11-30
-------------------------

Added
~~~~~

- Initial release, phase 1 of the statutory guardrails (design note
  ``statutory-consistency-checks-design.md``). A rule registry
  (``cssk.guardrail.rule``: scope, level, countries, validity, statute, fix,
  guide anchor; results shaped like the filing kontroly), findings as tracked
  records dismissed only with a reason and re-opened when the facts they
  judged change, a period sweep with a findings list grouped by rule, a
  document banner that is off by default per company, and per-company rule
  switches.
- Eight rules: domestic VAT to an EU business, intra-EU 0 % goods without a
  valid VAT number (goods only, from 1. 1. 2020), VAT prefix against the
  country, VIES not valid or not checked, EU partner without a country, EU
  supplier's bill without self-assessed VAT, taxes used in the period without
  tax tags, and fiscal positions that 19.0's first match never reaches.
- No rule is marked for the banner: none has yet been measured on real data.
