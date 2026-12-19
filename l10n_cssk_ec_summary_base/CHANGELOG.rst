=========
Changelog
=========

All notable changes to **l10n_cssk_ec_summary_base** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.11.1] — 2026-12-10
--------------------------

Fixed
~~~~~

- **The readiness check filtered a year of sales lines in Python** to find
  VAT-registered customers in other member states (seconds on every Settings
  load). The database now does that filtering. Same lines, same result.

[19.0.1.11.0] — 2026-11-30
--------------------------

Added
~~~~~

- ``account.tax._cssk_on_no_vat_return_row()``: whether a tax's supplies
  belong on no row of the VAT return, only on the EC sales list. One answer
  for the VAT return's readiness panel and the guardrail rule TAX_NO_TAGS.
  False here; country modules say which.

[19.0.1.10.0] — 2026-11-30
--------------------------

Added
~~~~~

- The EC sales list shows the readiness panel, and names a zero-rated sale
  tax used for VAT-registered customers in other EU states without an "EC
  sales list code" (advisory: those supplies are left out of the list).

[19.0.1.9.0] — 2026-11-29
-------------------------

Changed
~~~~~~~

- **The period is picked as a month or a quarter, first on the form**, as on
  the VAT return. The form asked for two free dates and the period type in its
  second column, while *Version* and *Statement Type* above them offered
  nothing until both dates were typed. It now reads company, period type,
  period, version, statement type; *Period* is one control (widget
  ``cssk_period``) showing "October 2026" or "Q4 2026", and the two dates are
  shown beneath it and follow from it. A new statement opens on the last
  closed period, monthly or quarterly as the company's previous statement was
  — monthly when there is none, the rule of § 80 ods. 1 ZDPH (SK) and § 102
  odst. 5 ZDPH (CZ).
- **The version and the statement type follow from the period**: the version
  valid for the period and allowed for its period type, and its regular
  statement type; moving to a period under another vintage keeps the kind of
  statement. ``create()`` does the same for a caller that gives only the
  company and the period (``cssk.statutory.period.mixin``, ``l10n_cssk_core``
  19.0.1.24.0).
- All lines are on one screen; the list was paged by 40.
- *Submission Reference* is hidden until the XML is exported, and the period
  is read-only once it is.
- The XML export refuses a period that is not a whole month or quarter, or a
  version not valid for it (``l10n_cssk_core`` 19.0.1.24.0).
- The kind of statement is labelled *Filing Type*, the country modules show
  it under their form's own name (``country_code`` added for that).
  The translated labels a database already holds would survive the upgrade
  (reflection rewrites only the English one, and the catalogues load without
  overwriting), so a post-migration drops the old *Typ výkazu* where a field still
  carries exactly that; the catalogues then fill the new ones in.

[19.0.1.8.0] — 2026-11-29
-------------------------

Added
~~~~~

- **The transaction code says what it means.** Each line of the statement shows
  a *Transaction type* next to the bare code, from a per-country table
  (``_cssk_ec_code_labels``) — the same digit means different things on the
  two forms. The statutory footprint of an invoice now describes its EC sales
  list row as that meaning plus the row's country and VAT number, instead of
  repeating the report's name.

[19.0.1.7.2] — 2026-11-05
-------------------------

Fixed
~~~~~

- Slovak and Czech catalogues: translated the strings that were still English.

[19.0.1.7.1] — 2026-10-27
-------------------------

Added
~~~~~

- The warnings of the last export (checks that did not block it but
  need a look before filing) are shown as a banner at the top of the
  form. They were kept on the record and in the chatter, out of sight.

[19.0.1.7.0] — 2026-10-27
-------------------------

Added
~~~~~

- A later filing for a period already filed can report only the changes:
  the countries say which submission type that is and how a filed row is
  withdrawn (a storno row, or a row at 0). Rows that cancel are marked
  *Cancels a filed row*.
- The EC sales list code is on the tax form (Advanced Options).

Fixed
~~~~~

- A version's *Monthly* / *Quarterly* switches are enforced.
- A test that could never pass at install time (it looked for a journal
  before any chart existed) builds its own.

