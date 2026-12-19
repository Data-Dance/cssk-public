=========
Changelog
=========

All notable changes to **l10n_cssk_vat_position** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[19.0.1.0.0] — 2026-12-06
-------------------------

Added
~~~~~

- First release. *VAT position* under Accounting → Reporting: for a month
  or quarter (by default the one whose return comes next), the VAT to pay
  or refund on the posted documents, with the drafts, and less the bills
  expected from suppliers billed in three of the last four periods; the
  excess deduction carried in from the previous return; the due date
  (25th, moved to the next working day); the bank balance against the
  payment; the return rows posted / from drafts / together; bills deducted
  in another period than booked; the return's readiness panel. Computed by
  the period's own form version and the return's evaluator, with drafts
  placed in the period by the return's own period rule
  (``l10n_cssk_core`` 19.0.1.29.1).
- Weekly digest: every Monday the position of the open period is posted
  by OdooBot to the channel chosen in Accounting settings → Taxes, with
  what needs attention (payment above the bank balance, return due within
  a week and not exported, regular suppliers without a bill yet, missing
  company data, drafts counted); *Post to the digest channel* posts at once.
