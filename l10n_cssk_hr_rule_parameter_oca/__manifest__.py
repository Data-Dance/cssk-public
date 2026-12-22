# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "CZ/SK Payroll — Dated Rule Parameters (OCA Payroll)",
    "version": "19.0.1.0.0",
    "category": "Human Resources/Payroll",
    "summary": "Dated statutory values (rates, ceilings, limits) that the "
    "Czech and Slovak salary rules read on the OCA payroll engine.",
    "author": "Data Dance s.r.o.",
    "website": "https://github.com/Data-Dance/l10n_cssk",
    "license": "AGPL-3",
    "depends": [
        "payroll",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/hr_rule_parameter_views.xml",
    ],
    "installable": True,
}
