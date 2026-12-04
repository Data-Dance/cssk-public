# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "CZ/SK Statutory Guardrails — Purchase",
    "version": "19.0.1.0.0",
    "summary": "Warns on a vendor bill that bills more than was received on "
               "its purchase order, or at another price than ordered.",
    "description": """
Statutory Guardrails — Purchase
===============================

Installs itself with the statutory checks (``l10n_cssk_guardrails``) and
Purchase with Inventory (``purchase_stock``). Two accounting rules for vendor
bills created from a purchase order, both shown on the bill's banner once the
company switches the banner on, and in the period sweep:

* **BILL_QTY_NOT_RECEIVED** — a bill line for goods bills more than has been
  received on its purchase order line ("after matching the purchase order
  with the bill the quantity does not reach the bill: the goods were not
  received"). The steps: validate the receipt, or bill only what was
  received, and check the product's control policy so that Odoo proposes
  received quantities only.
* **BILL_PRICE_NOT_PO** — a bill line whose unit price (after discount)
  differs from its purchase order line's beyond the currency's rounding.

They make the books and the stock wrong, not a VAT filing, so they feed no
filing readiness panel.
""",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "license": "AGPL-3",
    "category": "Accounting/Localizations",
    "depends": ["l10n_cssk_guardrails", "purchase_stock"],
    "data": [
        "data/cssk_guardrail_rule_data.xml",
    ],
    "auto_install": True,
    "installable": True,
}