[19.0.1.6.5] — 2026-09-17
-------------------------

Fixed
~~~~~

- **An Administrator could not open it.** An accounting **Administrator**
  could reach the EC sales list but could not open a statement and hit *not
  allowed to access*. On Community, ``account.group_account_manager`` does not
  imply ``account.group_account_user`` (and on Enterprise
  ``account_accountant`` only adds ``group_account_basic``), so a model
  granted to ``group_account_user`` alone is closed to an Administrator who
  lacks "Show Full Accounting Features". The statement already granted it; its
  lines did not. ``group_account_manager`` now has the same access as
  ``group_account_user`` on ``cssk.ec.summary.statement.line``. Takes effect
  on module update.

[19.0.1.6.4] — 2026-09-16
-------------------------

Fixed
~~~~~

- Version bump only. 775995c changed the module's behaviour without moving its
  version, and downstream deployments track versions, so a module that changed
  behaviour under an unchanged version is its own defect.

  ⚠️ IT DOES NOT CARRY THE FIX, and the first version of this entry said it did.
  A field's ``context`` is never persisted: it is not among the parameters
  ``_reflect_field_params`` writes to ``ir.model.fields``
  (``odoo/addons/base/models/ir_model.py`` — field_description, help, ttype,
  relation, index, store, related, readonly, required, translate and the rest;
  no ``context``), and ``ir.model.fields`` has no such column. It is a plain
  Python attribute read off the class every time the registry is built.

  So **a pull and a restart** delivered 775995c to every database on that code,
  upgraded or not, with no ``-u`` and no version change. Boxes on the previous
  version were never at risk once the code was there. Said explicitly because
  the opposite reading costs somebody an ``-u`` across every database to fix
  something a restart had already fixed.

[19.0.1.6.3] — 2026-09-14
-------------------------

Fixed
~~~~~

- **Archiving a superseded vzor would have made old periods unenterable.** The
  ``version_id`` dropdown filtered archived records out, so a historical filing
  could not be created or re-pointed once its vintage was tidied away. The
  field now carries ``context={'active_test': False}``. The domain already
  scopes by period — a 2026 filing never sees the 2014 vzor regardless — so
  archiving stays a presentation decision rather than one that removes
  capability.

  ⚠️ As first written this did NOT work: the context was given as a STRING,
  ``context="{'active_test': False}"``. That is view-XML syntax; a field's
  ``context`` is a dict (``odoo/orm/fields_relational.py:38``,
  ``context: ContextType = {}``), and the string was passed through raw and
  ignored, so archived vintages stayed invisible in the dropdown. Corrected in
  775995c. This entry described the broken form as if it worked — the text
  above is repaired rather than left standing.

[19.0.1.6.2] — 2026-09-13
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

[19.0.1.6.1] — 2026-09-13
-------------------------

Fixed
~~~~~

- ``_cssk_form_label`` was a bare Python string, so it was in no ``.pot`` at all
  — untranslatable in every language rather than merely untranslated. It is now
  a lazy translation (``_lt``), rendered in the reader's language, and the term
  is in the catalogue with its Slovak and Czech.

[19.0.1.6.0] — 2026-09-13
-------------------------

Added
~~~~~

- The statutory footprint now names the FILING each row belongs to, not just
  the form and the line code, so a reader can go and look at it. This module
  declares ``res_model`` in its footprint entries; ``l10n_cssk_core`` resolves
  it against the period. The key is optional in the contract — a contributor
  that omits it produces a row with a blank filing and nothing else changes.

[19.0.1.5.2] — 2026-09-13
-------------------------

Fixed
~~~~~

- **The mixin's field labels reached the mixin and nothing else.** Odoo keeps
  one ``ir.model.fields`` row per CONCRETE model, so the translation of
  ``legacy`` — addressed to ``cssk.statutory.submission.mixin`` — landed there
  and on none of the six models that inherit it. A live instance showed a
  Slovak statusbar and an English ``Historical filing`` ribbon on the same
  record.
- ``--source`` could not see this: the string WAS in the template, addressed to
  one row out of seven. All seven mixin fields are now referenced per concrete
  model, with the Slovak and Czech already written for the mixin.

