=========
Changelog
=========

Unreleased
==========

- **19.0.1.9.0 (2026-12-28):** a refund counts back on the OCA payroll engine. That
  engine refunds a payslip with a confirmed copy marked as a credit note,
  carrying the same positive lines and worked days, so every filing summing
  the period's payslips counted a refunded payslip twice (a March refund in
  the Czech PVPOJ reported a base of 100 000 and premiums of 31 900 where
  nothing was owed). ``_collect_payslip_totals`` now asks the engine bridge
  which way a payslip's lines point (new hook
  ``_cssk_payslip_line_direction``, -1 for an OCA credit note) and reads the
  worked hours signed the same way. They were summed as magnitudes, so an
  Enterprise refund, whose hours are negative, added them instead of taking
  them back. ``_payslip_line_direction()`` and ``_payslip_worked_hours()``
  are there for forms that read payslip lines themselves. The test helper
  ``refund_payslips()`` refunds the way the installed engine does. On 18.0 as 18.0.1.6.0 (18.0 ``79d38171f``).

- **19.0.1.8.1 (2026-12-20):** ``RULE_CODES`` names the Slovak ``BONUS`` concept,
  the one-off bonus (odmena), apart from the child tax bonus.

- **19.0.1.6.2 (2026-11-22):** a sheet created for another period than today's shows the form version
  of that period from the start, unless the caller named one. Until now a
  batch for January 2027 created through the API showed the 2026 form until
  *Generate* replaced it; the file was right, the screen was not.

* ``NOT_COMPARABLE`` no longer lists ``HOURLY_PAY``: the Slovak Enterprise overlay carries the exact hourly rate under the same name as the Community engine (``l10n_sk_hr_payroll_ee`` 19.0.1.28.2), and the parity harness compares two hourly payslips.

* Explain expired legacy confirmations, exclude the version's log-access columns (save timestamps and the users who saved it) from their source digest and localize the confirmation time.

Added
~~~~~

- ``_generation_data()``: where *Generate* takes its figures from, split out
  of ``action_generate`` as a hook. The default is unchanged (the period's
  confirmed payslips); a form can override it to render from amounts the user
  entered by hand, which lets it work with no payroll engine installed
  (``l10n_sk_hr_payroll_monthly_tax_overview`` 19.0.2.2.0).

- ``MEAL_TAXABLE`` (``MEALTAXABLE`` on both engines, the meal allowance paid
  above its exempt limit) and ``TAX_BASE`` in the Czech rule-code map, for
  the parity scenarios of ``l10n_cz_hr_payroll_parity`` 19.0.1.2.6.

- ``SEPARATE_TAX_BASE`` in the Czech rule-code map: ``PAR6BASE`` on both
  engines, the separate tax base of § 6 odst. 4 ZDP from 2027.

- ``SICK_NAHRADA``, ``MEAL``, ``MIN_WAGE_TOPUP``, ``TAX_CREDIT``,
  ``DEDUCTION``, ``REIMBURSEMENT``, ``ATTACH_SALARY``, ``ASSIG_SALARY`` and
  ``CHILD_SUPPORT`` in the Czech rule-code map, for the parity scenarios of
  ``l10n_cz_hr_payroll_parity`` 19.0.1.2.5.

