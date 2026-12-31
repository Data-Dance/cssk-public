=========
Changelog
=========

All notable changes to **l10n_cz_statutory** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Fixed
~~~~~

- **Phone number of the tax offices in international form** (19.0.1.6.1):
  the regional offices carry the tax administration's information line as
  ``+420 225 092 392`` where the seed had ``225 092 392``. The upgrade
  rewrites an existing office only while its number is still the seeded one.
  The offices and their territorial workplaces are companies in the address
  book, with ``l10n_cssk_core`` 19.0.1.33.1. Not yet on 18.0.


Added
~~~~~

- **S, F and L in the correction flag of a document** (19.0.1.6.0): a small
  or overdue receivable, the correction of a creditor who is no longer a
  payer (§ 46fa), and the ordinary correction of a former payer (§ 42a /
  § 74a). ``_l10n_cz_zdph_44()`` gives the value the kontrolní hlášení takes
  for a period. Ported to 18.0 as 18.0.1.5.0 on 2026-12-21.

- **The printout of a filing** (19.0.1.5.0): ``_l10n_cz_epo_print_data()`` on
  the statutory submission mixin reads the filed XML (else the last export)
  section by section, and the report layout
  ``report_l10n_cz_epo_print`` prints it with the file's SHA-256. The form
  modules caption their sections and attach the Print action. Ported to 18.0
  as 18.0.1.4.0 on 2026-12-09.

- ``res.company._l10n_cz_epo_nace()`` (19.0.1.3.5): the company's main
  activity as EPO's číselník Činnosti has it, a number of six digits (the
  CZ-NACE code filled up with zeros on the right). The income tax return and
  the VAT return wrote the code as CZ-NACE writes it, and the tax portal
  refuses such a file as a whole.

[19.0.1.4.0] — 2026-11-30
-------------------------

Changed
~~~~~~~

- The competent finanční úřad (c_ufo) check is a blocking readiness item
  (shown on the form, raised by the export with the same words). For the
  DPH forms (DPHDP3, KH, SH) the panel also asks who files: the entity type,
  a natural person's name, a legal entity's oprávněná osoba (advisory).

[19.0.1.3.4] — 2026-11-24
-------------------------

Changed
~~~~~~~

- The Czech person types (CZ-FO, CZ-PO) moved to
  ``l10n_cssk_core`` (19.0.1.23.0), which re-homes the existing records.
  ``l10n_cz_statutory.cz_person_type_fo`` / ``_po`` are now
  ``l10n_cssk_core.cz_person_type_fo`` / ``_po``.

[19.0.1.3.3] — 2026-11-09
-------------------------

Changed
~~~~~~~

- The help of *Oprava u nedobytné pohledávky* says the document stays on its
  ordinary return row as well as ř. 33/34.

[19.0.1.3.2] — 2026-11-06
-------------------------

Fixed
~~~~~

- The person types were seeded with the native name as the English source, so
  an English user saw "Právnická osoba" and the Slovak/Czech catalogue
  translated it into itself. The source is now "Natural person" / "Legal
  entity", with "Fyzická osoba" / "Právnická osoba" in both the Slovak and the
  Czech catalogue. The data is ``noupdate``, so a migration rewrites the
  existing records, unless someone renamed one.

[19.0.1.3.1] — 2026-11-05
-------------------------

Fixed
~~~~~

- Slovak catalogue: translated the strings that were still English.

[19.0.1.3.0] — 2026-09-29
-------------------------

Changed
~~~~~~~

- Depends on ``partner_nace``: the company's activity code for the returns is
  its partner's NACE code.

Fixed
~~~~~

- The competent-office preflight (``c_ufo``) applied to every Czech
  submission, so an OSS return could not be exported where this module is
  installed — although OSSEI1 carries no ``c_ufo`` at all. A form now
  declines it through ``_cz_requires_tax_authority()``.

[19.0.1.2.0] — 2026-09-28
-------------------------

Added
~~~~~

- **Bad-debt VAT corrections** — ``account.move.l10n_cz_bad_debt``: *P* for a
  correction under § 46 and following (creditor) or § 74b (debtor, § 74a
  before 2025), *A* for the old § 44, which a constraint allows only when the
  corrected supply is dated up to 31. 3. 2019. On the invoice's *Other Info*
  page, readonly once posted. The taxes stay the ordinary ones; the flag is
  what the VAT return and the kontrolní hlášení read.

- **Who files, once for every Czech EPO VAT form.**
  ``res.company._l10n_cz_epo_vetap()`` builds the ``VetaP`` of DPHDP3, the
  kontrolní hlášení and the souhrnné hlášení, which used to carry only the
  DIČ, the office and the name with ``typ_ds="P"`` hard-coded:

  * ``typ_ds`` follows the company's person type, so a natural person files
    as **F** with titul / jméno / příjmení instead of an obchodní jméno;
  * the seat address (ulice, číslo popisné / orientační split off the street,
    obec, PSČ without spaces), telephone and e-mail;
  * the **oprávněná osoba** (name and vztah k právnické osobě) and who
    **sestavil** the filing;
  * a **zástupce** filing for the client — typically a tax adviser — with the
    kód podepisující osoby, IČO or name, and evidenční číslo / datum narození.

  Set on the company form, page *EPO podání*. Sizes and codes are the XSDs'.
- ``res.company._l10n_cz_typ_platce(date)``: the DPHDP3 ``typ_platce``, "P"
  unless a module recording the company's VAT status says otherwise.

[19.0.1.1.2] — 2026-09-13
-------------------------

Fixed
~~~~~

- **Code translations that Odoo was never loading.** An entry whose references
  are ``code:addons/...`` is treated as a Python translation only if it carries
  the extracted comment ``#. odoo-python`` — ``_load_python_translations``
  filters on exactly that and never on the reference. Without it an entry can
  name the right ``.py``, carry a correct msgstr, pass ``msgfmt --check``, and
  be silently ignored for ever. This module's hand-added entries were in that
  state. Repaired by ``tools/fix_po_code_comments.py``, which is also the CI
  check; the offline exporter now emits the comment itself.

[19.0.1.1.1] — 2026-09-13
-------------------------

Fixed
~~~~~

- **Terms the translation catalogue never carried.** Strings that reach the
  user were absent from the template — a field with no ``string=``, a mixin
  field addressed to the abstract model's ``ir.model.fields`` row rather
  than each concrete one, or a whole category the offline exporter never
  emitted. An absent term cannot be translated and shows English in an
  otherwise Czech screen. The template and the catalogues now carry them,
  and the Czech is written.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.1.0.3] — 2026-07-04
-------------------------

Fixed
~~~~~

- Fresh-install crash fixed: the finanční-úřad seed hook no longer fails on databases without
  the ``cs_CZ`` res.lang — the office name language is guarded (``cs_CZ`` if active, else the
  default). (Wave 1)

[2026-06-30] — Baseline & i18n
------------------------------

Added
~~~~~

- Czech statutory reference data for the country-neutral registries in ``l10n_cssk_core``:
  ``cssk.tax.authority`` (regional finanční úřady, c_ufo codes seeded from the official
  ``l10n_cz.tax_office`` codelist plus the Specializovaný finanční úřad) and ``cssk.person.type``
  (FO / PO taxpayer types).
- cs_CZ jsonb translations (i18n sweep).
