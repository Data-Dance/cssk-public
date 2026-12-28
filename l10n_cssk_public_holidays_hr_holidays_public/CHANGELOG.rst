=========
Changelog
=========

All notable changes to **l10n_cssk_public_holidays_hr_holidays_public** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.0.0] — 2026-12-28
-------------------------

Added
~~~~~

- **A public holiday is listed once beside the Time Off calendar.** With OCA
  ``hr_holidays_public`` installed, the panel listed every Slovak holiday
  twice: once as a public holiday of the working calendars, which
  ``l10n_cssk_public_holidays`` keeps for the Slovak lines, and once as the
  line of the public holiday calendar. The line is now left out when the
  public holiday kept for it is among those Odoo lists for the same request.
  A line with nothing kept for it in the companies in view stays: another
  country's, a regional one, or one whose public holiday was removed.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- Not checked on 18.0: whether ``hr_holidays_public`` adds the lines to the
  panel there, and whether 18.0's ``l10n_cssk_public_holidays`` keeps them in
  the working calendars.
