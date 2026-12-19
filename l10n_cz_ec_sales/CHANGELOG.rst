=========
Changelog
=========

All notable changes to **l10n_cz_ec_sales** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Added
~~~~~

- **Print → … (PDF)** (19.0.1.8.0): a readable copy of the filing read from the
  filed XML, with the file's SHA-256 (layout in ``l10n_cz_statutory``).
  Ported to 18.0 as 18.0.1.1.0 on 2026-12-09.

[19.0.1.7.0] — 2026-11-29
-------------------------

Changed
~~~~~~~

- **A quarterly souhrnné hlášení with a goods row is refused at export.**
  Only a payer whose supplies are all services files on the deadline of its
  VAT return, so quarterly (§ 102 odst. 6); a supply of goods (k_pln_eu 0, 1,
  2) is reported for each calendar month (odst. 5, 7). A storno row, which
  withdraws a goods row filed before, does not count. Saving is not refused.
- The kind of statement shows as *Druh souhrnného hlášení* instead of the
  shared *Filing Type* (tiskopis 25 5521/a prints *řádné / následné* without a
  caption).

[19.0.1.6.0] — 2026-11-29
-------------------------

Added
~~~~~

- The kód plnění meanings (0 dodání zboží, 1 přemístění obchodního majetku,
  2 třístranný obchod, 3 poskytnutí služby), shown on the statement lines and
  in an invoice's statutory footprint.

[19.0.1.5.0] — 2026-11-21
-------------------------

Added
~~~~~

- **Triangular-trade taxes for the middle party (§ 17).** The l10n_cz chart
  had the return tags for rows 30 and 31 but no tax to carry them, so neither
  leg of a triangular trade reached the return or the EC sales list.
  ``0% 3S P`` (acquisition, row 30) and ``0% 3S D`` (supply, row 31 and EC
  sales list code 2) are added to the chart, and to companies charted before
  this version by the migration.

Fixed
~~~~~

- The manifest described the EC codes as "1 = triangular, 2 = services"; the
  form's codes are 1 = transfer of own goods, 2 = triangular trade,
  3 = services, which is what the module already used.

[19.0.1.4.1] — 2026-11-05
-------------------------

Fixed
~~~~~

- Slovak and Czech catalogues: translated the strings that were still English.

[19.0.1.4.0] — 2026-11-04
-------------------------

Added
~~~~~

- The filer block (``VetaP``) comes from ``l10n_cz_statutory``, without the
  e-mail and telephone this form's XSD does not have.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

Fixed
~~~~~

- **A company charted after the install now gets the transaction codes.**
  They were set only by the install hook, which reaches companies that
  already had the l10n_cz chart, so every company charted later computed an
  empty Souhrnné hlášení. The codes now come with the chart template
  (``@template("cz", "account.tax")``), and the upgrade tags the taxes of
  companies that missed them.

[19.0.1.3.0] — 2026-10-27
-------------------------

Fixed
~~~~~

- **A následné souhrnné hlášení reports only the changes.** A row filed
  earlier is withdrawn with a storno row (``k_storno="A"``, matched on
  country, DIČ and code) and a corrected one is reported anew; unchanged
  rows are no longer repeated. It used to re-file every row of the period
  and could never cancel one. The filed statements of the period (submitted
  or historical) are the basis; a následné hlášení with none recorded is
  refused.
- The bundled ``dphshv_epo2.xsd`` is refreshed to the published structure
  02.01.05 (documentation changes only), ``verzePis`` states that version,
  and both are pinned in ``data/SCHEMA_VERSION`` with a test.

[19.0.1.2.1] — 2026-10-27
-------------------------

Fixed
~~~~~

- **``shvies_forma`` is R or N.** The types exported B, O and E, which the
  DPHSHV structure does not know ("R - souhrnné hlášení, N - následné souhrnné
  hlášení"). Řádné exports R; opravné and následné export N, since § 102
  knows no opravné hlášení.
- **The value is rounded up to whole crowns** ("zaokrouhlí na celé koruny
  nahoru"); it was rounded to the nearest crown.
- **Greece is ``EL`` and Northern Ireland ``XI``** in ``k_stat`` — the VAT
  number's own prefix, not the partner country's ISO code. A Northern Ireland
  customer is accepted for goods; a service to an XI number blocks the export.

[19.0.1.0.1] — 2026-07-04
-------------------------

Changed
~~~~~~~

- Manual overrides on reported EC lines now survive a recompute (snapshot/re-apply). (Wave 3)
- Export/validation flows through the shared statutory submission pipeline of
  ``l10n_cssk_ec_summary_base`` (kontroly before render). (Wave 3)

[2026-07-02] — Wave 2 (robustness)
----------------------------------

Added
~~~~~

- Pre-export preflight checks (``_cssk_preflight_export``) before the DPHSHV XML is generated.

Changed
~~~~~~~

- Locked filed copy retained on submit (filed-history integrity).

[2026-07-01] — Wave 1 (correctness)
-----------------------------------

Changed
~~~~~~~

- Statutory rounding unified to HALF-UP (``statutory_round()``/``statutory_whole()``).
- Multi-company ``ir.rule`` (``company_id in company_ids``) added.

Fixed
~~~~~

- EPO Pisemnost/DPHSHV XML: empty attributes now emitted as ``None`` (omitted) instead of ``""``
  (XSD-invalid).

[2026-06-30] — Baseline & i18n
------------------------------

Added
~~~~~

- Czech EC sales list (souhrnné hlášení / DPHSHV) on ``l10n_cssk_ec_summary_base``: aggregates
  intra-EU supplies per (member state, customer VAT, transaction code), with the mandatory VIES
  preflight from the base.
- Transaction codes from ``account.tax.cssk_ec_summary_code`` (0 goods, 1 triangular, 2 services …).
- EPO Pisemnost/DPHSHV XML export (VetaD / VetaP + one VetaR per reported partner line),
  validated against the official DPHSHV XSD (``data/dphshv_epo2.xsd``, ``schema.assertValid``).
- cs_CZ jsonb translations (i18n sweep).
