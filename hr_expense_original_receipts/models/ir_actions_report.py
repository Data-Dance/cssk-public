# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import logging
from collections import OrderedDict

from odoo import models
from odoo.tools.misc import format_date, formatLang

from ..tools import receipt_pdf

_logger = logging.getLogger(__name__)

REPORT_NAME = "hr_expense_original_receipts.report_original_receipts"


class IrActionsReport(models.Model):
    _inherit = "ir.actions.report"

    def _render_qweb_pdf_prepare_streams(self, report_ref, data, res_ids=None):
        # OVERRIDE base: this report is the attachments, not a rendered page
        if not res_ids or self._get_report(report_ref).report_name != REPORT_NAME:
            return super()._render_qweb_pdf_prepare_streams(report_ref, data, res_ids=res_ids)

        expenses = self.env["hr.expense"].browse(OrderedDict.fromkeys(res_ids))
        expenses = expenses._original_receipts_sorted()
        streams = OrderedDict()
        missing = []
        for expense in expenses:
            stream, problems = self._original_receipts_stream(expense)
            if stream:
                streams[expense.id] = {"stream": stream, "attachment": None}
            missing += [(self._original_receipts_title(expense), problem) for problem in problems]
        if missing:
            # First, so that nobody takes an incomplete file for a complete one.
            notice = receipt_pdf.notice_pdf(
                self.env._("Not in this file (%s)", len(missing)), missing)
            streams[False] = {"stream": notice, "attachment": None}
            streams.move_to_end(False, last=False)
        return streams

    def _original_receipts_title(self, expense):
        amount = formatLang(
            self.env, expense.total_amount_currency, currency_obj=expense.currency_id)
        if expense.currency_id != expense.company_currency_id:
            amount += " (%s)" % formatLang(
                self.env, expense.total_amount, currency_obj=expense.company_currency_id)
        return " · ".join(filter(None, [
            format_date(self.env, expense.date), expense.name, amount]))

    def _original_receipts_attachments(self, expense):
        """All the files of an expense, oldest first, the same file once."""
        seen = set()
        attachments = self.env["ir.attachment"]
        for attachment in expense.attachment_ids.sorted("id"):
            if attachment.checksum and attachment.checksum in seen:
                continue
            seen.add(attachment.checksum)
            attachments |= attachment
        return attachments

    def _original_receipts_stream(self, expense):
        """``(pdf stream or None, [what could not be printed])`` of one expense."""
        attachments = self._original_receipts_attachments(expense)
        if not attachments:
            return None, [self.env._("No receipt is attached.")]
        local = self._prepare_local_attachments(attachments)
        title = self._original_receipts_title(expense)
        documents, problems = [], []
        for index, attachment in enumerate(attachments, 1):
            raw = attachment in local and attachment.raw
            if not raw:
                problems.append(self.env._("%s: the file is not available.", attachment.name))
                continue
            details = [expense.employee_id.name, attachment.name]
            if len(attachments) > 1:
                details.append(self.env._(
                    "file %(number)s of %(total)s", number=index, total=len(attachments)))

            def page_header(page, pages, details=details):
                page_text = pages > 1 and self.env._(
                    "page %(number)s of %(total)s", number=page, total=pages)
                return title, " · ".join(filter(None, [*details, page_text]))

            try:
                documents.append(receipt_pdf.receipt_pdf(raw, attachment.mimetype, page_header))
            except receipt_pdf.UnsupportedFile:
                problems.append(self.env._(
                    "%s: neither a PDF nor a picture that can be printed.", attachment.name))
            except Exception as error:  # noqa: BLE001 - any parser error of a user's file
                _logger.info("Receipt %s cannot be printed: %s", attachment, error, exc_info=True)
                problems.append(self.env._(
                    "%s: the file is damaged or protected by a password.", attachment.name))
        if not documents:
            return None, problems
        return receipt_pdf.concatenate(documents), problems