[19.0.1.5.1] — 2026-09-13
-------------------------

Fixed
~~~~~

- **"Historical filing" was untranslatable, and it is the most visible label on
  a migrated filing.** It arrived with the ``legacy`` state and the templates
  were never regenerated, so the string existed in the source, in no ``.pot``
  and in no ``.po`` anywhere — 217 materialised filings on a live instance
  showed an English status on an otherwise fully Slovak form.
- It was not alone. Regenerating and diffing found **209 terms** across the
  statutory modules that exist in source and had never entered a template. A
  string missing from the TEMPLATE is invisible to coverage, to distinctness
  and to a fuzzy count alike, because all three compare a catalogue against its
  template — which is why the modules read as healthy.
- Merged additively rather than by regeneration: the committed templates carry
  terms a source-only export cannot see (menu and action names, view arch from
  data records), and replacing them destroyed 186 translations once already.
- Slovak and Czech filled for the new terms. ``Historical filing`` is
  **Historické podanie** / **Historické podání** — ``podanie`` is the statutory
  word for a filing made to the authority, and the sibling states already read
  Podané / Podáno.

[19.0.1.5.0] — 2026-09-12
-------------------------

Added
~~~~~

- ``("legacy", "Historical filing")`` on ``state``, and the list badge
  distinguishes it. Set automatically with the ``legacy`` flag — see
  ``l10n_cssk_core`` 19.0.1.9.0 for the reasoning and for why ``submitted``
  was the wrong value to reuse.

Fixed
~~~~~

- Buttons gated on ``state`` were written when ``legacy`` records sat in
  ``draft``, so the new value would have made some of them appear on a
  historical filing — Export XML, and the reconciliation / mapping indicators
  that count against a computation never run for one. Their conditions now
  name ``legacy`` alongside ``draft``.
- A post-migration moves existing historical filings onto the new state. Raw
  SQL, and not out of laziness: a write carrying ``state`` on a record that is
  already ``legacy`` is refused by ``_cssk_check_not_legacy``, which is exactly
  the guarantee the state exists to give, so the migration goes under it rather
  than around it.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.1.3.0] — 2026-08-14
-------------------------

Fixed
~~~~~

- The statement selected its period by accounting date rather than by tax
  point, which could place a supply in the wrong reporting period.

[19.0.1.2.3] — 2026-07-04
-------------------------

Added
~~~~~

- Manual line overrides now survive ``action_compute_lines``: edited EC lines are
  snapshotted and re-applied on recompute.

Changed
~~~~~~~

- Export consolidated onto the shared ``cssk.statutory.submission.mixin`` pipeline
  (draft gate → preflight → kontroly → render → XSD validate → attach).

[2026-07-02] — Wave 2 (P1 robustness)
-------------------------------------

Added
~~~~~

- Filed-copy retention on submit and pre-export preflight hardening around the
  mandatory VIES gate.

[2026-07-01] — Wave 1 (P0 correctness)
--------------------------------------

Changed
~~~~~~~

- Reported amounts rounded with ``statutory_round()`` (HALF-UP).

Fixed
~~~~~

- Multi-company leakage: ``ir.rule`` ``[('company_id','in',company_ids)]`` on the
  statement model.

[2026-06-30] — i18n sweep & baseline
------------------------------------

Added
~~~~~

- Country-neutral framework for the Slovak **Súhrnný výkaz** and Czech
  **Souhrnné hlášení** (EC sales list): one aggregated line per (member-state,
  customer VAT, transaction code), so a single line model serves both.
- ``cssk.ec.summary.statement.version`` (versioned template + schema + types),
  ``cssk.ec.summary.statement`` (mail.thread; draft → preview → exported →
  submitted) with ``action_compute_lines`` and ``action_export_xml``,
  ``cssk.ec.summary.statement.line``, and ``account.tax.cssk_ec_summary_code``
  marking intra-EU supply taxes + their transaction code.
- **Mandatory VIES preflight** before export (hard block, not a soft warning).
- CE-clean (Odoo core only — no ``account_reports``). Full cs_CZ + sk_SK
  translations.
