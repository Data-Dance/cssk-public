=========
Changelog
=========

Unreleased
==========

Added
~~~~~

- **19.0.1.4.0 (2026-12-20):** ``_l10n_sk_min_wage_bonus()``, the payslip's
  *Bonus* inputs rounded up to the cent. § 120 ods. 2 Zákonníka práce keeps
  overtime and the surcharges out of the wage compared with the minimum
  claim, not a bonus, so the minimum wage top-up compares the basic wage and
  the bonus: 800 and a bonus of 100 are topped up by 15 to the 915 of 2026.

Fixed
~~~~~

- **19.0.1.3.0 (2026-11-21):** overtime hours are paid at the wage achieved,
  on both engines.

  * § 121 ods. 1 Zákonníka práce: „Za prácu nadčas patrí zamestnancovi
    dosiahnutá mzda a mzdové zvýhodnenie najmenej v sume 25 % jeho
    priemerného zárobku." Only the premium is on average earnings. *Overtime
    Pay* (``NADCAS_MZDA``) paid the hours themselves at average earnings
    too, the average of the quarter before, which underpays after a raise.
  * A monthly salary pays an overtime hour the salary divided by the month's
    own fund: the hours the employee's working schedule holds in the
    calendar month of the payslip, public holidays included and absences
    not taken off, also where the payslip covers a part of the month. It is
    the month's fund, not the average month of the year; the statute names
    no divisor. It is one method, ``_l10n_sk_overtime_fund_hours``, for an
    employer who divides otherwise. A contract with no working schedule has
    no fund: its overtime hours stay at average earnings, as before.
  * An hourly wage pays the exact hourly rate (``l10n_sk_hourly_wage``, four
    decimals) for each overtime hour.
  * The wage achieved is the basic salary or hourly rate alone. Which other
    components of the wage an overtime hour earns (a personal bonus, another
    regular component entered as an input) the contract does not say; enter
    them by hand.
  * The amount is a wage component, rounded up to the cent once
    (``round_wage_component``).
  * 1 600 a month in the first quarter of 2026 (average earnings
    4 800 / 512 = 9.375), 2 100 from April, eight overtime hours in April
    (176 hours): 2 100 x 8 / 176 = 95.46 (was 8 x 9.375 = 75.00). An hourly
    wage of 6.125 raised to 7.333: 8 x 7.333 = 58.67 (was 49.00). In a
    month with an unpaid day the divisor stays the month's 176 hours: on
    2 000, 90.91.
  * *Overtime Surcharge* (``PRIPLATOK_NADCAS``) is unchanged: 25 % of average
    earnings, 35 % for risky work; 18.75 and 12.25 in the two examples.
  * Where the average earnings were the probable ones, the wage over the
    month's hours, the two amounts are the same and nothing changes.
  * The overtime pay is wage of the quarter for the next average, and its
    hours are in the divisor, as before; the minimum wage top-up leaves it
    out, as before.
  * Not changed: compensatory time off instead of the premium (§ 121 ods. 3)
    is not modelled, hours entered as ``NADCAS`` always get both lines; and
    an agreement (dohoda) gets no surcharge lines on the OCA engine and all
    of them, overtime included, on Enterprise.
  * The update recomputes nothing. A draft payslip with overtime takes the
    new amount when it is computed again; a confirmed payslip stays as it
    is.

- **19.0.1.2.9 (2026-11-21):** on the OCA engine the minimum wage top-up
  takes every absence the country module cuts the wage for off the hours
  worked (§ 120 ods. 6 Zákonníka práce). Maternity, parental and paternity
  leave and the four § 142 obstacles were left in, so a whole month of
  parental leave was topped up by the whole monthly claim, 915.00 in 2026.

Changed
~~~~~~~

- **Renamed from ``l10n_sk_hr_payroll_priplatky``.** The technical name is
  now English, like most of the repository. No migration is shipped, because
  the module was not yet installed in production. A development database
  that had it installed keeps an orphaned ``l10n_sk_hr_payroll_priplatky``
  row. Install ``l10n_sk_hr_payroll_surcharges`` there.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **19.0.1.3.0 (2026-11-21), not yet on 18.0:** overtime hours at the wage
  achieved. The contract is ``hr.contract`` there and the exact hourly rate
  of Enterprise may be missing; port with both bridges' tests.

- **19.0.1.2.9 (2026-11-21), not yet on 18.0:** the absence codes of the
  minimum wage top-up come from the country module. OCA engine only.

- **19.0.1.2.8 (2026-11-09), not yet on 18.0:** the six 2027 minimum wage
  claims (233/2026 Z. z.). Data only; the 18.0 model has the same fields.

- DISCHARGED 2026-09-30 by 6f9cc41 on branch 18.0-catch-up (reaches 18.0
  when that branch lands) — do not port this again.
  **The rename (2026-09-30), not yet on 18.0.** 18.0 still ships
  ``l10n_sk_hr_payroll_priplatky``. Rename it together with the rest of the
  2026-09-30 batch (the fiscal-year closing, surcharges, annual tax
  settlement and inventory verification modules). Rename every reference
  too: dependent manifests, ``odoo.addons.*`` imports, the ``.pot`` file
  name and ``module_*`` settings toggles. The 19.0 commit is the checklist.

