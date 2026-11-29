# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "CZ Daň vybíraná srážkou: vyúčtování, oznámení § 38da, "
            "hlášení o zajištění daně",
    "summary": "The annual statement of tax withheld at the special rate "
               "(DPSVD2, § 38d odst. 9 ZDP) computed from the withholding "
               "account, the notice of income paid abroad (DPSHL1, § 38da) "
               "and the report of tax secured (DPSZD1, § 38e odst. 6), "
               "each exported as EPO XML validated against the official "
               "XSD.",
    "author": "Data Dance s.r.o.",
    "website": "https://www.datadance.eu",
    "version": "19.0.1.1.2",
    "category": "Accounting/Localizations/Reporting",
    "license": "AGPL-3",
    "countries": ["cz"],
    "depends": ["l10n_cz_statutory"],
    "data": [
        "security/ir.model.access.csv",
        "security/l10n_cz_withholding_security.xml",
        "report/dpsvd2_report.xml",
        "report/dpshl1_report.xml",
        "views/l10n_cz_withholding_views.xml",
        "views/l10n_cz_withholding_document_views.xml",
    ],
    "installable": True,
}
