=====================
CZ VAT Return — Sales
=====================

.. |badge1| image:: https://raster.shields.io/badge/license-AGPL--3-blue.png
    :alt: License: AGPL-3

|badge1|

Bridge between ``l10n_cz_vat_return`` and ``sale``, installed automatically
when both are. 18.0 only.

A sales order line to a VAT-registered business in another member state takes
``0% EU S`` (ř. 21, souhrnné hlášení code 3) for a service and ``0% EU G`` (ř.
20, code 0) for goods, by the product's type. The invoice made from the order
keeps them. The same applies to a cost re-invoiced to the customer from a
vendor bill or an expense.

18.0's Czech chart has one domestic tax per rate for goods and services alike,
so the Intra-Community fiscal position of ``l10n_cz_vat_return`` maps it to
both the goods and the services intra-Community tax and picks one by the kind
of supply, goods when nothing says. Invoice lines say it themselves; order
lines in core do not, and this module passes the product's type. A line without
a product is treated as goods.

Orders already confirmed keep their taxes; "Update Taxes" on the order
recomputes them.

Author
======

* Data Dance s.r.o.
