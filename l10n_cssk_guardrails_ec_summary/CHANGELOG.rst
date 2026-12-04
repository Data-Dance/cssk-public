=========
Changelog
=========

All notable changes to **l10n_cssk_guardrails_ec_summary** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.3.0] — 2026-12-01
-------------------------

Changed
~~~~~~~

- The two rules' guidance is now steps ("What to check"), pointing at the tax
  code, the contact and the fiscal position, then at recomputing the
  document. A post-migration clears their old sk/cs texts. Needs
  ``l10n_cssk_guardrails`` 19.0.1.3.0.

[19.0.1.2.0] — 2026-12-01
-------------------------

Added
~~~~~

- The statement's readiness panel lists, one advisory line per rule, what the
  statutory checks concerning the EC sales list find in its period (the two
  rules here, intra-EU 0 % goods without a valid VAT number, the customers'
  VAT numbers, fiscal positions out of order), with a link to the period's
  findings. A partner the period only bought from is left out. Not shown on
  a submitted statement; the export refuses nothing new. Needs
  ``l10n_cssk_guardrails`` 19.0.1.2.0.

[19.0.1.1.0] — 2026-11-30
-------------------------

Fixed
~~~~~

- TAX_NO_TAGS no longer fires on a tax the country's return carries on no
  row (a Slovak EU service, súhrnný výkaz code 2 or 1), by the same helper
  as the VAT return's readiness panel. A Czech EU services tax still fires:
  DPHDP3 reports those supplies on ř. 21.

[19.0.1.0.0] — 2026-11-30
-------------------------

Added
~~~~~

- Initial release. Two rules for our EC sales list: documents that look
  intra-EU but are left out of the statement, with the reason per line, and
  included documents on a wrong or blocked row. A *Documents with issues*
  button on the statement form runs them for its period.
