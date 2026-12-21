# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Czech Republic - Payroll",
    "version": "19.0.1.27.0",
    "category": "Human Resources/Payroll",
    "summary": "Czech payroll rules for the payroll engine",
    "countries": ["cz"],
    "author": "Data Dance s.r.o., Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/payroll",
    "license": "AGPL-3",
    "depends": [
        "l10n_cz_hr_payroll_base",
        "payroll",
    ],
    "data": [
        "security/ir.model.access.csv",
        "security/hr_payroll_country_security.xml",
        "security/hr_payslip_company_security.xml",
        "data/hr_salary_rule_category_data.xml",
        "data/hr_rule_parameter_data.xml",
        "data/hr_leave_type_data.xml",
        "data/hr_leave_options_data.xml",
        "data/hr_salary_rule_data.xml",
        "data/hr_payroll_structure_data.xml",
        "views/hr_contract_views.xml",
        "views/hr_employee_views.xml",
        "views/hr_payslip_views.xml",
        "views/hr_employee_struct_views.xml",
        "views/hr_leave_type_views.xml",
        "views/hr_rule_parameter_views.xml",
        "views/hr_payroll_cz_annual_tax_recon_views.xml",
    ],
    "demo": [
        "demo/hr_leave_type_demo.xml",
    ],
    "installable": True,
}
