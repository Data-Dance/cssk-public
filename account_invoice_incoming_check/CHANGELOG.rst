=========
Changelog
=========

All notable changes to **account_invoice_incoming_check** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[19.0.1.0.0] — 2026-12-03
-------------------------

Added
~~~~~

- **Vendor bills that arrive automatically are marked To Check.** A bill created
  by the bills e-mail alias, from a received Peppol e-invoice or filled in by AI
  extraction carries the mark and the channel it arrived through until somebody
  marks it as checked, confirms it or cancels it. Bills entered by hand are not
  touched.
- **A banner on the bill lists what to look at**: an unrecognised or first-time
  supplier, a bank account new for the supplier, a due date already past or
  different from the document's own or from the supplier's payment terms, a
  total different from the one the document states, lines without a tax.
- **To Check filter, group-by on the arrival channel, and a counter on the
  purchase journal's dashboard card.**
- **Per-supplier auto-posting waits for the check.** A marked bill is not
  posted by *Auto-post bills = Always*; the bill's history says so.
- Slovak and Czech catalogues and user guide.
