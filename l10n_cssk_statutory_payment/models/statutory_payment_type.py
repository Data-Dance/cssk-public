# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class CsskStatutoryPaymentType(models.Model):
    _name = "cssk.statutory.payment.type"
    _description = "Statutory payment type"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(
        required=True,
        help="Stable technical code, used by rules, reports and other modules.",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    category = fields.Selection(
        [
            ("payroll", "Payroll"),
            ("social", "Social insurance"),
            ("health", "Health insurance"),
            ("tax", "Tax"),
            ("bank", "Bank"),
            ("other", "Other"),
        ],
        required=True,
        default="other",
    )
    account_code_prefix = fields.Char(
        string="Default account (code prefix)",
        help="Booking goes to the company's first account whose code starts "
             "with this prefix, unless an account is set below. The Czech and "
             "Slovak charts share their classes (331, 336, 342, 343 ...), so "
             "one prefix serves both.",
    )
    account_id = fields.Many2one(
        "account.account",
        string="Account",
        company_dependent=True,
        help="This company's account for the type. Leave empty to use the "
             "code prefix.",
    )
    period_fallback = fields.Selection(
        [
            ("previous_month", "Month before the payment"),
            ("payment_month", "Month of the payment"),
            ("none", "None"),
        ],
        string="Period when the payment does not state it",
        required=True,
        default="none",
        help="Payroll and insurance are paid in the month after the one they "
             "belong to. Use None where the period cannot be guessed (VAT "
             "may be monthly or quarterly).",
    )
    expected_monthly = fields.Boolean(
        string="Expected every month",
        help="The coverage check reports a month without a payment of this "
             "type, from the first month the company paid one. Net wages, "
             "insurance and wage-tax advances are; VAT is not (it may be "
             "quarterly, or a refund).",
    )
    note = fields.Text(translate=True)

    _code_uniq = models.Constraint("UNIQUE (code)", "The code of a statutory payment type must be unique.")

    @api.model
    def _cssk_by_code(self, code):
        return self.with_context(active_test=False).search([("code", "=", code)], limit=1)

    def _cssk_account(self, company):
        """The account this type books to in ``company``, or an empty recordset."""
        self.ensure_one()
        account = self.with_company(company).account_id
        if account:
            return account
        if not self.account_code_prefix:
            return self.env["account.account"]
        Account = self.env["account.account"].with_company(company)
        return Account.search(
            [
                *Account._check_company_domain(company),
                ("code", "=like", self.account_code_prefix + "%"),
            ],
            order="code",
            limit=1,
        )
