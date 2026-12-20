================================================
EDI Base: Peppol beside Odoo's Peppol service
================================================

.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.png
   :alt: License: AGPL-3

**Keeps Odoo's own Peppol registration away from a company that e-invoices
through an EDI provider: one Peppol address, one access point.**

Installs itself when ``edi_base_peppol`` and Odoo's ``account_peppol`` are both
installed. A Peppol address can be registered with one access point only. On
18.0 ``edi_base_peppol`` sends through the installed transport (ePošťák) for
every company of the database, so once a transport is installed this module:

- replaces Odoo's *Activate Peppol* button (Settings → Invoicing → Electronic
  Invoicing) with a line naming the provider;
- answers the other ways into Odoo's registration form (the *Send* dialog's
  activation prompts, re-registering) with that message, and drops those
  prompts from the *Send* dialog;
- refuses the registration itself, and refuses to let a company already
  sending through Odoo start receiving there.

Without a transport installed it changes nothing. To move to Odoo's service,
uninstall the provider's Peppol module first.

Note for test runs: with a transport installed, ten of ``account_peppol``'s own
registration tests are refused by this guard, which is the guard doing its job.
Run Odoo's suite without the transport.

Credits
=======

Authors
-------

* Data Dance s.r.o.
