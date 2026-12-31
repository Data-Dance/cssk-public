"""The e-invoice as an option of Odoo's Send & Print.

17.0 port. On 18.0+ Send & Print offers *sending methods* per invoice
(``_get_default_sending_methods`` / ``_is_applicable_to_move``); 17.0 has none
of that: ``account.move.send`` is a wizard with one checkbox per channel,
filled from the wizard into ``invoice_data`` and read back after the PDF is
rendered. So the e-invoice is a checkbox here, the way Odoo's own 17.0
``account_peppol`` adds "Send via PEPPOL".

What stays the same as on 19.0:

* An invoice goes out as an e-invoice when it routes to Peppol
  (``account.move._peppol_route``: the contact's choice, else the company's
  scope) through an installed EDI provider; the decision is per invoice, so a
  batch can mix e-invoices and PDFs.
* Sending generates the UBL and hands it to the provider, exactly as the "Send
  via Peppol" button does (``account.move._peppol_emit``), after the PDF is
  rendered, with the files the user kept in the wizard embedded.
* An invoice already on its way (auto-sent when posted, say) is not sent again.
* Where the e-invoice applies it replaces the email rather than going out
  beside it, unless the user ticks the email as well where every selected
  invoice is an e-invoice.

Odoo's ``account_peppol`` (Peppol through Odoo's IAP service) is not a
dependency and is not installed where this module is used; keeping the two
apart when both are installed is ``edi_base_peppol_account_peppol``'s job on
18.0+, and not ported.
"""

from odoo import _, api, fields, models


