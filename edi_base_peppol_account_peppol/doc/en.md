---
title: Peppol beside Odoo's Peppol service
summary: Keeps Odoo's own Peppol registration away from a company that e-invoices through an EDI provider, so its Peppol address stays on one access point.
verified: 19.0.1.0.0
family: edi_base_peppol#odoo-peppol
---

Installs itself when [module:edi_base_peppol](module:edi_base_peppol) and Odoo's own Peppol service (`account_peppol`) are both installed. For a company with *Allow e-invoicing via Peppol* on and a transport installed, it replaces Odoo's *Activate Peppol* button with a line naming the provider, answers the *Send* dialog's activation prompts with that message, and refuses Odoo's registration. Turn the switch off to hand a company to Odoo's service.
