# -*- coding: utf-8 -*-
{
    'name': "Slovakia - Peppol BIS Billing 3.0 (eFaktúra)",
    'version': '19.0.3.9.0',
    'category': 'Accounting/Localizations/EDI',
    'summary': "Slovak e-invoicing: Peppol BIS Billing 3.0 / UBL 2.1 export",
    'description': """
Slovak electronic invoicing (eFaktúra)
======================================

Enables the Peppol BIS Billing 3.0 (UBL 2.1 / EN 16931) format for Slovak
companies, as required by the mandatory Slovak e-invoicing regime
(domestic B2B from 1 January 2027).

Slovakia has **no national billing CIUS**: the file is unmodified Peppol BIS
Billing 3.0, with no Slovak validation rule on top. Slovak law still asks for
more than EN 16931 does, and Finančná správa lists it term by term in its
"Transpozície štandardu Peppol BIS v podmienkach Slovenskej legislatívy"
(the version followed is pinned in ``data/TRANSPOSITION_VERSION``). The
module fills those terms and refuses a document that lacks them. It:

* registers the format for Slovakia and makes it the one suggested for
  Slovak partners, ahead of Odoo's generic Peppol format;
* identifies Slovak parties by Peppol EAS ``0245`` + DIČ, using Odoo's own
  DIČ field and EAS mapping from ``l10n_sk_peppol``, and moves partners still
  on ``9950`` + IČ DPH onto it once their DIČ is known;
* provides ``account.edi.xml.ubl_sk`` as a stable extension point for any
  future Slovak-specific tweaks;
* maps the Slovak *variabilný symbol* (VS) onto ``cac:PaymentMeans/cbc:PaymentID``
  (BT-83) for bank reconciliation.

Out of scope (handled by a certified Peppol Access Point, not the ERP):
the Slovak Tax Data Document (TDD, ``urn:peppol:taxdata:sk-1``) and the
5-corner CTC reporting to Finančná správa.
""",
    'author': "Data Dance s.r.o.",
    'website': "https://www.datadance.eu",
    'license': "AGPL-3",
    'depends': [
        'account_edi_ubl_cii',
        'l10n_sk',
        # Odoo's: res.partner.l10n_sk_dic — the number Peppol EAS 0245
        # designates — and core's EAS mapping onto it (odoo/odoo#275798)
        'l10n_sk_peppol',
    ],
    'data': [
        'data/ir_actions_server.xml',
        'views/account_move_views.xml',
        'views/res_partner_views.xml',
    ],
    'installable': True,
    # Auto-installs once a Slovak CoA and the UBL/CII engine are both present,
    # mirroring l10n_ro_edi / l10n_pl_edi.
    'auto_install': True,
    'post_init_hook': 'post_init_hook',
    'uninstall_hook': 'uninstall_hook',
}
