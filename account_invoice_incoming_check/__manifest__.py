# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Incoming Bill Check",
    "version": "19.0.1.0.0",
    "summary": "Vendor bills that arrive by e-mail, e-invoice or AI extraction "
               "wait for a person to check them before they are posted.",
    "description": """
Incoming Bill Check
===================

A vendor bill nobody typed in — it came through the bills e-mail alias, as a
Peppol e-invoice, or was read from a PDF by AI extraction — is flagged
**To Check**. The flag:

* shows as a banner on the bill, with the points worth a look (a bank account
  new for the supplier, a due date already past or off the supplier's payment
  terms, a total that differs from the document's, an unrecognised or first-time
  supplier, lines without tax);
* drives a **To Check** filter, a group-by on the arrival channel and a counter
  on the purchase journal's dashboard card;
* is removed by **Mark as Checked**, by confirming the bill or by cancelling it;
* keeps Odoo's per-supplier bill auto-posting from posting the bill unseen.

Depends on ``account`` only. The arrival channels announce themselves through
the context key ``incoming_check_channel`` or ``_incoming_check_flag()``, so
none of them depends on this module either.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "license": "AGPL-3",
    "category": "Accounting/Accounting",
    "depends": ["account"],
    "data": [
        "views/account_move_views.xml",
        "views/account_journal_dashboard_views.xml",
    ],
    "installable": True,
}
