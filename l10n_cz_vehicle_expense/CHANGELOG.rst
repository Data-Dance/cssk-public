=========
Changelog
=========

All notable changes to **l10n_cz_vehicle_expense** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- The module. DISCHARGED 2026-11-26 (18.0.1.0.0, with the hook in
  ``l10n_cssk_kv_kh_base`` 18.0.2.4.0) — do not port this again.

[19.0.1.2.0] — 2026-11-26
-------------------------

Added
~~~~~

- **Two more car taxes**, picked by hand, since no fiscal position can
  tell them from the others:

  - *21% Vehicle M1 (§ 72 odst. 3)*, a new car acquired from a person not
    registered for VAT in another member state (§ 19): assessed on ř. 9 in
    full, deducted on ř. 43 and ř. 47 up to the limit.
  - *21% EX G.Custom M1 (§ 72 odst. 3)*, an import whose tax the customs
    office assessed: the tax is owed to the office and deducted on ř. 42
    and ř. 47 up to the limit. The kontrolní hlášení does not carry it
    (``l10n_cz_kh`` 19.0.1.12.1).

  Companies that already have the other car taxes get both on upgrade.

[19.0.1.1.0] — 2026-11-26
-------------------------

Added
~~~~~

- **A car tax for an imported car**, *21% EX G M1 (§ 72 odst. 3)*: the tax
  assessed in the return on ř. 7 in full (§ 23 odst. 3) and deducted on
  ř. 43 and ř. 47 up to the limit. The extra-Community fiscal position
  turns the domestic car tax into it. Companies that already have the first
  two taxes get it on upgrade.

[19.0.1.0.0] — 2026-11-25
-------------------------

Added
~~~~~

- **Purchase taxes for a vybraný osobní automobil** (§ 72 odst. 3 a 4
  ZDPH), at home and from another member state, created per company from
  the ř. 47 taxes of ``l10n_cz_vat_return``. On each bill they deduct what
  is left of the car's 420 000 Kč of input VAT and book the rest into the
  cost of the car; the base stays whole, so ř. 40 / 43 / 47 and B.2 of the
  kontrolní hlášení carry the base in full and the tax up to the limit.
- **The car** (*Vybrané osobní automobily (§ 72)*) set on its bills, so
  that technical improvements share the limit of the acquisition, counted
  from the VAT charged; credit notes give back only what falls under the
  limit.
- A bill whose split no longer matches the car is refused at posting and
  recomputed by a button; an earlier bill of a car is not reset from under
  a later one.
- **§ 30e ZDP:** 2 000 000 Kč as the vehicle limit of the tax depreciation
  register where that is installed and has none.
- A § 74b correction of an overdue car bill moves the deducted part of the
  unpaid VAT, in the ratio of its bill as its credit notes left it, never
  more than the VAT of the correction itself; it is no document of the car
  and uses none of the limit.
