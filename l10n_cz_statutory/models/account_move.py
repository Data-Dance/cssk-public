# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Bad-debt VAT corrections: § 46 (creditor), § 74b (debtor), old § 44.

A correction of tax on an unrecoverable receivable is not an ordinary credit
note. The DPHDP3 reports it on its ordinary row and also on its own — ř. 33
for the creditor, ř. 34 for the debtor — and the kontrolní hlášení
reports it in A.4 / B.2 **whatever its amount**, flagged by ``zdph_44``. None
of that can be read off the taxes, which are the ordinary ones, so the
document says it.
"""

from datetime import date

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

#: The old § 44 applies to receivables from supplies made while it was in
#: force: the wording valid to 31. 3. 2019.
OLD_SECTION_44_END = date(2019, 3, 31)

#: The kontrolní hlášení tells S, F and L apart for periods from this day
#: (vyhláška č. 254/2026 Sb.; DPHKH1 03.01.17 of 20. 11. 2026). The period of
#: the statement decides, not the day it is filed: one for an earlier period,
#: a následné hlášení too, takes N, P and A only.
KH_CORRECTION_KINDS_FROM = date(2027, 1, 1)

#: The kinds that correct tax on an unrecoverable or overdue receivable, and
#: so reach ř. 33 / ř. 34 of the DPHDP3. L does not: § 42a and § 74a are the
#: ordinary corrections of a person whose registration has ended.
BAD_DEBT_KINDS = ("P", "S", "F", "A")


class AccountMove(models.Model):
    _inherit = "account.move"

    l10n_cz_bad_debt = fields.Selection(
        [("P", "Oprava u nedobytné pohledávky (§ 46 / § 74b)"),
         ("S", "Drobná pohledávka (§ 46 odst. 1 písm. i)) / pohledávka po "
               "splatnosti (§ 74b odst. 3 a 4)"),
         ("F", "Oprava věřitele, který přestal být plátcem (§ 46fa)"),
         ("L", "Oprava osoby, která přestala být plátcem (§ 42a / § 74a)"),
         ("A", "Oprava podle § 44 ve znění do 31. 3. 2019")],
        string="Oprava u nedobytné pohledávky",
        copy=False,
        tracking=True,
        help="Marks a correction of tax on an unrecoverable receivable. The "
        "creditor's correction is § 46 and following, the debtor's § 74b "
        "(§ 74a before 1. 1. 2025); 'A' is the old § 44 and only for "
        "supplies made up to 31. 3. 2019.\n\n"
        "It stays on its ordinary DPHDP3 row and its tax is also shown on "
        "ř. 33 (creditor) or ř. 34 (debtor), and the kontrolní hlášení reports it in A.4 / B.2 "
        "with zdph_44 set, whatever the amount. The correction of a former "
        "payer (§ 42a / § 74a) is no bad debt and is not shown on ř. 33 / "
        "ř. 34.\n\n"
        "The kontrolní hlášení tells S, F and L apart for periods from "
        "1. 1. 2027 only.",
    )

    def _l10n_cz_correction_kind(self):
        """The kind of correction this document is, one of the values of
        ``l10n_cz_bad_debt`` or False.

        The field, unless another module knows better:
        ``l10n_cz_vat_return`` tells a small or overdue receivable (S) from
        the § 46 ground and the § 74b document behind a plain P."""
        self.ensure_one()
        return self.l10n_cz_bad_debt

    def _l10n_cz_zdph_44(self, date_from):
        """``zdph_44`` of the document's A.4 / B.2 row in the kontrolní
        hlášení for the period starting on ``date_from``."""
        self.ensure_one()
        kind = self._l10n_cz_correction_kind() or "N"
        if date_from >= KH_CORRECTION_KINDS_FROM:
            return kind
        # Until 2026 P was all of "§ 46 a násl." and § 74b, and the
        # corrections of § 42a / § 74a had no flag.
        return {"S": "P", "F": "P", "L": "N"}.get(kind, kind)

    def _l10n_cz_bad_debt_origin_date(self):
        """Date of the supply being corrected: the corrected document's DUZP."""
        self.ensure_one()
        origin = self.reversed_entry_id
        if not origin:
            return None
        return origin.taxable_supply_date or origin.invoice_date or origin.date

    @api.constrains("l10n_cz_bad_debt", "reversed_entry_id", "move_type")
    def _check_l10n_cz_bad_debt(self):
        for move in self.filtered("l10n_cz_bad_debt"):
            if move.company_id.account_fiscal_country_id.code != "CZ":
                raise ValidationError(_(
                    "%s: the bad-debt correction flag is Czech; the company "
                    "does not file Czech VAT.", move.display_name))
            if move.l10n_cz_bad_debt == "F" and move.is_purchase_document(
                    include_receipts=True):
                raise ValidationError(_(
                    "%s: § 46fa is the creditor's correction and has no "
                    "place on a received document. A debtor who is no longer "
                    "a payer corrects under § 74a (L).", move.display_name))
            if move.l10n_cz_bad_debt != "A":
                continue
            origin_date = move._l10n_cz_bad_debt_origin_date()
            if origin_date and origin_date > OLD_SECTION_44_END:
                raise ValidationError(_(
                    "%(move)s: a correction under the old § 44 (zdph_44 = A) is "
                    "only for supplies made up to 31. 3. 2019; the corrected "
                    "document is dated %(date)s. Use § 46 / § 74b (P).",
                    move=move.display_name, date=origin_date))
