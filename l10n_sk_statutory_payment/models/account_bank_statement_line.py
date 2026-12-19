# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re

from odoo import models

from odoo.addons.l10n_cssk_statutory_payment.models.statutory_payment_rule import cssk_normalize_iban

# SKkk 8180 PPPPPP AAAAAAAAAA with a Finančná správa prefix (500xxx / 501xxx).
FS_IBAN = re.compile(r"^SK\d{2}8180(50[01]\d{3})(\d{10})$")


class AccountBankStatementLine(models.Model):
    _inherit = "account.bank.statement.line"

    def _cssk_auto_book_allowed(self):
        """A tax paid to another taxpayer's account is not the company's tax.

        The prefix names the tax, the ten digits after it name the taxpayer.
        A payment of the owner's personal income tax from the company's
        account carries the right prefix and the wrong taxpayer; booked
        automatically it would land on the company's 341.
        """
        allowed = super()._cssk_auto_book_allowed()
        own = self.company_id.l10n_sk_tax_account_number
        if not allowed or not own:
            return allowed
        match = FS_IBAN.match(cssk_normalize_iban(self.account_number or self.partner_bank_id.acc_number))
        return not match or match.group(2) == own