class AccountMoveSend(models.TransientModel):
    _inherit = "account.move.send"

    enable_edi_peppol = fields.Boolean(compute="_compute_enable_edi_peppol")
    checkbox_edi_peppol = fields.Boolean(
        string="Send as e-invoice (Peppol)",
        compute="_compute_checkbox_edi_peppol", store=True, readonly=False,
        help="Generate the Peppol BIS 3 e-invoice and hand it to the EDI "
             "provider, for every selected invoice that routes to Peppol.",
    )
    edi_peppol_info = fields.Char(compute="_compute_enable_edi_peppol")

    # ------------------------------------------------------------------
    # which invoices
    # ------------------------------------------------------------------

    @api.model
    def _edi_peppol_applies(self, move):
        """Whether ``move`` goes out as an e-invoice: what 19.0 asks of
        ``_is_applicable_to_company`` and ``_is_applicable_to_move``."""
        return bool(
            move.move_type in ("out_invoice", "out_refund")
            and move.company_id.sudo().peppol_send_enabled
            and move._peppol_provider()
            and move._peppol_route()[0] == "peppol"
        )

    @api.depends("move_ids")
    def _compute_enable_edi_peppol(self):
        for wizard in self:
            applicable = wizard.move_ids.filtered(wizard._edi_peppol_applies)
            wizard.enable_edi_peppol = bool(applicable)
            if applicable and applicable != wizard.move_ids:
                wizard.edi_peppol_info = _(
                    "%(count)s of %(total)s invoices go out as e-invoices; the "
                    "others are not for Peppol.",
                    count=len(applicable), total=len(wizard.move_ids))
            else:
                wizard.edi_peppol_info = False

    @api.depends("enable_edi_peppol")
    def _compute_checkbox_edi_peppol(self):
        for wizard in self:
            wizard.checkbox_edi_peppol = wizard.enable_edi_peppol

    @api.depends("checkbox_edi_peppol")
    def _compute_checkbox_send_mail(self):
        # EXTENDS account: the e-invoice replaces the email default. Only when
        # every selected invoice is an e-invoice: in a mixed batch the others
        # still need their email, and the e-invoiced ones are taken out of the
        # mailing in _hook_if_success instead.
        super()._compute_checkbox_send_mail()
        for wizard in self:
            if (wizard.checkbox_send_mail and wizard.checkbox_edi_peppol
                    and all(wizard._edi_peppol_applies(m) for m in wizard.move_ids)):
                wizard.checkbox_send_mail = False

    @api.depends("checkbox_edi_peppol")
    def _compute_mail_attachments_widget(self):
        # EXTENDS account: only the dependency. The files kept in the widget
        # are embedded in the e-invoice too, so it must stay populated.
        super()._compute_mail_attachments_widget()

    @api.depends("checkbox_edi_peppol")
    def _compute_display_attachments_widget(self):
        # EXTENDS account: show the attachments when the e-invoice goes out
        # alone, because they travel inside it.
        super()._compute_display_attachments_widget()
        for wizard in self:
            if wizard.checkbox_edi_peppol and wizard.mode == "invoice_single":
                wizard.display_attachments_widget = True

    # ------------------------------------------------------------------
    # wizard values (also what the cron reads back for a batch)
    # ------------------------------------------------------------------

    def _get_wizard_values(self):
        # EXTENDS account
        values = super()._get_wizard_values()
        values["send_edi_peppol"] = self.checkbox_edi_peppol
        # The email box starts unticked wherever every invoice is an
        # e-invoice (_compute_checkbox_send_mail), so ticking it there is the
        # user asking for both. Only a mixed batch is ambiguous: there the box
        # is for the invoices that are not e-invoiced.
        values["edi_peppol_and_mail"] = bool(
            self.checkbox_send_mail
            and all(self._edi_peppol_applies(m) for m in self.move_ids))
        return values

    @api.model
    def _get_wizard_vals_restrict_to(self, only_options):
        # EXTENDS account
        values = super()._get_wizard_vals_restrict_to(only_options)
        return {"checkbox_edi_peppol": False, **values}

    # ------------------------------------------------------------------
    # sending
    # ------------------------------------------------------------------

    @api.model
    def _call_web_service_after_invoice_pdf_render(self, invoices_data):
        # EXTENDS account
        super()._call_web_service_after_invoice_pdf_render(invoices_data)
        for invoice, invoice_data in invoices_data.items():
            if (not invoice_data.get("send_edi_peppol")
                    or not self._edi_peppol_applies(invoice)):
                continue
            sent = invoice.sudo().peppol_message_ids.filtered(
                lambda m: m.direction == "out" and m.state in ("queued", "sent"))
            if sent:
                # Already on its way, e.g. auto-sent when posted.
                invoice_data["edi_peppol_emitted"] = True
                continue
            # The files the user kept in the wizard, manual or from the
            # template; _peppol_emit filters them by type and reports what it
            # leaves out. The PDF just rendered (linked only after this step)
            # is handed over so that a copy of it is not embedded either.
            attachments = self.env["ir.attachment"].browse([
                row["id"]
                for row in invoice_data.get("mail_attachments_widget") or ()
                if (row.get("manual") or row.get("mail_template_id"))
                and isinstance(row.get("id"), int)
            ])
            try:
                with self.env.cr.savepoint():
                    invoice._peppol_emit(
                        queue_send=True,
                        attachments=attachments,
                        pdf_raw=(invoice_data.get("pdf_attachment_values")
                                 or {}).get("raw"),
                    )
            except Exception as error:  # noqa: BLE001 - shown in the wizard
                previous = invoice_data.get("error")
                errors = ([previous["error_title"]] + previous.get("errors", [])
                          if isinstance(previous, dict) else [previous] if previous else [])
                invoice_data["error"] = {
                    "error_title": _("The e-invoice could not be sent"),
                    "errors": errors + [str(error)],
                }
            else:
                invoice_data["edi_peppol_emitted"] = True

    def _hook_if_success(self, moves_data, from_cron=False, allow_fallback_pdf=False):
        # EXTENDS account: an e-invoiced invoice is not emailed as well, unless
        # the user asked for both on that one invoice (see _get_wizard_values).
        for move_data in moves_data.values():
            if (move_data.get("edi_peppol_emitted")
                    and not move_data.get("edi_peppol_and_mail")):
                move_data["send_mail"] = False
        return super()._hook_if_success(
            moves_data, from_cron=from_cron, allow_fallback_pdf=allow_fallback_pdf)
