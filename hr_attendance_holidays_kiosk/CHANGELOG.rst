=========
Changelog
=========

[19.0.1.1.0] — 2026-11-10
-------------------------

Fixed
~~~~~

- **A type with no approval no longer approves the kiosk's draft.** Odoo
  approves time off of a type with *None needed* the moment it is created,
  and the Czech and Slovak payroll types for a doctor's visit are of that
  kind: a reason picked at the kiosk became approved paid time off up to the
  end of the day that nobody had looked at, and could no longer be shortened
  when the employee came back. The draft now waits as *To Approve* whatever
  the type, and asks the type's *Notify HR* users (else the employee's time
  off approver) to approve it.
- **A refused draft leaves nothing behind.** When the type could not be booked
  (no allocation, an overlap), the record Odoo had already written stayed in
  the transaction and was saved with the check-out.

Added
~~~~~

- The Czech and Slovak payroll engines tick their doctor's-visit types for the
  kiosk through four bridges that install themselves
  (``l10n_cz_hr_payroll_kiosk_oca``/``_ee``,
  ``l10n_sk_hr_payroll_kiosk_oca``/``_ee``).

[19.0.1.0.0] — 2026-11-10
-------------------------

Added
~~~~~

- First release in this repository. The attendance kiosk asks for a reason
  when an employee checks out; a reason creates a draft time off from the
  check-out to the end of the working day, shortened when the employee returns
  the same day. A segment closed by the automatic check-out can be given its
  reason on the next scan.
- A *Show in Attendance Kiosk* flag on time off types and a reorderable
  *Kiosk Reasons* list. The module ships no time off types: those belong to
  the national modules. The four sample types of the earlier, out-of-repository
  version are gone.
- Licensed AGPL-3 (previously LGPL-3 outside this repository).
