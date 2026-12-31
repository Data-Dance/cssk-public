# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class CsskCashJournalLine(models.Model):
    _inherit = "cssk.cash.journal.line"

    @api.model
    def _cssk_setoff_row_date(self, company, move):
        """A set-off is written at the closing of the period it was agreed in.

        Opatrenie MF/27076/2007-74, § 14 ods. 7: the receivable and the
        payable leave their books on the day of the set-off, and "v rámci
        uzávierkových účtovných operácií sa účtuje príjem zo započítanej
        pohľadávky podľa § 4 ods. 6 písm. d) a výdavok zo započítaného
        záväzku podľa § 4 ods. 6 písm. e)", where they enter the tax base.
        So the rows carry the last day of the accounting period.
        """
        if company.country_id.code != "SK":
            return super()._cssk_setoff_row_date(company, move)
        return company.compute_fiscalyear_dates(move.date)["date_to"]
