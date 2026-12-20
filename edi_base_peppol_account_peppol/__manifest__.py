{
    "name": "EDI Base: Peppol beside Odoo's Peppol service",
    "summary": "Keeps Odoo's own Peppol registration away from a company that "
    "e-invoices through an EDI provider: one Peppol address, one access point",
    "author": "Data Dance s.r.o.",
    "version": "18.0.1.0.0",
    "category": "Accounting/Accounting",
    "depends": [
        "edi_base_peppol",
        "account_peppol",
    ],
    "data": [
        "views/res_config_settings_views.xml",
    ],
    "auto_install": True,
    "installable": True,
    "license": "AGPL-3",
}
