=========
Changelog
=========

All notable changes to **account_edi_isdoc** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- TaxPointDate export/import (2026-09-28). On 18.0 ``taxable_supply_date``
  comes from the country modules, not core — check it exists before porting.

[19.0.1.4.5] — 2026-12-23
-------------------------

Fixed
~~~~~

- **A document that leaves the supplier's country code empty was imported with
  the reverse-charge tax.** Some Slovak programs give only the country's name.
  The new partner then had no country, so no domestic fiscal position, and the
  line took whichever tax of its rate came first: a bill of 861 came to 700.
  The country is now taken from the CZ or SK VAT number, also for a partner
  that already exists without one.

Added
~~~~~

- The import says so in the chatter when the bill's total differs from the
  amount due in the document.

[19.0.1.4.4] — 2026-12-04
-------------------------

Fixed
~~~~~

- **Importing a document from a supplier known by its IČO and carrying a DIČ
  crashed** with ``AttributeError: … no attribute '_vat_is_equal'``. The IČO
  match (19.0.1.3.0) compares the file's DIČ with the partner's through a
  method that was never written. It now exists: spaces, dots and dashes
  ignored, case ignored, a DIČ without its prefix taking the partner's
  country's (``EL`` for Greece). The same DIČ keeps the IČO match, a different
  one drops it and leaves the partner to core's search.

[19.0.1.4.3] — 2026-12-03
-------------------------

Changed
~~~~~~~

- **Proforma line amounts are computed through the shared core helper**
  (``account.tax._cssk_add_tax_details``). No change in the figures.

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

Fixed
~~~~~

- **TaxPointDate carried the issue date, not the DUZP.** The export wrote
  ``invoice_date``, so a supply delivered on the 30th and invoiced on the 3rd
  told the recipient to book it in the wrong VAT period. It now writes
  ``taxable_supply_date``, falling back to the invoice date.
- **An imported vendor bill ignored TaxPointDate.** Only the advance tax
  document (``account_edi_isdoc_purchase_advance``) read it; every ordinary
  bill now takes its DUZP from it. The deduction period
  (``cssk_vat_deduction_date``) is deliberately not set: it is when *we*
  claim, which the supplier's document cannot know.

- **The VAT summary could be a cent off the invoice under round_globally**
  (cssk-public#11), the Czech default. Each rate's ``TaxAmount`` was the
  lines' own totals summed, and a line's total is rounded on its own: three
  lines of 1.03 at 21 % gave 0.66 of VAT on an invoice that booked 0.65, so
  the summary and ``PayableAmount`` disagreed. The summary and the document
  totals now come from the invoice's rounded base lines (the booked tax
  lines spread over its lines, as core's UBL builders aggregate), rounded
  over the regular lines and the deducted advances together; the sale-order
  proforma rounds as the order's own totals do.

[19.0.1.4.2] — 2026-10-27
-------------------------

Fixed
~~~~~

- **BuildingNumber is never a Street 2 line.** When the street did not end in
  a number, *Street 2* went out whole as the číslo popisné — a floor or a c/o
  line included. The address is now read by the shared helper of
  ``l10n_cssk_core`` (a new dependency): the trailing number of *Street*, and
  *Street 2* only when it holds nothing but a number.

[19.0.1.4.1] — 2026-10-27
-------------------------

Changed
~~~~~~~

- The VAT breakdown can now keep two kinds of supply at the same rate apart,
  and the ISDOC templates know the local reverse-charge elements
  (``LocalReverseCharge``, ``LocalReverseChargeFlag``). Nothing changes in the
  files this module writes on its own; ``account_edi_isdoc_kh`` uses this to
  export Czech domestic reverse-charge invoices properly.

[19.0.1.4.0] — 2026-10-27
-------------------------

Changed
~~~~~~~

- **Czech customers get ISDOC by default.** A Czech contact with no *eInvoice
  format* of its own now receives ISDOC instead of Peppol BIS 3, unless it is
  known to be on Peppol (Odoo's Peppol check found it, or its sending method
  is Peppol). A format set on the contact still wins. ISDOC is what Czech
  accounting software imports from an e-mailed invoice.

[19.0.1.3.0] — 2026-10-27
-------------------------

Fixed
~~~~~

- **A local reverse-charge line was imported at the ordinary VAT rate.**
  ISDOC marks a § 92a supply with ``LocalReverseCharge``; the import ignored
  it and gave the line the ordinary 21 % purchase tax, so the bill owed the
  supplier VAT the supplier never charged. Such a line now gets the chart's
  reverse-charge tax at its rate (``21% RC`` / ``12% RC``) or a tax flagged as
  reverse charge, and is left untaxed — with a note in the chatter — when
  there is none.
- **The vendor was not matched by IČO.** Only DIČ, name, email and phone were
  used, so a non-payer of VAT (no DIČ) or a supplier known under another
  name was missed or created again. The IČO in ``PartyIdentification`` is
  now tried first, unless the file's DIČ contradicts the partner's; a vendor
  created by the import keeps the IČO.
- The module description claimed ISDOC is offered for Czech companies. It is
  selectable for any customer but never suggested: for a Czech customer Odoo
  suggests Peppol BIS 3. The description now says so, and a test pins it.

Added
~~~~~

- **Action → Download ISDOCX** on a posted customer invoice or credit note:
  the ``.isdocx`` archive (ISDOC, manifest and PDF) could be read but never
  produced, as nothing called its builder.

[19.0.1.1.0] — 2026-07-14
-------------------------

Added
~~~~~

- Import now also writes ``VariableSymbol`` / ``ConstantSymbol`` /
  ``SpecificSymbol`` onto the invoice symbol fields (digits-sanitised);
  previously the VS went into ``payment_reference`` only and KS/SS were
  dropped.

[19.0.1.0.0] — 2026-07-04
-------------------------

Added
~~~~~

- Adds the Czech national e-invoicing format **ISDOC 6.0.2** to Odoo's electronic
  invoice import/export, alongside the standard UBL/CII formats, by hooking into
  ``account_edi_ubl_cii`` (reuses existing send/print and bill-import plumbing).
- Export of customer invoices and credit notes as ISDOC; the format is selectable
  per customer (Invoicing tab) and offered for companies established in the CZ.
- Import (decode) of incoming ISDOC documents into draft vendor bills.
- Supported representations: plain ``.isdoc`` XML, ``.isdocx`` archive
  (ISDOC + manifest + PDF), and ISDOC embedded into a PDF/A-3 document.
