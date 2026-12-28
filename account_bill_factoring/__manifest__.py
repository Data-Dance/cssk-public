# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Factored Vendor Bills",
    "version": "19.0.1.0.0",
    "summary": "Pay a supplier's bill to the factoring company it was assigned "
               "to, while the bill, its VAT and the payable stay with the supplier.",
    "description": """
Factored Vendor Bills
=====================

A supplier who sells its receivables to a factoring company asks to be paid
into the factoring company's account. This module records that on the bill:

* a **Factored** flag and the **factoring company** on every vendor bill;
  the bill's recipient account is then chosen from the factoring company's
  accounts, not the supplier's;
* an optional default on the supplier (*Factored by … since …*) that new
  bills start from; each bill can still be switched on or off, and changing
  the default never touches existing bills;
* a factored bill cannot be confirmed with an account that does not belong
  to its factoring company, and a bill paid to an account of somebody other
  than the supplier shows a warning;
* Register Payment and payments offer the factoring company's account, so a
  factored bill is not paid to the supplier by default.

The supplier stays the bill's partner: the purchase VAT, the VAT return and
the payable are the supplier's, only the money goes elsewhere.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "license": "AGPL-3",
    "category": "Accounting/Accounting",
    "depends": ["account"],
    "data": [
        "views/res_partner_views.xml",
        "views/account_move_views.xml",
    ],
    "installable": True,
}
