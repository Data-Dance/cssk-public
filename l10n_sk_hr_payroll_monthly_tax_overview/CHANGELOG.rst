=========
Changelog
=========

Unreleased
----------

* **The company DIČ is Odoo's field now** (18.0.1.1.2). The module's own plain ``res.company.l10n_sk_dic`` is gone; the form reads ``income_tax_id``, which Odoo's ``l10n_sk_peppol`` (odoo/odoo#275798)
  relates to the company partner's DIČ, and the module depends on ``l10n_sk_base``. A DIČ typed into the old column is carried over when ``l10n_sk_base`` is installed (its install hook reads that
  column); a database that already had ``l10n_sk_base`` keeps the value it showed there.

* **Fixed (18.0.1.1.1): what Finančná správa's PREHLADv26 eForm refused**, as on 19.0 (``INE/form.624.html``, checked 2026-11-28). r. 5 is written NEGATIVE: the tlačivo prints it "Priznaná a vyplatená suma (-)" and r. 8 as r. 4 + r. 5 + r. 6 + r. 7, and the form wants r. 5 and r. B of opposite signs. r. 8, r. B and r. C are unchanged. The phone is written without spaces (limit 13).

* **Renamed from ``l10n_sk_hr_payroll_prehlad`` to ``l10n_sk_hr_payroll_monthly_tax_overview``.**
  Carries 19.0's c81297e1 to this branch. The technical name is English now, like
  every other module here; the statutory form keeps its Slovak name in the module
  title, in the models and in the data file names, exactly as ``kv_dph``, ``eldp``
  and ``pvpoj`` keep theirs. These were the last two modules whose technical name
  was an ordinary Slovak word.

  **No migration ships with this, and it matters more here than it did for
  závierka and inventarizácia.** This is a declaration module: it holds submitted
  filings. On a database that already has the old module installed, the old record
  stays behind with no code and the new module installs fresh, so the module
  record must be renamed BEFORE upgrading, or the filings are left behind under a
  module that no longer exists.

18.0.1.0.1 (2026-07-06)
-----------------------

* Normalized all user-facing strings to clean English (removed mixed-language
  parentheticals). Added a Slovak (``i18n/sk.po``) translation and the
  extraction template (``i18n/<module>.pot``).

18.0.1.0.0 (2026-07-05)
-----------------------

* Ported to Odoo 18.0. Report logic unchanged; the runtime test's data
  setup was adapted to the 18.0 ``hr.contract`` API.

19.0.1.0.0 (2026-07-05)
-----------------------

* Initial release: monthly SK Prehľad o zrazených a odvedených preddavkoch na
  daň (Finančná správa), employer-aggregate, validated against the official
  ``prehlad2026.xsd`` (PREHLAD_2026).
* Line mapping r00↔GROSS, r01↔income-tax advance (INCOMETAX19+25 / INCOMETAX),
  r05↔CHILD_BONUS (daňový bonus § 33), r08 = r04 − r05, with the § 33 bonus
  recap in II. časť.