Carry-over to 20.0
~~~~~~~~~~~~~~~~~~

- DISCHARGED 2026-09-30 by 51a5085 on branch 20.0 — do not port this again.
  **The rename (2026-09-30), not yet on 20.0.** 20.0 still ships
  ``l10n_sk_hr_payroll_priplatky``. Rename it together with the rest of the
  2026-09-30 batch (the fiscal-year closing, surcharges, annual tax
  settlement and inventory verification modules). Rename every reference
  too: dependent manifests, ``odoo.addons.*`` imports, the ``.pot`` file
  name and ``module_*`` settings toggles. The 19.0 commit is the checklist.

[19.0.1.2.8] — 2026-11-09
-------------------------

Added
~~~~~

- Six dated minimum wage claims for 1 January 2027, as published in
  233/2026 Z. z. This also updates the level-1 hourly base used by surcharges.
- Published-amount and year-boundary regression coverage; existing formula
  and complete-level checks now include 2027.
  Contributed by votrelec (cssk-public#29).

[19.0.1.2.7] — 2026-11-05
-------------------------

Fixed
~~~~~

- Czech catalogue: translated the strings that were still English.

[19.0.1.2.6] — 2026-10-27
=========================

**Changed**

- **Slovak translation.** Labels and messages added since the last translation pass showed in English; they are translated now.

19.0.1.2.2 — 2026-09-13
=========================

Fixed
~~~~~

- **A field label was being INVENTED, not missing.** ``fields.Float("Night
  work %", ...)`` passes ``string`` positionally, and
  ``tools/i18n_export_offline.py`` read it from keyword arguments only — so it
  fell back to deriving a label from the field name and wrote "Noc Pct" into
  the catalogue where Odoo's own export writes "Night work %". Every
  translation keyed to the derived form was therefore keyed to a msgid the
  runtime never looks up: present, valid, and dead.
- The exporter now reads the positional slot, which differs per field type
  (``Many2one`` puts ``comodel_name`` first, ``One2many`` two arguments,
  ``Many2many`` four, ``Selection`` its selection). Positional ``selection``
  lists are extracted too, which is where the stupne-náročnosti and VRP2
  receipt-state labels had been going missing entirely.
- Catalogues regenerated against the corrected msgids and re-translated.

19.0.1.2.1 — 2026-09-13
=========================

Added
~~~~~

- **Slovak catalogue — the module had none.** Generated with
  ``tools/i18n_export_offline.py`` (no database is available here) and verified
  back through Odoo's own ``PoFileReader``, so every entry resolves to the
  record it belongs to rather than importing as code strings only.

* Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

19.0.1.2.0 (2026-08-05)
=======================

* The §85 ods. 5 ustanovený týždenný pracovný čas moved from the
  ``STANDARD_WEEKLY_HOURS`` literal onto the dated wage-surcharge rate record
  as ``standard_weekly_hours``. It still defaults to 40 inside the Odoo-free
  kernel so that stays callable standalone, but the Odoo layer now passes the
  dated value: a statutory change is a data change.

19.0.1.0.1 (2026-08-03)
=======================

* **Fix a silent overpayment in the minimum-wage top-up.** The ordinary hours
  driving the comparison were taken from the ``WORK100`` worked-day line, but
  the two engines disagree about what that line holds: the OCA engine returns
  the FULL days the calendar schedules and states outright that it "don't
  substract leaves by default", while Enterprise groups real work entries by
  type so absences never land there. On the OCA engine an employee absent for
  a whole month therefore had their basic wage prorated to zero while still
  showing a full month of hours, and was paid the entire monthly minimum wage
  as a "top-up". The hours are now netted against the absence lines, with the
  engine difference isolated behind ``_l10n_sk_work100_is_gross`` and
  overridden in the OCA bridge. Regression tests on both engines.
* The scheduled-hours fallback now triggers on the ABSENCE of worked-day lines
  rather than on the hours summing to zero. A full month of leave legitimately
  yields zero hours, and the old test resurrected the same overpayment.
* ``surcharge_pct`` raises on an unknown code or a missing base percentage
  instead of returning 0 %. Every figure it returns is a statutory minimum, so
  a rate record that predates a newly added surcharge code would otherwise pay
  nothing at all, silently and unlawfully.
* Both defects were found by an independent code review,
  not by the test suite.

19.0.1.0.0 (2026-08-03)
=======================

* Initial release.
* ``l10n.sk.wage.surcharge.rate`` — dated statutory percentages for the night,
  Saturday, Sunday, public-holiday, overtime, difficult-conditions and standby
  surcharges, including the risky-work variants and the lower rates a
  collective agreement may set.
* ``l10n.sk.minimum.wage`` — the six stupne náročnosti minimum wage claims
  (§ 120), monthly and hourly, for 2024, 2025 and 2026. The level-1 hourly
  figure doubles as the base of the surcharges that are percentages of the
  minimum hourly wage.
* ``surcharge_calc`` — the arithmetic, deliberately free of Odoo imports so it
  can be unit tested on its own. Amounts round UP to the cent: every figure in
  the Zákonník práce is a statutory floor, so a half-up rounding that went
  down would underpay.
* ``sk.surcharge.payslip.mixin`` — engine-neutral payslip half, taking the
  hours from a worked-days line where the work-entry stack supplies one and
  from a payslip input otherwise.
* The minimum-wage top-up measures monthly-paid and hourly-paid employees
  against different figures, because the two statutory minima genuinely
  disagree: the published hourly amounts are the monthly amount over the
  statutory 174 hours, so in a month scheduling more (June 2026 schedules
  176) an employee on exactly the monthly minimum falls short of the hourly
  one while owing nothing. Salaried contracts are therefore compared against
  the monthly claim, prorated per § 120 ods. 4 by hours worked over the hours
  a FULL-TIME contract would have worked — not over the employee's own
  schedule, which would always give a ratio of 1 and hold a part-timer to the
  undiminished minimum.
* Every surcharge, the overtime pay and the wage replacements are excluded
  from that comparison per § 120 ods. 3, so a night-shift surcharge cannot
  paper over a sub-minimum base wage.
* Installing this module changes existing payslips wherever a contract pays
  below the statutory minimum — that is the point of it, but it is a visible
  change. Two fixtures in ``l10n_sk_hr_payroll_oca`` and
  ``l10n_sk_hr_payroll_ee`` used a €500 full-time wage to exercise the health
  OOP; a full-time contract at that wage is unlawful in Slovakia, so they were
  changed to half-time contracts, which keeps the same €500 gross and the
  same OOP arithmetic.

19.0.1.1.0 (2026-08-03)
=======================

* ``hr.job.l10n_sk_wage_level`` — the § 120 difficulty level now lives on the
  POST, which is what Annex 1 to the Zákonník práce actually classifies, and
  contracts inherit it. Recording it only per contract meant re-deciding it at
  every hire and letting two people on the same job drift apart.
* **``l10n_sk_wage_level`` no longer defaults to "1".** The default was
  indistinguishable from a deliberate classification as pomocné práce, and it
  silently made the job inheritance dead code — the field was never empty for
  it to fill. Everything downstream reads the level as ``level or "1"``, so an
  unclassified post still behaves as the plain minimum wage; it simply no
  longer claims to have been classified.
* ``l10n_sk_min_wage_warning`` — a contract-level warning when the agreed wage
  falls below the claim for its level. The payslip top-up quietly corrects
  such a wage every month, which is the right thing to PAY but lets an
  unlawful contract sit in the system unnoticed. Prorated per § 120 ods. 4, so
  a part-timer on a proportionate wage is not warned; skipped for dohody
  (outside § 120) and for hourly contracts (compared per hour on the payslip).

19.0.1.1.1 (2026-08-03)
=======================

* **Fix: no minimum-wage top-up for a dohodár.** § 120 sets minimum wage
  claims for a pracovný pomer. A worker on an agreement is entitled to the
  minimum HOURLY wage under zák. 663/2007 instead and has no stupeň
  náročnosti, so topping their monthly remuneration up to a full-time monthly
  claim invented an entitlement they do not have — a dohodár on €400 was being
  paid up to €915. The contract-level warning added in 19.0.1.1.0 already
  skipped agreements; the payslip rule did not.

19.0.1.1.2 (2026-08-03)
=======================

* Salary rules now ask the applicability table in
  ``l10n_sk_hr_payroll_base`` which contributions and entitlements
  apply to this employment form, instead of each re-deriving it from
  the agreement type. The rule states the question
  (``l10n_sk_applies('SICKNESS_INSURANCE')``) and the answer lives in
  one readable table.

[19.0.1.2.5] — 2026-10-27
=========================

Fixed
~~~~~

- **Paragraph numbers in the help texts.** The Zákonník práce numbers night
  work § 123, Saturday § 122a, Sunday § 122b and the difficult-conditions
  compensation § 124 (ods. 3); there is no § 122c. The rate and contract
  help, the payslip section map and the README cited § 122a / § 122b /
  § 122c / § 123. The percentages were right.
- The reduced night / Saturday / Sunday rates can also be agreed in the
  employment contract at an employer with no trade union and fewer than 20
  employees (§ 123 ods. 2, § 122a ods. 2, § 122b ods. 2 písm. b)); the help
  said a collective agreement only.
- The stupeň náročnosti of a post is assigned under § 120 ods. 3 (was
  ods. 2); the exclusions from the minimum-wage comparison are ods. 2 and the
  proportional reduction of the monthly claim ods. 6 (code comments).

[19.0.1.2.4] — 2026-09-13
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

