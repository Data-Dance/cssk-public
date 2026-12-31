=========
Changelog
=========

All notable changes to **l10n_cz_payment_reliability** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.4.0] — 2026-12-29
-------------------------

Added
~~~~~

- **Says what a Czech check lacks.** A check on a supplier without a DIČ now
  says so instead of showing only *Not checked / unavailable*.

[19.0.1.3.0] — 2026-11-15
-------------------------

Added
~~~~~

- **Kind of VAT registration.** With ``l10n_cz_vat_registration`` installed,
  *Check tax reliability* on a contact also reads the subject type from the
  Finanční správa register (plátce, skupina, identifikovaná osoba) and records
  it on the contact. One more request per Czech contact; without that module
  none is made. An answer that names no category (not found, nespolehlivá
  osoba) changes nothing.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.1.2.1] — 2026-11-05
-------------------------

Fixed
~~~~~

- Slovak catalogue: translated the strings that were still English.

[19.0.1.2.0] — 2026-10-27
-------------------------

Changed
~~~~~~~

- ADIS ``NENALEZEN`` (the subject is not a VAT payer) now gives the new *Not
  a VAT payer* status instead of *Unknown / not checked*.

[19.0.1.1.0] — 2026-10-27
-------------------------

Fixed
~~~~~

- **A Czech account in the domestic form matches its published IBAN.**
  ``19-2000145399/0800`` on the bill was compared as ``1920001453990800`` and
  reported as NOT registered.
- **A subject ADIS does not hold as a VAT payer** (NENALEZEN) is reported as
  *Not checked / unavailable*, not as paying an unregistered account: § 109
  zákona o DPH concerns supplies by "jiný plátce" only.

[19.0.1.0.2] — 2026-07-04
-------------------------

Changed
~~~~~~~

- External SOAP call hardened: request timeout and error surfacing on the ADIS web service
  (unreachable service / malformed response no longer silently fail). (Wave 2)
- Adopted ``normalize_vat()`` from ``l10n_cssk_core`` for DIČ handling. (Wave 3)

[2026-06-30] — Baseline & i18n
------------------------------

Added
~~~~~

- Czech provider for ``l10n_cssk_payment_reliability`` against the MFČR ADIS SOAP web service
  (``/dpr/axis2/``, ``rozhraniCRPDPH`` / ``getStatusNespolehlivyPlatce``; no API key required).
- Tax reliability — nespolehlivý plátce: ANO → unreliable, NE → reliable, NENALEZEN → unknown.
- Registered bank accounts (zveřejněné účty): ``standardníÚčet`` (předčíslí/číslo/kódBanky)
  converted to IBAN to match the bill's bank account; ``nestandardníÚčet`` taken as-is.
- cs_CZ jsonb translations (i18n sweep).
