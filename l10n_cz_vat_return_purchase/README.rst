=========================
CZ VAT Return — Purchases
=========================

.. |badge1| image:: https://raster.shields.io/badge/license-AGPL--3-blue.png
    :alt: License: AGPL-3

|badge1|

Bridge between ``l10n_cz_vat_return`` and ``purchase``, installed automatically
when both are. 18.0 only.

A purchase order line from a VAT-registered business in another member state is
self-assessed as a received service (``21% EU S`` / ``12% EU S``, ř. 5/6) for a
service and as an acquisition of goods (``21% EU G`` / ``12% EU G``, ř. 3/4)
for goods, by the product's type. Lines created by a procurement (reordering
rules, make to order, dropship) too.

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
