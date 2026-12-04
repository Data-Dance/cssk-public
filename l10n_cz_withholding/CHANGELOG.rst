=========
Changelog
=========

All notable changes to **l10n_cz_withholding** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.2.0] — 2026-12-01
-------------------------

Added
~~~~~

- **Filing readiness panel** on the vyúčtování (DPSVD2), the oznámení
  (DPSHL1) and the hlášení (DPSZD1), and a line for each in Settings: the
  finanční úřad and DIČ the export already refused, and, as on the DPH forms,
  who files and the name of the natural person or of the person entitled to
  sign. The vyúčtování adds entries still in draft on its withholding accounts
  up to the payment cutoff, which its computation leaves out, and an account
  shared with the statement of the other kind of income in the same year.

Changed
~~~~~~~

- The documents' check names the company's blocking items exactly as the
  panel does, instead of its own "The company has no tax office (c_ufo_cil)".

[19.0.1.1.3] — 2026-12-01
-------------------------

Fixed
~~~~~
- **Lhůta oznámení** (DPSHL1) and **Lhůta hlášení** (DPSZD1) move to the
  next working day when they fall on a Saturday, a Sunday or a svátek
  (§ 33 odst. 4 daňového řádu). The exempt income of 2025 showed Saturday
  31 January 2026; it is Monday 2 February. ř. 29a *Datum splatnosti* keeps
  the date § 38d odst. 3 states.

[19.0.1.1.2] — 2026-11-26
-------------------------

Fixed
~~~~~

- **Vyúčtování: no total over an empty column.** The sum row carried 0.00
  for a column with no amount in any month, and the tax portal's check
  reports that as a total that does not match its months (chyby 2542,
  2551, 2555, 2632, of the lightest class). Found by loading a statement
  into the portal's form; nothing was filed.

[19.0.1.1.1] — 2026-11-26
-------------------------

Fixed
~~~~~

Both files were loaded into the tax portal's own form and its *Protokol
chyb* read (a check; nothing was filed). Two of its findings were ours:

- **Oznámení: ř. 31a Měna is written for an income in crowns too.** The
  portal reports a notice without it as a serious error (chyba 265).
- **Hlášení o zajištění: ř. 12, the date the securing was paid, is
  required** except at the rate of 0 %. The portal reports its absence as
  a serious error (chyba 232).

[19.0.1.1.0] — 2026-11-26
-------------------------

Added
~~~~~

- **Oznámení o příjmech plynoucích do zahraničí** (§ 38da ZDP; tiskopis
  25 5478; EPO DPSHL1 02.02.02), one per payee, kind of income and payment.
  The payee from a contact or a vendor bill; the rate of the day, the base
  and the tax rounded down to whole crowns (§ 36 odst. 3), ř. 24 and the
  due date proposed and open to typing. Exempt licence fees, dividends and
  interest are filed by the year alone with their own deadline of
  31 January.
- **Hlášení plátce daně o provedení srážky zajištění daně** (§ 38e odst. 6;
  tiskopis 25 5477; EPO DPSZD1 01.01.03): the securing at 1 % or 10 %
  rounded up to whole crowns, typed for the rates of § 16 and § 21, refused
  for a resident of the Union or the EEA.
- Both check what the structure descriptions call critical before
  rendering, validate against the bundled XSD (pinned in
  ``data/SCHEMA_VERSION``), and make a následné podání from a submitted
  one. An amount the form takes in whole crowns is refused with haléře, not
  rounded on the way out.

[19.0.1.0.0] — 2026-11-25
-------------------------

Added
~~~~~

- **Vyúčtování daně vybírané srážkou podle zvláštní sazby daně** (§ 38d
  odst. 9 ZDP; tiskopis 25 5466 vzor č. 19; EPO DPSVD2 09.04.01), one per
  year and kind of income (771 legal persons, 772 natural persons).
- The twelve months from the withholding account: what was withheld, and
  the payments set against the oldest tax first, starting with what the
  account owed when the period began. A row can be typed and kept.
- The příloha of corrections, the dodatečné vyúčtování with its difference
  against the original and its reasons, the special cases of the header.
- Export to XML validated against the bundled official XSD, pinned by size
  and digest in ``data/SCHEMA_VERSION``; the filed copy is kept by the
  shared filing workflow.
