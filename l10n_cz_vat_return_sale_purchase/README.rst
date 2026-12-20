======================================
CZ VAT Return — Subcontracted Services
======================================

.. |badge1| image:: https://raster.shields.io/badge/license-AGPL--3-blue.png
    :alt: License: AGPL-3

|badge1|

Bridge between ``l10n_cz_vat_return_sale`` and ``sale_purchase``, installed
automatically when both are. 18.0 only.

A purchase order that a sold service raises with its subcontractor
(``sale_purchase``) is self-assessed as a received service when the
subcontractor is a VAT-registered business in another member state.

18.0's Czech chart has one domestic tax per rate for goods and services alike,
so the Intra-Community fiscal position of ``l10n_cz_vat_return`` maps it to
both the goods and the services intra-Community tax and picks one by the kind
of supply, goods when nothing says. Invoice lines say it themselves; order
lines in core do not, and this module passes the product's type. A line without
a product is treated as goods.

Existing orders keep their taxes; purchase orders have no "Update Taxes"
button in 18.0, so choose the product again on a line to recompute it.

Author
======

* Data Dance s.r.o.
