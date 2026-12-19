"""The e-invoice as a method of Odoo's Send & Print.

``edi_peppol`` is offered and checked by default when the invoice routes to
Peppol (``account.move._peppol_route``: the contact's choice, else the
company's scope); sending through it generates the UBL and hands it to the
installed EDI provider. It is the only way to send one by hand. Once the
e-invoice is on its way or delivered the method is no longer applicable, and
the dialog shows it greyed out with the reason (``account.move.send.wizard``).

If Odoo's own ``account_peppol`` is installed too, its ``peppol`` method is
taken out of the defaults wherever ours applies: one invoice, one access point.
"""

from odoo import api, models


class AccountMoveSend(models.AbstractModel):
    _inherit = "account.move.send"

    @api.model
    def _get_default_sending_methods(self, move) -> set:
        methods = super()._get_default_sending_methods(move)
        # By the route alone, also once the e-invoice has gone: a batch or a
        # scheduled send must not fall back to e-mailing a customer who has
        # it already.
        if self._edi_peppol_is_routed(move):
            customer = move.commercial_partner_id.with_company(move.company_id)
            if not customer.invoice_sending_method:
                # Nothing chosen on the contact: the e-invoice replaces the
                # email default rather than going out beside it.
                methods.discard("email")
            methods.add("edi_peppol")
            methods.discard("peppol")
        return methods

    @api.model
    def _get_default_invoice_edi_format(self, move, **kwargs) -> str:
        """The format the e-invoice will have, where the contact names none:
        the Peppol format ``_peppol_emit`` exports with, as core's
        ``account_peppol`` defaults its own method to BIS 3. Without it a
        contact with no format gets no attachment list in Send & Print, and
        the files added there never reach the e-invoice."""
        edi_format = super()._get_default_invoice_edi_format(move, **kwargs)
        if (not edi_format
                and "edi_peppol" in (kwargs.get("sending_methods") or ())
                and move.move_type in ("out_invoice", "out_refund")):
            return move._peppol_edi_format()
        return edi_format

    @api.model
    def _is_applicable_to_company(self, method, company):
        if method == "edi_peppol":
            return bool(company.sudo().peppol_send_enabled)
        return super()._is_applicable_to_company(method, company)

    @api.model
    def _edi_peppol_is_routed(self, move):
        """Whether this document belongs on Peppol and can be sent there."""
        return bool(
            move.move_type in ("out_invoice", "out_refund")
            and move._peppol_provider()
            and move._peppol_route()[0] == "peppol"
        )

    @api.model
    def _is_applicable_to_move(self, method, move, **move_data):
        if method == "edi_peppol":
            return (self._edi_peppol_is_routed(move)
                    and not move._peppol_outbound_taken())
        return super()._is_applicable_to_move(method, move, **move_data)

    def _call_web_service_after_invoice_pdf_render(self, invoices_data):
        super()._call_web_service_after_invoice_pdf_render(invoices_data)
        for invoice, invoice_data in invoices_data.items():
            if ("edi_peppol" not in invoice_data.get("sending_methods", ())
                    or not self._is_applicable_to_move("edi_peppol", invoice)):
                # Not a Peppol document, or its e-invoice is already on its
                # way, e.g. auto-sent when posted.
                continue
            # The files the user kept in the wizard, manual or from the
            # template, as core's _get_ubl_available_attachments picks them;
            # _peppol_emit filters them by type and reports what it leaves
            # out. The PDF just rendered (linked only after this step) is
            # handed over: it travels first in the e-invoice.
            attachments = self.env["ir.attachment"].browse([
                row["id"]
                for row in invoice_data.get("mail_attachments_widget") or ()
                if (row.get("manual") or row.get("mail_template_id"))
                and not row.get("skip")
                and isinstance(row.get("id"), int)
            ])
            # Chips the user removed: core keeps a protected row with
            # ``skip`` and leaves it out of the e-mail by name; the e-invoice
            # follows. The invoice PDF is not among the extras filtered.
            skipped = [row for row in invoice_data.get("mail_attachments_widget") or ()
                       if row.get("skip") and not row.get("manual")]
            removed = (
                {row["id"] for row in skipped if isinstance(row.get("id"), int)},
                {row["name"] for row in skipped if row.get("name")},
            )
            try:
                with self.env.cr.savepoint():
                    invoice._peppol_emit(
                        queue_send=True,
                        attachments=attachments,
                        pdf_values=invoice_data.get("pdf_attachment_values"),
                        removed=removed,
                    )
            except Exception as error:  # noqa: BLE001 - shown in the wizard
                previous = invoice_data.get("error")
                errors = ([previous["error_title"]] + previous.get("errors", [])
                          if isinstance(previous, dict) else [previous] if previous else [])
                invoice_data["error"] = {
                    "error_title": invoice.env._("The e-invoice could not be sent"),
                    "errors": errors + [str(error)],
                }