- ``_payslip_version(payslip)``: the contract version a payslip was computed
  on, engine-neutral (Enterprise ``version_id``, OCA ``contract_id``), falling
  back to the version in force on its end date. Declarations that classify a
  payslip by its contract use it instead of the employee's current version,
  which a later edit of the employee card would change (cssk-public#12).

Fixed
~~~~~

- **A form filed separately to several recipients can scope its amendments
  to the recipient.** The check that a corrective filing has something to
  amend matched company and period only; a form now names the fields that
  identify the original (``_amendment_scope_fields``), such as the health
  insurer of a per-insurer overview.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

* Not yet ported: recorded fund evidence, engine-neutral missing-reader policy
  and explicitly reviewed legacy corrections. Adapt contract/engine adapters
  and rerun signed, optional-module, refund and legacy-review scenarios.

[19.0.1.8.0] — 2026-11-29
-------------------------

Changed
~~~~~~~

- **A new declaration opens on the last closed month**, the one that is due
  — December of the previous year in January — instead of the month still
  running, in the user's time zone. The stored *Year* and *Month* fields are
  unchanged.

- **The kind of filing is labelled *Filing Type*** (*Druh podania* / *Druh
  podání*), not *Correction Type* (*Typ opravy*): the regular filing corrects
  nothing. Its generic values are translated — they were a plain list fed
  to a selection method, which Odoo shows as it is, so *Regular* stood next
  to Slovak labels. A form with wording of its own sets
  ``_correction_type_labels`` and its field's ``string``.
  The translated labels a database already holds would survive the upgrade
  (reflection rewrites only the English one, and the catalogues load without
  overwriting), so a post-migration drops the old *Typ opravy* where a field still
  carries exactly that; the catalogues then fill the new ones in.

[19.0.1.6.0] — 2026-11-11
=========================

Added
~~~~~

* Optional fund-record readers and shared original/corrective insurance policy.
  Engines without a recorder continue their existing declaration workflow.
* A reasoned, audited confirmation for corrections of older payroll without
  recorded bases, bound to the reviewed sources and protected from RPC defaults.
* Visible missing-source warnings and legacy-review controls on Slovak insurance
  declarations; reviewer/time/reason in the chatter, with idempotent approval.
* Native engine refund pairing and direction through the optional adapter.

[19.0.1.5.0] — 2026-10-27
=========================

Fixed
~~~~~

- **Draft and waiting payslips are no longer declared.** Every declaration
  counted any payslip that was not cancelled, so a draft someone was still
  working on — or had abandoned — reached the authority. Only confirmed
  payroll is reported now: *Done* on the OCA engine, *Validated* or *Paid* on
  Enterprise. Confirm the month's payslips before generating.
- **Payslips that cross a month or year boundary were dropped.** A payslip
  was taken only if it lay entirely inside the period, so one for 15 March
  – 14 April, or a December payslip ending in January, appeared in no
  declaration at all. A payslip now belongs to the period its end date falls
  in, so each one is reported exactly once.
- **Insured days follow the employment, not the length of the period.**
  The per-employee days were always the whole month (or year); they are now
  the days of employment inside the period, read from every contract version
  of the employee rather than only the current one.
- **The version picker offers only the form being prepared.** It listed the
  vintages of every form of the country.

Added
~~~~~

- A *Payroll Reporting* tab on the company form with the ČSSZ variable
  symbol and OSSZ code; the declarations refused to generate without them but
  there was nowhere to enter them.
- The payslip adapter also returns each rule's base (amount × quantity), so a
  form can report an assessment base instead of deriving it from a premium.

[19.0.1.4.4] — 2026-10-27
=========================

Fixed
~~~~~

- **The form version now follows the period, not today.** A declaration
  picked its form version from the day it was created, so last year's filing
  prepared this year was rendered in this year's vintage. *Generate* now
  switches to the version valid for the period, and refuses a period no
  version covers — including a period after a form was discontinued — with a
  message naming the form and, where the form module knows it, what replaced
  it. *Version* is no longer a required field for that reason: its default
  comes from today and may legitimately be empty.
- **A correction of an annual filing prepared in a later month was refused.**
  The check for an earlier submitted filing compared the year *and the
  month*, and an annual form keeps the month it was created in. It now
  compares the period (first and last day), so an annual corrective filing
  finds the regular one whatever month either was created in.

Added
~~~~~

- A shared helper that splits an employee's name into first name and surname
  for the authority forms (the last word is the surname; separate first/last
  name fields are used when a module provides them).

19.0.1.4.1 — 2026-09-13
=========================

Fixed
~~~~~

- **The chatter posted its own HTML as visible text.** ``message_post``
  ESCAPES a plain ``str`` and renders only a ``markupsafe.Markup`` —
  ``mail_thread.py`` states it on the parameter and applies it at
  ``'body': escape(body)``. Nothing failed: the post succeeded and the log was
  clean, which is why it survived to a user.
- Built as ``Markup(template) % args`` rather than by wrapping the finished
  string. ``%`` on a ``Markup`` escapes what it substitutes; wrapping the join
  renders it — and the interpolated values here are not ours, so the shorter
  fix would have turned an escaping bug into an injection one.

- One site: the "Marked **submitted**" note. A translated
  string carrying ``<b>`` — the same defect in a shape a search for
  ``"".join`` cannot see.

* Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

19.0.1.4.0 (2026-08-07)
=======================

* Added the ``MEAL_EMPLOYER`` concept, and recorded in ``NOT_COMPARABLE`` that
  its SIGN cannot be compared across engines: OCA emits the employer meal
  contribution positive and Enterprise negative, each assembling NET to match.
  The magnitude agrees and the employee is paid the same. Anything that ever
  reads this line must take ``abs()``, or the two engines disagree by twice
  the amount.

19.0.1.3.0 (2026-08-06)
=======================

* **A shared correction concept for all twelve declaration forms.** Every CZ
  and SK payroll authority accepts amendments to a filing it has already
  received, and every one spells it differently — riadny / řádný, opravný,
  dodatočný / dodatečný, storno. The four CONCEPTS are named once on the mixin
  (``correction_type``, plus ``correction_reference`` and ``is_correction``)
  and the wire spelling is left to each form's template.
* A form declares what its authority accepts in ``_supported_correction_types``
  and the selection narrows to that, so a user cannot pick a type the receiving
  system will reject. The default is regular-only: a form that has not been
  checked against its authority's rules offers nothing rather than offering an
  amendment that will bounce.
* The generate preflight refuses an amendment with nothing to amend. Sending an
  opravný for a period never filed is a rejection at best and a duplicate at
  worst, and it is an easy mistake — the form looks exactly like the regular
  one. Only a SUBMITTED filing counts; a draft has not reached the authority.

19.0.1.2.0 (2026-08-06)
=======================

* Added ``BASIC``, ``HOLIDAY_NAHRADA`` and ``EMPLOYER_OBSTACLE``
  (``PREKAZKANAHRADA``) to the Czech section of the shared rule-code map, for
  the new ``l10n_cz_hr_payroll_parity`` harness.

19.0.1.1.0 (2026-08-05)
=======================

* Added the ``EMPLOYER_OBSTACLE`` concept (``PREKAZKA_NAHRADA`` on both
  engines) to the shared rule-code map.

19.0.1.0.1 (2026-07-06)
=======================

* Normalized all user-facing strings to clean English (removed mixed-language
  parentheticals). Added Czech (``i18n/cs.po``) and Slovak (``i18n/sk.po``)
  translations of the declaration/period/state-machine/XSD terminology.

19.0.1.0.0 (2026-07-05)
=======================

* Initial release.
* ``cssk.payroll.declaration.mixin`` — engine-neutral declaration sheet with a
  ``draft → generated → submitted`` state machine and an XSD-validated XML
  export pipeline.
* ``cssk.payroll.employee.declaration`` — per-employee annex source.
* ``cssk.payroll.declaration.version`` — form-vintage record carrying the QWeb
  template, root element and the shipped XSD.
* ``_collect_payslip_totals`` payslip adapter reading the common ``hr.payslip``
  API shared by the ``payroll`` and the ``hr_payroll`` engines
  (no dependency on either).

19.0.1.0.2 (2026-08-03)
=======================

* ``rule_codes`` — the single home for which salary-rule codes carry which
  concept on which engine. The declaration modules had each worked this out
  privately: ``l10n_sk_hr_payroll_prehlad`` and ``l10n_sk_hr_payroll_hlasenie``
  carried byte-identical copies of the income-tax tuple, ``l10n_sk_hr_payroll_health``
  its own for the health top-up. All three were correct, which is the problem —
  being correct by three independent acts of care is not a property the fourth
  module inherits. ``sum_concept`` for runtime use (sums both engines' codes,
  so the caller never detects the engine) and ``codes_for`` for the parity
  harness, which must assert one engine specifically.

[19.0.1.4.2] — 2026-09-13
=========================

Fixed
~~~~~

- **Terms the translation catalogue never carried.** Strings that reach the
  user were absent from the template — a field with no ``string=``, a mixin
  field addressed to the abstract model's ``ir.model.fields`` row rather
  than each concrete one, or a whole category the offline exporter never
  emitted. An absent term cannot be translated and shows English in an
  otherwise Slovak or Czech screen. The template and the catalogues now carry them,
  and the Slovak or Czech is written.

[19.0.1.4.3] — 2026-09-13
=========================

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

