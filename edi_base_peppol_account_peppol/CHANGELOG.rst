=========
Changelog
=========

All notable changes to **edi_base_peppol_account_peppol** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[19.0.1.0.0] — 2026-12-08
-------------------------

Added
~~~~~

- **Odoo's own Peppol registration is closed to a company that e-invoices
  through an EDI provider.** Since December 2026 Odoo installs
  ``account_peppol`` for Slovak companies too (``l10n_sk_peppol`` depends on
  it), and its *Activate Peppol* button registers the company with Odoo as its
  access point. A Peppol address can be registered with one access point only,
  so for a company that has *Allow e-invoicing via Peppol* on and a Peppol transport (ePošťák, Editel eXite, GRiT Orion) installed this module:

  - replaces the *Activate Peppol* button in Settings with a line naming the
    provider;
  - answers every other way into the registration form (the *Send* dialog's
    activation prompts, re-registering) with that message, and drops those
    prompts from the *Send* dialog;
  - refuses the registration itself (the wizard's buttons, the identity
    provider's callback, the proxy-user registration), and refuses to let a
    company already sending through Odoo start receiving there.

  To hand a company to Odoo's service, turn *Allow e-invoicing via Peppol* off for it first.
