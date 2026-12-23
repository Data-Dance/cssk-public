from collections import Counter

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tools.misc import format_date

from ..tools import advance_tax_doc_deadline


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _get_advance_invoice_send_template(self):
        self.ensure_one()
        return self.env.ref(
            "sale_order_advance_invoice.email_template_edi_advance_invoice",
            raise_if_not_found=False,
        )

    def _get_advance_invoice_confirmation_template(self):
        self.ensure_one()
        return self.env.ref(
            "sale_order_advance_invoice.mail_template_advance_invoice_confirmation",
            raise_if_not_found=False,
        )

    def _get_advance_invoice_payment_template(self):
        self.ensure_one()
        return self.env.ref(
            "sale_order_advance_invoice.mail_template_advance_invoice_payment_executed",
            raise_if_not_found=False,
        )

    def _find_mail_template(self):
        self.ensure_one()
        if self.is_advance_invoice:
            return self._get_advance_invoice_send_template()
        return super()._find_mail_template()

    def _get_confirmation_template(self):
        self.ensure_one()
        if self.is_advance_invoice:
            return self._get_advance_invoice_confirmation_template()
        return super()._get_confirmation_template()

    def _send_payment_succeeded_for_order_mail(self):
        default_template = self.env.ref(
            "sale.mail_template_sale_payment_executed",
            raise_if_not_found=False,
        )
        for order in self:
            mail_template = (
                order._get_advance_invoice_payment_template()
                if order.is_advance_invoice
                else default_template
            )
            order._send_order_notification_mail(mail_template)

    def _prepare_invoice(self):
        values = super()._prepare_invoice()
        if self.is_advance_invoice:
            journal = self.company_id.advance_invoice_journal_id
            if journal:
                values["journal_id"] = journal.id
        return values

    def _get_copiable_order_lines(self):
        """Exclude advance-invoice tracking section/lines from duplicated quotations/orders."""
        lines = super()._get_copiable_order_lines()
        if self.is_advance_invoice:
            return lines
        return lines.filtered(
            lambda l: not l.is_advance_tracking
            and not l.advance_source_order_id
        )


    is_advance_invoice = fields.Boolean(string="Advance Invoice")
    advance_invoice_long_term = fields.Boolean(
        string="Long-term Advance",
        copy=False,
        help="Settle this advance against the long-term received-advance account "
        "(e.g. 475) instead of the short-term one (e.g. 324). Used when the "
        "advance will be settled after more than one year.",
    )
    advance_invoice_parent_order_id = fields.Many2one(
        "sale.order",
        string="Sale Order",
        ondelete="restrict",
    )
    advance_invoice_ids = fields.One2many(
        "sale.order",
        "advance_invoice_parent_order_id",
        string="Advance Invoices",
    )
    advance_invoice_count = fields.Integer(
        compute="_compute_advance_invoice_count",
    )
    advance_invoice_accounting_status = fields.Selection(
        selection=[
            ("nothing_to_account", "Nothing to Account"),
            ("waiting", "Waiting"),
            ("accounted", "Accounted"),
            ("cancel", "Cancelled"),
        ],
        string="Accounting Status",
        compute="_compute_accounting_status",
        store=True,
    )
    advance_invoice_paid_date = fields.Date(
        string="Paid Date",
        compute="_compute_advance_invoice_paid_date",
        store=True,
    )
    advance_invoice_payment_status = fields.Selection(
        selection=[
            ("none", "Not Paid"),
            ("paid_partially", "Partially Paid"),
            ("paid_fully", "Fully Paid"),
            ("overpaid", "Overpaid"),
            ("cancelled", "Cancelled"),
        ],
        string="Payment Status",
        compute="_compute_advance_invoice_payment_status",
        store=True,
    )
    advance_tracking_line_ids = fields.One2many(
        "sale.order.line",
        "advance_source_order_id",
        string="Tracking Lines",
        help="Lines on the advanced order through which final invoices "
        "deduct this advance.",
    )
    advance_invoice_deduction_status = fields.Selection(
        selection=[
            ("none", "Not Deducted"),
            ("partially", "Partly Deducted"),
            ("fully", "Fully Deducted"),
        ],
        string="Deduction Status",
        compute="_compute_advance_invoice_deduction_status",
        store=True,
        help="How much of the advance received posted final invoices have "
        "deducted. A draft invoice has deducted nothing yet.",
    )
    advance_invoice_date_due = fields.Date(
        string="Due Date",
        compute="_compute_advance_invoice_date_due",
        store=True,
        readonly=False,
        copy=False,
    )
    advance_invoice_accounting_date_due = fields.Date(
        string="Accounting Date Due",
        compute="_compute_advance_invoice_accounting_date_due",
        store=True,
    )
    advance_invoice_partner_bank_id = fields.Many2one(
        "res.partner.bank",
        string="Bank Account",
        compute="_compute_advance_invoice_partner_bank_id",
        store=True,
        readonly=False,
    )
    advance_invoice_qr_code_method = fields.Selection(
        string="Payment QR-code",
        copy=False,
        selection=lambda self: self.env["res.partner.bank"].get_available_qr_methods_in_sequence(),
        compute="_compute_advance_invoice_qr_code_method",
        store=True,
        readonly=False,
        help="Type of QR-code to be generated for the payment of this advance invoice when printing it. "
             "If left blank, the first available and usable method will be used.",
    )
    advance_invoice_display_qr_code = fields.Boolean(
        string="Display QR-code",
        compute="_compute_advance_invoice_display_qr_code",
    )
    show_manual_transfer_link = fields.Boolean(
        compute="_compute_show_manual_transfer_link",
    )
    advance_clearing_transfer_ids = fields.Many2many(
        "account.move",
        "sale_order_advance_clearing_transfer_rel",
        "order_id",
        "move_id",
        string="Clearing Transfers",
        copy=False,
        help="Entries that moved payments attached with Link Manual Transfer "
        "from the receivable to the advance clearing account.",
    )

    def _create_advance_invoice_section_line_if_needed(self):
        self.ensure_one()
        if any(
            line.display_type == 'line_section' and line.is_advance_tracking
            for line in self.order_line
        ):
            return

        env = self.with_context(lang=self.partner_id.lang).env
        sequence = max(self.order_line.mapped('sequence') or [10]) + 1
        self.env['sale.order.line'].with_context(sale_no_log_for_new_lines=True).create({
            'order_id': self.id,
            'display_type': 'line_section',
            'name': env._("Advance Invoices"),
            'sequence': sequence,
            'is_advance_tracking': True,
        })

    def _add_advance_invoice_tracking_line(self, advance_invoice):
        self.ensure_one()
        if self.is_advance_invoice:
            return

        existing = self.order_line.filtered(
            lambda line: line.advance_source_order_id.id == advance_invoice.id
        )
        if existing:
            self._sync_advance_tracking_line_from_advance(advance_invoice)
            return

        self._create_advance_invoice_section_line_if_needed()
        sequence = max(self.order_line.mapped('sequence') or [10]) + 1
        advance_product = self._get_advance_product()
        self.env['sale.order.line'].with_context(sale_no_log_for_new_lines=True).create({
            'order_id': self.id,
            'product_id': advance_product.id,
            'product_uom_id': advance_product.uom_id.id,
            'product_uom_qty': 0.0,
            'price_unit': self._get_advance_tracking_line_price_unit(advance_invoice),
            'name': self._get_advance_tracking_line_description(advance_invoice),
            'sequence': sequence,
            'is_advance_tracking': True,
            'advance_source_order_id': advance_invoice.id,
        })

    def _get_advance_tracking_line_price_unit(self, advance_invoice):
        return advance_invoice.amount_untaxed

    def _get_advance_tracking_line_quantity(self, advance_invoice):
        return 0.0

    def _get_advance_tracking_line_description(self, advance_invoice):
        env = self.with_context(lang=self.partner_id.lang).env
        tracking_state = self._get_advance_tracking_state(advance_invoice)
        if tracking_state == 'draft':
            description = env._(
                "Advance Invoice %(name)s: %(date)s (Draft)",
                name=advance_invoice.name,
                date=format_date(env, advance_invoice.create_date.date()) if advance_invoice.create_date else '',
            )
        elif tracking_state == 'cancel':
            description = env._("Advance Invoice %(name)s (Cancelled)", name=advance_invoice.name)
        else:
            description = env._("Advance Invoice %(name)s", name=advance_invoice.name)

        if advance_invoice.advance_invoice_paid_date:
            paid_date = format_date(env, advance_invoice.advance_invoice_paid_date)
            description = env._("%(description)s - paid on %(date)s", description=description, date=paid_date)

        posted_invoices = advance_invoice.invoice_ids.filtered(
            lambda inv: inv.move_type == 'out_invoice' and inv.state == 'posted'
        )
        if posted_invoices:
            invoice_names = ', '.join(posted_invoices.mapped('name'))
            description = env._("%(description)s, Tax Document %(name)s", description=description, name=invoice_names)

        return description

    def _get_advance_tracking_state(self, advance_invoice):
        invoices = advance_invoice.invoice_ids.filtered(lambda inv: inv.move_type == 'out_invoice')
        if invoices:
            if all(inv.state == 'draft' for inv in invoices):
                return 'draft'
            if all(inv.state == 'cancel' for inv in invoices):
                return 'cancel'
            return ''

        if advance_invoice.state == 'draft':
            return 'draft'
        if advance_invoice.state == 'cancel':
            return 'cancel'
        return ''

    def _sync_advance_tracking_line_from_advance(self, advance_invoice):
        self.ensure_one()
        tracking_lines = self.order_line.filtered(
            lambda l: l.is_advance_tracking and l.advance_source_order_id.id == advance_invoice.id
        )
        if not tracking_lines:
            return

        tracking_lines.write({
            'name': self._get_advance_tracking_line_description(advance_invoice),
            'product_uom_qty': 0.0,
            'price_unit': self._get_advance_tracking_line_price_unit(advance_invoice),
        })
        tracking_lines._compute_qty_to_invoice()
        tracking_lines._compute_invoice_status()

    def _cleanup_advance_tracking_section_if_empty(self):
        self.ensure_one()
        has_tracking_lines = bool(
            self.order_line.filtered(
                lambda l: l.is_advance_tracking and not l.display_type
            )
        )
        if has_tracking_lines:
            return

        empty_sections = self.order_line.filtered(
            lambda l: l.is_advance_tracking and l.display_type == 'line_section'
        )
        if empty_sections:
            empty_sections.with_context(sale_no_log_for_new_lines=True).unlink()

    def _get_fallback_provider(self):
        """Provider for a transaction recorded after the fact: a payment
        registered by hand or matched from a bank statement, which is a
        bank transfer as often as not.

        Wire transfer goes first (``payment_custom``, duck-typed since it
        is not a dependency). A provider with code ``none`` is not an
        offline provider: Odoo keeps one such placeholder for every
        provider module that is not installed (SEPA Direct Debit, Stripe,
        ...), and picking the first of them labelled bank transfers
        "SEPA Direct Debit". They are the last resort, enabled ones first.
        """
        self.ensure_one()
        Provider = self.env["payment.provider"]
        company = [("company_id", "=", self.company_id.id)]

        def best(providers):
            return providers.sorted(
                lambda p: (p.state != "enabled", p.state != "test", p.sequence, p.id)
            )[:1]

        if "custom_mode" in Provider._fields:
            provider = best(Provider.search(company + [
                ("code", "=", "custom"),
                ("custom_mode", "=", "wire_transfer"),
            ]))
            if provider:
                return provider
        provider = best(Provider.search(company + [("code", "=", "none")]))
        if provider:
            return provider
        return best(Provider.search(company))

    def _get_pending_transfer_transaction(self, payment):
        """The customer's own transfer that ``payment`` settles: an offline
        (custom provider, e.g. wire transfer) transaction of this order,
        still draft or pending, not yet tied to a payment, for the same
        currency and amount. A customer who chose *Wire Transfer* on the
        portal leaves exactly that behind."""
        self.ensure_one()
        if payment.payment_type != "inbound":
            return self.env["payment.transaction"]
        return self._open_transfer_transactions().filtered(
            lambda tx: tx.currency_id == payment.currency_id
            and not tx.currency_id.compare_amounts(tx.amount, abs(payment.amount))
        ).sorted("id")[-1:]

    def _open_transfer_transactions(self):
        """This order's own wire transfers still waiting for money: draft or
        pending, not tied to a payment, and not shared with another order
        (a transfer for several orders is not this order's to settle).
        Cash on Delivery is a custom provider too, but not a transfer."""
        self.ensure_one()
        return self.transaction_ids.filtered(
            lambda tx: tx.state in ("draft", "pending")
            and tx.provider_code == "custom"
            and getattr(tx.provider_id, "custom_mode", "wire_transfer") == "wire_transfer"
            and not tx.payment_id
            and tx.sale_order_ids == self
        )

    def _cancel_settled_transfer_transactions(self):
        """Once the order is fully paid, the offline transactions still
        waiting for money will never get it: cancel them, or they stay
        "pending" on the order and in the portal for good.

        Summed from the transactions rather than read from ``amount_paid``,
        which depends on ``transaction_ids`` only and so is not recomputed
        when a transaction changes state in the same transaction. Only the
        order's own transactions count: one shared with other orders pays
        them too, so its full amount is not this order's."""
        for order in self:
            paid = sum(
                tx.amount for tx in order.transaction_ids
                if tx.state in ("authorized", "done") and tx.sale_order_ids == order
            )
            if order.currency_id.compare_amounts(paid, order.amount_total) < 0:
                continue
            leftovers = order._open_transfer_transactions()
            if leftovers:
                leftovers.sudo()._set_canceled(
                    state_message=_("The order was paid by another payment.")
                )

    def _get_payment_method_for_provider(self, provider):
        payment_method = provider.with_context(active_test=False).payment_method_ids[:1]
        if payment_method:
            return payment_method

        payment_method = self.env["payment.method"].with_context(active_test=False).search([
            ("code", "=", "bank_transfer"),
        ], limit=1)
        if payment_method:
            return payment_method

        return self.env["payment.method"].with_context(active_test=False).search([], limit=1)

    def _create_transaction_from_payment(self, payment):
        self.ensure_one()
        provider = payment.payment_method_line_id.payment_provider_id or self._get_fallback_provider()
        if not provider:
            raise UserError(_("No payment provider was found to create the transaction link."))

        payment_method = self._get_payment_method_for_provider(provider)
        if not payment_method:
            raise UserError(_("No payment method was found to create the transaction link."))

        reference_prefix = payment.memo or payment.name or self.name
        reference = self.env["payment.transaction"].sudo()._compute_reference(
            provider.code,
            prefix=reference_prefix,
            sale_order_ids=[Command.set([self.id])],
        )

        tx_values = {
            "provider_id": provider.id,
            "payment_method_id": payment_method.id,
            "reference": reference,
            "amount": abs(payment.amount),
            "currency_id": payment.currency_id.id,
            "partner_id": payment.partner_id.id,
            "operation": "offline",
            "state": "done",
            "is_post_processed": True,
            "payment_id": payment.id,
            "sale_order_ids": [Command.set([self.id])],
        }
        if "invoice_ids" in self.env["payment.transaction"]._fields:
            invoices = self.invoice_ids.filtered(
                lambda inv: inv.move_type == "out_invoice" and inv.state != "cancel"
            )
            if invoices:
                tx_values["invoice_ids"] = [Command.set(invoices.ids)]

        return self.env["payment.transaction"].sudo().create(tx_values)

    def _link_payment_to_transaction(self, payment):
        self.ensure_one()
        tx = payment.payment_transaction_id
        if tx:
            tx_values = {"sale_order_ids": [Command.link(self.id)]}
            if "invoice_ids" in tx._fields:
                invoices = self.invoice_ids.filtered(
                    lambda inv: inv.move_type == "out_invoice" and inv.state != "cancel"
                )
                if invoices:
                    tx_values["invoice_ids"] = [Command.set(invoices.ids)]
            tx.sudo().write(tx_values)
            return tx
        tx = self._get_pending_transfer_transaction(payment)
        if tx:
            # done and already post-processed, as a transaction created
            # from the payment is: post-processing would create a second
            # payment for a done transaction without one
            tx_values = {
                "payment_id": payment.id,
                "state": "done",
                "is_post_processed": True,
                "last_state_change": fields.Datetime.now(),
            }
            if "invoice_ids" in tx._fields:
                invoices = self.invoice_ids.filtered(
                    lambda inv: inv.move_type == "out_invoice" and inv.state != "cancel"
                )
                if invoices:
                    tx_values["invoice_ids"] = [Command.set(invoices.ids)]
            tx.sudo().write(tx_values)
            # the order's transaction_ids did not change, so nothing that
            # depends on them (amount_paid, the advance statuses) would be
            # recomputed: say they did
            self.modified(["transaction_ids"])
        else:
            tx = self._create_transaction_from_payment(payment)
        self._cancel_settled_transfer_transactions()
        return tx

    def _move_advance_payment_to_clearing(self, payment):
        """Carry a payment booked to the customer's receivable over to the
        advance clearing account, so the tax document meets it there.

        A payment attached with *Link Manual Transfer* was booked before
        anyone knew it paid an advance, usually to the receivable. Its open
        receivable leg is cleared by a transfer entry - receivable to
        clearing - in a miscellaneous journal, and the transfer's clearing
        leg is what the tax document reconciles with. Returns the posted
        transfer, or nothing when there is nothing to carry over.
        """
        self.ensure_one()
        company = self.company_id
        clearing = company.advance_received_account_id
        if not clearing or payment.destination_account_id == clearing:
            return self.env["account.move"]
        open_lines = payment.move_id.line_ids.filtered(
            lambda line: line.account_id == payment.destination_account_id
            and not line.reconciled
        )
        if not open_lines or payment.move_id.state != "posted":
            return self.env["account.move"]
        journal = self.env["account.journal"].search([
            ("company_id", "=", company.id),
            ("type", "=", "general"),
            ("id", "!=", company.advance_invoice_journal_id.id),
        ], order="sequence, id", limit=1)
        if not journal:
            return self.env["account.move"]
        partner = payment.partner_id.commercial_partner_id
        label = _("Advance %(name)s: payment %(payment)s to the clearing account",
                  name=self.name, payment=payment.name)
        line_vals = []
        for line in open_lines:
            common = {
                "name": label,
                "partner_id": partner.id,
                "currency_id": line.currency_id.id,
            }
            line_vals += [
                Command.create(dict(common,
                    account_id=line.account_id.id,
                    balance=-line.amount_residual,
                    amount_currency=-line.amount_residual_currency,
                )),
                Command.create(dict(common,
                    account_id=clearing.id,
                    balance=line.amount_residual,
                    amount_currency=line.amount_residual_currency,
                )),
            ]
        transfer = self.env["account.move"].create({
            "move_type": "entry",
            "journal_id": journal.id,
            "date": payment.date,
            "ref": label,
            "line_ids": line_vals,
        })
        transfer.action_post()
        for line in open_lines:
            (line | transfer.line_ids.filtered(
                lambda l, account=line.account_id: l.account_id == account
                and not l.reconciled
            )[:1]).reconcile()
        self.advance_clearing_transfer_ids = [Command.link(transfer.id)]
        return transfer

    def _get_advance_product(self):
        product_tmpl = self.env.ref(
            'sale_order_advance_invoice.product_advance_invoice',
            raise_if_not_found=False,
        )
        if not product_tmpl:
            ProductTemplate = self.env['product.template'].sudo()
            product_tmpl = ProductTemplate.search([
                ('name', '=', 'Advance'),
                ('type', '=', 'service'),
            ], limit=1)
            if not product_tmpl:
                vals = {
                    'name': 'Advance',
                    'type': 'service',
                    'sale_ok': True,
                    'purchase_ok': False,
                }
                if 'publish_date' in ProductTemplate._fields:
                    vals['publish_date'] = fields.Datetime.now()
                # website_sale adds a required, NOT NULL base_unit_count whose
                # default is not applied on a bare template create (no variant
                # yet): set it explicitly when the field is present.
                if 'base_unit_count' in ProductTemplate._fields:
                    vals['base_unit_count'] = 0
                product_tmpl = ProductTemplate.create(vals)
                created = True
            else:
                created = False

            self.env['ir.model.data'].sudo().search([
                ('module', '=', 'sale_order_advance_invoice'),
                ('name', '=', 'product_advance_invoice'),
            ], limit=1) or self.env['ir.model.data'].sudo().create({
                'module': 'sale_order_advance_invoice',
                'name': 'product_advance_invoice',
                'model': 'product.template',
                'res_id': product_tmpl.id,
                'noupdate': True,
            })
            if created:
                product_tmpl._advance_load_name_translations()

        return product_tmpl.product_variant_id

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Apply action context defaults for advance invoice creation if not explicitly provided
            vals.setdefault('is_advance_invoice', self.env.context.get('default_is_advance_invoice', False))
            
            if vals.get("is_advance_invoice"):
                vals.setdefault("require_payment", True)
            if vals.get("is_advance_invoice") and vals.get("name", _("New")) == _("New"):
                seq_date = (
                    fields.Datetime.context_timestamp(
                        self, fields.Datetime.to_datetime(vals["date_order"])
                    )
                    if "date_order" in vals
                    else None
                )
                vals["name"] = self.env["ir.sequence"].with_company(
                    vals.get("company_id")
                ).next_by_code("sale.order.advance", sequence_date=seq_date) or _("New")
        return super().create(vals_list)

    @api.depends("advance_invoice_ids")
    def _compute_advance_invoice_count(self):
        for order in self:
            order.advance_invoice_count = len(order.advance_invoice_ids)

    @api.depends("is_advance_invoice", "state", "amount_total", "amount_paid", "currency_id")
    def _compute_show_manual_transfer_link(self):
        for order in self:
            order.show_manual_transfer_link = (
                order.is_advance_invoice
                and order.state not in ("draft", "cancel")
                and order.currency_id.compare_amounts(order.amount_total, order.amount_paid) > 0
            )

    @api.depends(
        "is_advance_invoice",
        "amount_total",
        "transaction_ids.state",
        "transaction_ids.amount",
        "transaction_ids.last_state_change",
        "transaction_ids.payment_id.date",
    )
    def _compute_advance_invoice_paid_date(self):
        """The day the money was received: the date of the transaction's
        payment, and only without one the day the transaction turned done.

        That moment is when someone registered or matched the payment, not
        when it reached the bank: a transfer that arrived on the 26th and
        was matched on the 28th must not date the tax document, and with it
        the VAT liability (§ 19 ods. 4 ZDPH), the 28th."""

        def received(order, tx):
            if tx.payment_id.date:
                return tx.payment_id.date
            # a UTC timestamp: take the day where the user is, not in UTC
            return tx.last_state_change and fields.Date.context_today(
                order, tx.last_state_change
            )

        for order in self:
            if not order.is_advance_invoice:
                order.advance_invoice_paid_date = False
                continue
            done = order.transaction_ids.filtered(lambda t: t.state == "done")
            # money in: a refund does not move the day the payment arrived
            dates = [
                d for d in (received(order, tx) for tx in done if tx.amount > 0) if d
            ]
            done_amount = sum(done.mapped("amount"))
            order.advance_invoice_paid_date = (
                max(dates)
                if dates and not order.currency_id.is_zero(done_amount)
                else False
            )
            parent = order.advance_invoice_parent_order_id
            if parent:
                parent._sync_advance_tracking_line_from_advance(order)

    @api.depends(
        "is_advance_invoice",
        "state",
        "amount_total",
        "transaction_ids.state",
        "transaction_ids.amount",
    )
    def _compute_advance_invoice_payment_status(self):
        for order in self:
            if not order.is_advance_invoice:
                order.advance_invoice_payment_status = False
                continue
            if order.state == "cancel":
                order.advance_invoice_payment_status = "cancelled"
                continue
            paid = order.amount_paid
            total = order.amount_total
            if order.currency_id.is_zero(paid):
                order.advance_invoice_payment_status = "none"
            elif order.currency_id.compare_amounts(paid, total) < 0:
                order.advance_invoice_payment_status = "paid_partially"
            elif order.currency_id.compare_amounts(paid, total) == 0:
                order.advance_invoice_payment_status = "paid_fully"
            else:
                order.advance_invoice_payment_status = "overpaid"

    @api.depends(
        "is_advance_invoice",
        "state",
        "transaction_ids.state",
        "transaction_ids.amount",
        "order_line.invoice_lines.parent_state",
        "order_line.invoice_lines.price_total",
        "order_line.invoice_lines.quantity",
        "advance_tracking_line_ids.invoice_lines.parent_state",
        "advance_tracking_line_ids.invoice_lines.price_total",
    )
    def _compute_advance_invoice_deduction_status(self):
        """Whether posted final invoices have deducted what was received.

        Booked invoices only: an advance is deducted once the invoice
        deducting it is posted, and is no longer when that invoice is
        cancelled, reset to draft or credited.
        """
        for order in self:
            if not order.is_advance_invoice or order.state == "cancel":
                order.advance_invoice_deduction_status = False
                continue
            lines = order._advance_posted_deduction_lines()
            deducted = -sum(
                line.price_total
                * (-1.0 if line.move_id.move_type == "out_refund" else 1.0)
                for line in lines
            )
            documents = order.order_line.invoice_lines.filtered(
                lambda line: line.parent_state == "posted"
                and line.display_type == "product"
            ) - lines
            order.advance_invoice_deduction_status = (
                order._advance_deduction_status_for(
                    deducted,
                    order._advance_received_amount(),
                    len(lines) + len(documents),
                )
            )

    def _advance_posted_deduction_lines(self):
        """The posted invoice lines that deduct this advance.

        On the advanced order's final invoices they hang on its tracking
        line for this advance; a standalone advance linked to an invoice is
        deducted through its own lines, at a negative quantity (a positive
        one is its tax document). A credit note keeps both shapes, so it
        gives the deduction back.
        """
        self.ensure_one()
        tracked = self.advance_tracking_line_ids.filtered(
            "is_advance_tracking"
        ).invoice_lines
        own = self.order_line.invoice_lines.filtered(
            lambda line: line.quantity < 0
        )
        return (tracked | own).filtered(
            lambda line: line.parent_state == "posted"
            and line.display_type == "product"
            and line.move_id.move_type in ("out_invoice", "out_refund")
        )

    def _advance_deduction_status_for(self, deducted, received, line_count):
        """``none`` / ``partially`` / ``fully`` for a deducted and a received gross.

        A deduction repeats the tax documents' net at their taxes, one line
        per tax, so its gross can miss theirs by half a rounding unit per
        line involved: that much is not a part left to deduct.
        """
        self.ensure_one()
        currency = self.currency_id
        if currency.compare_amounts(deducted, 0.0) <= 0:
            return "none"
        tolerance = currency.rounding / 2.0 * line_count
        if currency.compare_amounts(received - deducted, tolerance) <= 0:
            return "fully"
        return "partially"

    @api.depends(
        "is_advance_invoice", "date_order", "payment_term_id",
        "amount_total", "amount_untaxed", "amount_tax", "currency_id", "company_id",
    )
    def _compute_advance_invoice_date_due(self):
        today = fields.Date.context_today(self)
        for order in self:
            if not order.is_advance_invoice:
                order.advance_invoice_date_due = False
                continue
            date_ref = order.date_order.date() if order.date_order else today
            if not order.payment_term_id:
                order.advance_invoice_date_due = date_ref
                continue
            terms = order.payment_term_id._compute_terms(
                date_ref=date_ref,
                currency=order.currency_id,
                company=order.company_id,
                tax_amount=order.amount_tax,
                tax_amount_currency=order.amount_tax,
                sign=1,
                untaxed_amount=order.amount_untaxed,
                untaxed_amount_currency=order.amount_untaxed,
            )
            due_dates = [line["date"] for line in terms.get("line_ids", []) if line.get("date")]
            order.advance_invoice_date_due = max(due_dates) if due_dates else date_ref

    @api.depends("advance_invoice_paid_date", "state", "company_id")
    def _compute_advance_invoice_accounting_date_due(self):
        for order in self:
            paid = order.advance_invoice_paid_date
            if not paid or order.state != "sale":
                order.advance_invoice_accounting_date_due = False
                continue
            order.advance_invoice_accounting_date_due = order._advance_invoice_tax_doc_deadline(paid)

    def _get_saleorder_report_filename(self):
        """Filename of the sale-order PDF (wired into
        ``sale.action_report_saleorder``'s ``print_report_name``): an advance
        invoice must not be called an "Order" — translated in the rendering
        language, so a Slovak advance prints as "Zálohová faktúra - ADV…"."""
        self.ensure_one()
        if self.is_advance_invoice:
            return "%s - %s" % (self.env._("Advance Invoice"), self.name)
        if self.state in ("draft", "sent"):
            return "%s - %s" % (self.env._("Quotation"), self.name)
        return "%s - %s" % (self.env._("Order"), self.name)

    def _advance_invoice_tax_doc_deadline(self, paid_date):
        """Statutory deadline to issue the tax document on a received advance.

        * Czech Republic: 15 days from the day the obligation to declare the
          tax arose, i.e. from the payment - § 28 odst. 8 zákona č. 235/2004 Sb.
          There is no month-end alternative.
        * Slovakia: 15 days from the payment *or* the end of the calendar month
          in which it was received - § 73 ods. 1 písm. b) zákona č. 222/2004
          Z. z. - so whichever is later. The month-end alternative applies to
          payments from 1. 1. 2016; before that it was 15 days only.

        Any other country gets the 15 days, which no deadline above undercuts.
        """
        self.ensure_one()
        return advance_tax_doc_deadline(self.company_id, paid_date)

    def _get_advance_invoice_net_account(self):
        """Net (ex-VAT) received-advance liability account for this advance.

        Routes to the long-term account when the advance is flagged long-term and
        a long-term account is configured, otherwise the short-term account.
        """
        self.ensure_one()
        company = self.company_id
        if self.advance_invoice_long_term and company.advance_tax_doc_account_lt_id:
            return company.advance_tax_doc_account_lt_id
        return company.advance_tax_doc_account_id

    @api.depends(
        "is_advance_invoice",
        "state",
        "invoice_ids.state",
        "invoice_ids.amount_total",
        "advance_invoice_parent_order_id.order_line.invoice_lines.move_id.state",
        "advance_invoice_accounting_date_due",
        "advance_invoice_payment_status",
    )
    def _compute_accounting_status(self):
        for order in self:
            if not order.is_advance_invoice:
                order.advance_invoice_accounting_status = False
                continue
            if order.state in ("draft", "sent"):
                order.advance_invoice_accounting_status = "nothing_to_account"
            elif order.state == "cancel":
                order.advance_invoice_accounting_status = "cancel"
            else:
                payment_status = order.advance_invoice_payment_status
                if payment_status == "none":
                    order.advance_invoice_accounting_status = "nothing_to_account"
                else:
                    already_invoiced = sum(
                        inv.amount_total
                        for inv in order.invoice_ids
                        if inv.move_type == 'out_invoice' and inv.state == 'posted'
                    )
                    amount_unaccounted = order.currency_id.round(order.amount_paid - already_invoiced)
                    own_accounted = order.currency_id.compare_amounts(amount_unaccounted, 0.0) <= 0

                    parent = order.advance_invoice_parent_order_id
                    tracking_accounted = bool(parent and parent.order_line.filtered(
                        lambda l: l.is_advance_tracking and l.advance_source_order_id.id == order.id
                    ).invoice_lines.filtered(
                        lambda l: l.move_id.state == "posted"
                    ))

                    if own_accounted or tracking_accounted:
                        order.advance_invoice_accounting_status = "accounted"
                    else:
                        order.advance_invoice_accounting_status = "waiting"

    @api.depends("is_advance_invoice", "currency_id", "company_id")
    def _compute_advance_invoice_partner_bank_id(self):
        for order in self:
            if not order.is_advance_invoice:
                order.advance_invoice_partner_bank_id = False
                continue
            company_partner = order.company_id.partner_id.commercial_partner_id
            banks = company_partner.bank_ids.filtered(
                lambda b: not b.company_id or b.company_id == order.company_id
            ).sorted(
                key=lambda b: (0 if (b.currency_id == order.currency_id or not b.currency_id) else 1)
            )
            order.advance_invoice_partner_bank_id = banks[:1]

    @api.depends("is_advance_invoice", "advance_invoice_partner_bank_id", "partner_id", "currency_id")
    def _compute_advance_invoice_qr_code_method(self):
        for order in self:
            if not order.is_advance_invoice or not order.advance_invoice_partner_bank_id:
                order.advance_invoice_qr_code_method = False
                continue
            selected = False
            for candidate_method, _name in self.env["res.partner.bank"].get_available_qr_methods_in_sequence():
                error_msg = order.advance_invoice_partner_bank_id._get_error_messages_for_qr(
                    candidate_method, order.partner_id, order.currency_id
                )
                if not error_msg:
                    selected = candidate_method
                    break
            order.advance_invoice_qr_code_method = selected

    @api.onchange("advance_invoice_qr_code_method")
    def _onchange_advance_invoice_qr_code_method(self):
        if not self.advance_invoice_qr_code_method or not self.advance_invoice_partner_bank_id:
            return
        error_msg = self.advance_invoice_partner_bank_id._get_error_messages_for_qr(
            self.advance_invoice_qr_code_method, self.partner_id, self.currency_id
        )
        if error_msg:
            raise UserError(error_msg)

    @api.depends("is_advance_invoice", "company_id")
    def _compute_advance_invoice_display_qr_code(self):
        for order in self:
            order.advance_invoice_display_qr_code = (
                order.is_advance_invoice and bool(order.company_id.qr_code)
            )

    def _generate_advance_invoice_qr_code(self, silent_errors=False):
        self.ensure_one()
        if not self.advance_invoice_display_qr_code or not self.advance_invoice_partner_bank_id:
            return None
        qr_method = self.advance_invoice_qr_code_method
        if not qr_method:
            return None
        error_msg = self.advance_invoice_partner_bank_id._get_error_messages_for_qr(
            qr_method, self.partner_id, self.currency_id
        )
        if error_msg:
            if silent_errors:
                return None
            raise UserError(error_msg)
        return self.advance_invoice_partner_bank_id.build_qr_code_base64(
            self.amount_total, self.name, self.name,
            self.currency_id, self.partner_id, qr_method, silent_errors=silent_errors,
        )

    def _get_order_lines_to_report(self):
        if not self.is_advance_invoice:
            return super()._get_order_lines_to_report()
        # For advance invoices the main product lines are is_downpayment=True,
        # which the core method hides unless they have posted invoices linked.
        # Show all lines except internal advance-tracking section/lines.
        return self.order_line.filtered(lambda l: not l.is_advance_tracking)

    def _get_invoiceable_lines(self, final=False):
        lines = super()._get_invoiceable_lines(final=final)

        if self.is_advance_invoice:
            return lines

        # Split result into regular lines and advance tracking lines.
        tracking_lines = lines.filtered(lambda l: l.is_advance_tracking and not l.display_type)
        if not tracking_lines:
            return lines

        regular_lines = lines.filtered(lambda l: not l.is_advance_tracking)
        if not regular_lines:
            # Tracking deductions are ready but no product/service lines qualify
            # under their invoice policy yet (e.g. delivery policy, nothing shipped).
            # Return empty so Odoo raises "nothing to invoice" — advances cannot
            # be deducted without a corresponding product line on the same invoice.
            return self.env['sale.order.line']

        # Regular invoiceable lines exist: append the tracking section header
        # (if present) and tracking deduction lines after them.
        tracking_section = self.order_line.filtered(
            lambda l: l.display_type == 'line_section' and l.is_advance_tracking
        )
        return regular_lines | tracking_section | tracking_lines

    def _create_invoices(self, grouped=False, final=False, date=None):
        if final:
            for order in self.filtered(lambda so: not so.is_advance_invoice):
                for advance in order.advance_invoice_ids:
                    order._sync_advance_tracking_line_from_advance(advance)

        invoices = super()._create_invoices(grouped=grouped, final=final, date=date)
        if not final:
            return invoices

        # Keep parent order tracking line labels in sync for advance orders
        # after invoice creation/cancellation flows.
        for advance in self.filtered('is_advance_invoice'):
            parent = advance.advance_invoice_parent_order_id
            if parent:
                parent._sync_advance_tracking_line_from_advance(advance)

        return invoices

    def _has_posted_advance_tax_document(self):
        """Whether this advance has already accounted VAT on a tax document."""
        self.ensure_one()
        return bool(self.invoice_ids.filtered(
            lambda move: move.move_type == 'out_invoice' and move.state == 'posted'
        ))

    def _advance_tax_document_rate(self, currency):
        """The rate, per company-currency unit, the advance's VAT was declared at.

        Taken from its posted tax documents in ``currency`` as a whole, so an
        advance paid in instalments on different days deducts at the rate its
        documents averaged. 0.0 when there is none: an advance without a tax
        document declared no VAT to give back.
        """
        self.ensure_one()
        docs = self.invoice_ids.filtered(
            lambda m: m.move_type == 'out_invoice' and m.state == 'posted'
            and m.currency_id == currency
        )
        value = sum(docs.mapped('amount_untaxed_signed'))
        if self.company_id.currency_id.is_zero(value):
            return 0.0
        return sum(docs.mapped('amount_untaxed')) / value

    def _advance_deduction_tax_groups(self, advance):
        """The net the advance's posted tax documents declared, by tax.

        Returns ``[(taxes, net), ...]``, in the order the documents list them.
        A lump-sum advance has a single group; an itemised one at two VAT
        rates has two, which is the point: the deduction has to give back
        exactly the VAT the tax documents took - no more for a part they never
        covered.
        """
        return [
            (taxes, net) for taxes, net, _gross
            in advance._advance_documented_tax_groups()
        ]

    def _advance_received_amount(self):
        """The gross amount actually received on this advance.

        Only settled transactions count: an authorised card payment is not
        money received, and Odoo's own ``amount_paid`` includes it.
        """
        self.ensure_one()
        return sum(
            self.transaction_ids.filtered(lambda tx: tx.state == "done").mapped("amount")
        )

    def _advance_documented_tax_groups(self):
        """``[(taxes, net, gross), ...]`` declared by this advance's tax documents.

        Read from the posted tax-document lines themselves (credit notes on
        them subtract), never from the advance's own lines: an advance paid
        or documented only in part has declared only part of its amount.
        Deductions of a standalone advance on a final invoice are linked to the
        same order lines with a negative quantity, and are not documents.
        """
        self.ensure_one()
        groups = {}
        lines = self.order_line.invoice_lines.filtered(
            lambda line: line.parent_state == "posted"
            and line.display_type == "product"
            and (
                (line.move_id.move_type == "out_invoice" and line.quantity > 0)
                or line.move_id.move_type == "out_refund"
            )
        )
        for line in lines.sorted(lambda l: (l.move_id.id, l.sequence, l.id)):
            sign = -1.0 if line.move_id.move_type == "out_refund" else 1.0
            key = tuple(sorted(line.tax_ids.ids))
            group = groups.setdefault(key, [line.tax_ids, 0.0, 0.0])
            group[1] += sign * line.price_subtotal
            group[2] += sign * line.price_total
        return [
            (taxes, net, gross) for taxes, net, gross in groups.values()
            if not self.currency_id.is_zero(net)
        ]

    def _advance_deduction_components(self):
        """What a final invoice deducts for this advance, part by part.

        ``[{"taxes", "amount", "account"}, ...]``, in the advance's currency:

        * one part per tax the posted tax documents charged - their net, on the
          received-advance account, with those taxes, so the VAT declared on
          the payment is given back (CZ § 37a zákona o DPH);
        * then whatever was received but no tax document covers yet - gross,
          without VAT and without an account (the product's own), so the final
          invoice charges the VAT on that part itself.

        An advance received only in part is deducted only for that part; one
        with nothing received is not deducted at all. Without a received-
        advance account configured, everything received is deducted gross.
        """
        self.ensure_one()
        currency = self.currency_id
        net_account = self._get_advance_invoice_net_account()
        groups = self._advance_documented_tax_groups() if net_account else []
        components = [
            {"taxes": taxes, "amount": net, "account": net_account}
            for taxes, net, _gross in groups
        ]
        documented = sum(gross for _taxes, _net, gross in groups)
        remainder = currency.round(self._advance_received_amount() - documented)
        if currency.compare_amounts(remainder, 0.0) > 0:
            components.append({
                "taxes": self.env["account.tax"],
                "amount": remainder,
                "account": False,
            })
        return components

    def _split_advance_deduction_lines(self, invoice_vals_list):
        """Fan a deduction line out into one line per part of the advance.

        The deduction is prepared from a single tracking line on the order, so
        it can carry only one tax and one amount - which is right until an
        advance's tax documents charge more than one rate, or cover only part
        of what was received. Then a single line reverses the wrong amount of
        VAT, and the difference is billed to a customer who has already paid it.
        """
        Line = self.env['sale.order.line']
        for vals in invoice_vals_list:
            commands = vals.get('invoice_line_ids') or []
            # A tracking line already referred to by several commands has
            # been split before; splitting a share again would deduct the
            # advance twice over.
            references = Counter()
            for cmd in commands:
                if cmd[0] == 0:
                    references.update(self._command_record_ids(cmd[2].get('sale_line_ids')))
            new_commands = []
            for cmd in commands:
                new_commands.extend(self._split_one_advance_deduction(Line, cmd, references))
            if len(new_commands) != len(commands):
                vals['invoice_line_ids'] = new_commands

    @api.model
    def _command_record_ids(self, commands):
        """The ids an x2many command list refers to, whichever form it takes."""
        ids = []
        for command in commands or []:
            code = command[0]
            if code in (Command.LINK.value, Command.UPDATE.value):
                ids.append(command[1])
            elif code == Command.SET.value:
                ids.extend(command[2] or [])
        return ids

    def _split_one_advance_deduction(self, Line, cmd, references=None):
        if cmd[0] != 0:
            return [cmd]
        line = Line.browse(self._command_record_ids(cmd[2].get('sale_line_ids'))).exists()
        advance = line.advance_source_order_id
        if len(line) != 1 or not line.is_advance_tracking or not advance:
            return [cmd]
        if references is not None and references[line.id] > 1:
            return [cmd]

        components = advance._advance_deduction_components()
        if len(components) < 2:
            return [cmd]

        split = []
        for component in components:
            group_vals = dict(cmd[2])
            group_vals['price_unit'] = component['amount']
            group_vals['tax_ids'] = [Command.set(component['taxes'].ids)]
            if component['account']:
                group_vals['account_id'] = component['account'].id
            else:
                group_vals.pop('account_id', None)
            if component['taxes']:
                group_vals['name'] = "%s (%s)" % (
                    cmd[2].get('name', ''), ", ".join(component['taxes'].mapped('name')),
                )
            split.append(Command.create(group_vals))
        return split

    def _create_account_invoices(self, invoice_vals_list, final):
        if final:
            # Once for the whole batch, not once per order: the split is keyed
            # on each command's own sale line, and running it twice over the
            # same list would split lines it had already split.
            self._split_advance_deduction_lines(invoice_vals_list)
        if self.filtered('is_advance_invoice'):
            # Core forces quantity=-1.0 on is_downpayment lines (to deduct them from a
            # final invoice of the parent order). For the advance invoice's own invoice
            # these lines ARE the primary charges, so restore to positive quantity.
            for vals in invoice_vals_list:
                for cmd in vals.get('invoice_line_ids', []):
                    if cmd[0] == 0 and cmd[2].get('is_downpayment') and cmd[2].get('quantity', 0) < 0:
                        cmd[2]['quantity'] = abs(cmd[2]['quantity'])
        return super()._create_account_invoices(invoice_vals_list, final)

    def write(self, vals):
        res = super().write(vals)
        if 'state' in vals:
            for advance in self.filtered('is_advance_invoice'):
                parent = advance.advance_invoice_parent_order_id
                if parent:
                    parent._sync_advance_tracking_line_from_advance(advance)
        return res

    def unlink(self):
        advances = self.filtered('is_advance_invoice')
        if advances:
            parents = advances.mapped('advance_invoice_parent_order_id')
            tracking_lines = parents.mapped('order_line').filtered(
                lambda l: l.is_advance_tracking and l.advance_source_order_id.id in advances.ids
            )
            if tracking_lines:
                tracking_lines.with_context(sale_no_log_for_new_lines=True).unlink()
            for parent in parents:
                parent._cleanup_advance_tracking_section_if_empty()
        return super().unlink()

    def action_create_advance_invoice(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Create Advance Invoice"),
            "res_model": "sale.advance.invoice.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"active_id": self.id},
        }

    def action_register_manual_payment(self):
        self.ensure_one()
        if not self.is_advance_invoice:
            raise UserError(_("This action is only available for advance invoices."))
        if not self.show_manual_transfer_link:
            raise UserError(_("Manual payment can only be registered when the advance invoice still has an unpaid amount."))

        action = self.env["ir.actions.actions"]._for_xml_id(
            "sale_order_advance_invoice.action_sale_order_manual_payment_wizard"
        )
        action_context = dict(self.env.context)
        action_context.update({
            "active_model": "sale.order",
            "active_id": self.id,
        })
        action["context"] = action_context
        return action

    def action_view_advance_invoices(self):
        self.ensure_one()
        advances = self.advance_invoice_ids
        if len(advances) == 1:
            return {
                "type": "ir.actions.act_window",
                "name": "Advance Invoice",
                "res_model": "sale.order",
                "res_id": advances.id,
                "view_mode": "form",
                "target": "current",
            }
        return {
            "type": "ir.actions.act_window",
            "name": "Advance Invoices",
            "res_model": "sale.order",
            "domain": [("advance_invoice_parent_order_id", "=", self.id)],
            "context": {
                "default_is_advance_invoice": True,
                "default_require_payment": True,
                "default_advance_invoice_parent_order_id": self.id,
            },
            "view_mode": "list,form",
            "target": "current",
        }

    def action_view_parent_order(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            "res_id": self.advance_invoice_parent_order_id.id,
            "view_mode": "form",
            "target": "current",
        }

    def action_create_invoice_direct_for_advance(self):
        self.ensure_one()
        if not self.is_advance_invoice:
            raise UserError(_("This action is only available for advance invoices."))
        if self.advance_invoice_accounting_status != "waiting":
            raise UserError(_("Invoice can only be created when accounting status is Waiting."))

        already_invoiced = sum(
            inv.amount_total
            for inv in self.invoice_ids
            if inv.move_type == 'out_invoice' and inv.state == 'posted'
        )
        amount_to_invoice = self.currency_id.round(self.amount_paid - already_invoiced)
        if self.currency_id.compare_amounts(amount_to_invoice, 0.0) <= 0:
            raise UserError(_("No unpaid amount remains to be invoiced."))

        AccountTax = self.env['account.tax']
        order_lines = self.order_line.filtered(lambda l: not l.display_type and not l.is_advance_tracking)
        base_lines = [line._prepare_base_line_for_taxes_computation() for line in order_lines]
        AccountTax._cssk_add_tax_details(base_lines, self.company_id)
        down_payment_base_lines = AccountTax._prepare_down_payment_lines(
            base_lines=base_lines,
            company=self.company_id,
            amount_type='fixed',
            amount=amount_to_invoice,
            computation_key=f'advance_tax_doc,{self.id},{len(self.invoice_ids)}',
        )

        self._create_down_payment_section_line_if_needed()
        so_lines = self._create_down_payment_lines_from_base_lines(down_payment_base_lines)

        wizard = self.env['sale.advance.payment.inv'].create({
            'sale_order_ids': [Command.set([self.id])],
            'advance_payment_method': 'fixed',
            'fixed_amount': amount_to_invoice,
        })
        accounts = [
            wizard._get_down_payment_account(base_line['product_id'])
            for base_line in down_payment_base_lines
        ]
        invoice_vals = wizard.with_context(accounts=accounts)._prepare_down_payment_invoice_values(
            order=self, so_lines=so_lines
        )
        if self.advance_invoice_paid_date:
            invoice_vals['taxable_supply_date'] = self.advance_invoice_paid_date

        company = self.company_id
        net_account = self._get_advance_invoice_net_account()
        if net_account:
            for cmd in invoice_vals.get('invoice_line_ids', []):
                if cmd[0] == 0 and cmd[2].get('display_type', 'product') == 'product':
                    cmd[2]['account_id'] = net_account.id

        invoice = self.env['account.move'].with_context(
            allow_advance_invoice_journal_mismatch=True,
        ).create(invoice_vals)

        # Override the receivable line to use the advance clearing account so the
        # advance payment and this tax document are posted on the same account and
        # can be reconciled together.
        if company.advance_received_account_id:
            rec_lines = invoice.line_ids.filtered(
                lambda l: l.account_id.account_type == 'asset_receivable'
            )
            if rec_lines:
                rec_lines.write({
                    'account_id': company.advance_received_account_id.id,
                    'date_maturity': False,
                })

        # Stored on the line and printed for the customer, so it is written in
        # the customer's language (and date format), not the clicking user's.
        customer_env = self.with_context(
            lang=invoice.partner_id.lang or self.env.lang
        ).env
        paid_date = (
            format_date(customer_env, self.advance_invoice_paid_date)
            if self.advance_invoice_paid_date else ""
        )
        description = customer_env._(
            "Payment received for Advance Invoice %(name)s on %(paid_date)s",
            name=self.name,
            paid_date=paid_date,
        )
        invoice.invoice_line_ids.filtered(lambda l: l.display_type == "product").write({"name": description})

        return self.action_view_invoice(invoices=invoice)
