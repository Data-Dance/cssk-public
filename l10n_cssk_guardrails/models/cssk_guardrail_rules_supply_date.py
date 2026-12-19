# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""SUPPLY_DATE_MISMATCH: a taxable supply date (DUZP, deň dodania) that does
not fit the document's other dates.

The date decides the VAT period of a sale and is printed on the control
statement, yet nothing in Odoo compares it with anything. Two ways it goes
wrong unseen: in 19.0 ``l10n_cz`` fills in TODAY, so a backdated invoice gets
the wrong DUZP, and a Slovak invoice without one is taken as supplied on the
invoice date, even when the goods left the month before.
"""

from datetime import timedelta

from odoo import _, api, fields, models
from odoo.tools import date_utils, format_date

from .cssk_guardrail_engine import SALE_TYPES

#: SK § 73 and CZ § 28 both allow 15 days for the invoice: from the supply,
#: or, for supplies to other member states and for summary invoices, from the
#: end of the month. The longer reading is taken, so that no invoice issued in
#: time is called late.
INVOICE_DAYS = 15


def _month(day):
    return (day.year, day.month)


class CsskGuardrailEngine(models.AbstractModel):
    _inherit = "cssk.guardrail.engine"

    @api.model
    def _rule_supply_date_mismatch(self, company, date_from, date_to, records):
        """Customer invoices and credit notes whose taxable supply date
        contradicts the invoice date, the delivery date or, when missing, the
        accounting date.

        A document with no date is judged as supplied on its invoice date,
        which is what the law and the filings take it for; so a Slovak draft
        is warned about before it is confirmed.

        Warning as well: an invoice dated in the first days of a month (the
        company's ``cssk_guardrails_supply_early_days``) whose supply date
        nobody seems to have chosen, see ``_supply_date_unconfirmed``. Info
        once it was sent: the customer has it, and the sweep still lists it.

        Warning: the two dates put the VAT in different months (supply after
        the invoice, invoice issued past the deadline, delivery in another
        month), or the date is missing and the accounting date is in another
        month. Info: the previous month's supply invoiced in time, which is
        ordinary and only worth a look, and a delivery on another day of the
        same month, where the period is right but the printed date is not.

        Left alone: the previous month's supply when the delivery date
        confirms it; the delivery date of a credit note (the original
        delivery) and of a tax document for an advance received (its date is
        the payment); a document with "VAT period declared" filled in, which
        names its period outright. Vendor bills are not judged: the supplier
        set the date.
        """
        out = []
        for move in self._period_moves(company, date_from, date_to,
                                       SALE_TYPES, records):
            # Posting gives a draft without an invoice date today's.
            invoiced = move.invoice_date or (
                move.state == "draft" and fields.Date.context_today(move))
            if not invoiced or (
                    "cssk_vat_deduction_date" in move._fields
                    and move.cssk_vat_deduction_date):
                continue
            entered = ("taxable_supply_date" in move._fields
                       and move.taxable_supply_date)
            supplied = entered or invoiced
            delivered = self._supply_delivery_date(move)
            found = self._supply_date_problems(
                move, invoiced, entered, supplied, delivered)
            if not found:
                continue
            severities = [severity for severity, _text in found]
            out.append({
                "record": move, "partner": move.commercial_partner_id or None,
                "date": self._move_date(move),
                "severity": "warning" if "warning" in severities else "info",
                "desc": _("Taxable supply date does not fit the other dates"),
                "detail": "\n".join(text for _severity, text in found),
                # What the dates amount to, not which field holds them:
                # posting fills an empty Slovak date with the invoice date,
                # and that must not re-open a finding dismissed on the draft.
                "facts": (str(invoiced), str(supplied), str(delivered or ""),
                          str(move.date) if self._supply_date_other_period(
                              move, entered) else ""),
            })
        return out

    @api.model
    def _supply_delivery_date(self, move):
        """The delivery date the supply date should equal, or False."""
        if move.move_type != "out_invoice":
            return False
        if "is_advance_invoice_tax_document" in move._fields \
                and move.is_advance_invoice_tax_document:
            return False
        return move.delivery_date

    @api.model
    def _supply_date_other_period(self, move, entered):
        """No supply date, and an accounting date in another month than the
        invoice date. Without an invoice date the accounting date is only the
        day the draft was created; posting sets both."""
        return bool(not entered and move.invoice_date and move.date
                    and _month(move.date) != _month(move.invoice_date))

    @api.model
    def _supply_date_unconfirmed(self, move, invoiced, entered, delivered):
        """An invoice of the first days of a month whose supply may belong to
        the month before, with nothing showing that anyone considered it.

        The supply date says nothing when it is empty, equals the invoice
        date (posting fills that in for Slovakia), or, in a Czech company, is
        the day the document was created (``l10n_cz`` fills that in). Any
        other date was chosen, and a delivery date answers the question.
        """
        days = move.company_id.cssk_guardrails_supply_early_days
        if move.move_type != "out_invoice" or invoiced.day > days \
                or delivered:
            return False
        if "is_advance_invoice_tax_document" in move._fields \
                and move.is_advance_invoice_tax_document:
            return False
        if not entered or entered == invoiced:
            return True
        created = move.create_date and fields.Datetime.context_timestamp(
            move, move.create_date).date()
        return (self._home(move.company_id) == "CZ" and entered == created
                and _month(entered) == _month(invoiced))

    @api.model
    def _supply_date_problems(self, move, invoiced, entered, supplied,
                              delivered):
        """``[(severity, text)]`` for one document."""
        def show(day):
            return format_date(self.env, day)

        found = []
        if self._supply_date_unconfirmed(move, invoiced, entered, delivered):
            found.append((
                "info" if move.is_move_sent else "warning",
                _("The invoice is dated %(invoice)s, at the beginning of the "
                  "month, and the supply counts as made on %(supply)s. If it "
                  "was made in the previous month, enter that day as the "
                  "taxable supply date: the VAT belongs to the previous "
                  "period.",
                  invoice=show(invoiced), supply=show(supplied))))
        if _month(supplied) > _month(invoiced):
            found.append(("warning", _(
                "The taxable supply date %(supply)s is in a later month than "
                "the invoice date %(invoice)s, so the VAT goes to the later "
                "period. An invoice is normally issued after the supply: check "
                "that the date was not just filled in with the day the "
                "document was entered.",
                supply=show(supplied), invoice=show(invoiced))))
        elif _month(supplied) < _month(invoiced):
            deadline = date_utils.end_of(supplied, "month") + timedelta(
                days=INVOICE_DAYS)
            if invoiced > deadline:
                found.append(("warning", _(
                    "The taxable supply date %(supply)s is in an earlier month "
                    "than the invoice date %(invoice)s, and more than "
                    "%(days)s days passed since the end of that month. The "
                    "VAT belongs to the earlier period, whose return may "
                    "already be filed.",
                    supply=show(supplied), invoice=show(invoiced),
                    days=INVOICE_DAYS)))
            elif delivered != supplied:
                found.append(("info", _(
                    "The taxable supply date %(supply)s is in the month before "
                    "the invoice date %(invoice)s, so the VAT goes to the "
                    "earlier period. That is right if the supply was made "
                    "then.",
                    supply=show(supplied), invoice=show(invoiced))))
        if delivered and delivered != supplied:
            if _month(delivered) != _month(supplied):
                severity = "warning"
                consequence = _(
                    "The VAT is then reported in the wrong period, if the "
                    "delivery date is right.")
            else:
                severity = "info"
                consequence = _(
                    "The VAT period is the same, but the invoice and the "
                    "control statement show the wrong date, if the delivery "
                    "date is right.")
            if entered:
                text = _(
                    "The taxable supply date is %(supply)s, but the goods were "
                    "delivered on %(delivery)s.",
                    supply=show(supplied), delivery=show(delivered))
            else:
                text = _(
                    "No taxable supply date is entered, so the invoice date "
                    "%(supply)s stands for it, but the goods were delivered "
                    "on %(delivery)s.",
                    supply=show(supplied), delivery=show(delivered))
            found.append((severity, "%s %s" % (text, consequence)))
        if self._supply_date_other_period(move, entered):
            found.append(("warning", _(
                "No taxable supply date is entered and the accounting date "
                "%(date)s is in another month than the invoice date "
                "%(invoice)s. The VAT is reported in the period of the "
                "accounting date, although the supply counts as made on the "
                "invoice date.",
                date=show(move.date), invoice=show(invoiced))))
        return found
