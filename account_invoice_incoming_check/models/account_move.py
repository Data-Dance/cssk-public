# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""A vendor bill that arrived without a person typing it waits for a check.

How a bill gets the flag
------------------------
* **E-mail alias** — core creates the bill under the context key
  ``from_alias``; ``create()`` reads it.
* **Peppol / e-invoice** — the intake creates the bill under the context key
  ``incoming_check_channel='peppol'``. Odoo's own ``account_peppol`` passes
  ``peppol_message_uuid`` in the values, which is read as the same thing.
* **AI extraction** — the bill usually exists already (an upload), so the
  extraction calls ``_incoming_check_flag('ai')`` once it has filled it.

A context key and a guarded method call are all a channel needs, so neither
side depends on the other: without this module the key is ignored and the
call is skipped.
"""

import math
import re

from lxml import etree
from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.tools import format_date


class AccountMove(models.Model):
    _inherit = "account.move"

    incoming_channel = fields.Selection(
        selection=[
            ("email", "E-mail"),
            ("peppol", "E-invoice (Peppol)"),
            ("ai", "AI extraction"),
        ],
        string="Arrived Through",
        copy=False,
        readonly=True,
        help="How this bill reached the system when nobody entered it by hand.",
    )
    incoming_to_check = fields.Boolean(
        string="To Check",
        copy=False,
        readonly=True,
        tracking=True,
        help="The bill arrived automatically and nobody has checked it yet. "
        "Marking it as checked, confirming it or cancelling it removes the flag.",
    )
    incoming_document_total = fields.Monetary(
        string="Total on the Document",
        currency_field="currency_id",
        copy=False,
        readonly=True,
        help="The total the received document states, kept to compare with "
        "the total computed from the bill's lines.",
    )
    incoming_document_due_date = fields.Date(
        string="Due Date on the Document",
        copy=False,
        readonly=True,
        help="The due date the received document states, kept to compare "
        "with the due date on the bill.",
    )
    incoming_check_warnings = fields.Html(
        string="Points to Check",
        compute="_compute_incoming_check_warnings",
        sanitize=False,
    )

    _incoming_to_check_idx = models.Index(
        "(journal_id) WHERE (incoming_to_check IS TRUE)"
    )

    # ------------------------------------------------------------------
    # Raising the flag
    # ------------------------------------------------------------------
    @api.model
    def _incoming_check_channel_from(self, vals):
        """The arrival channel a bill being created belongs to, or False."""
        ctx = self.env.context
        channel = ctx.get("incoming_check_channel")
        if not channel and vals.get("peppol_message_uuid"):
            channel = "peppol"
        if not channel and ctx.get("from_alias"):
            channel = "email"
        if channel not in self._fields["incoming_channel"].get_values(self.env):
            return False
        return channel

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        for move, vals in zip(moves, vals_list):
            channel = self._incoming_check_channel_from(vals)
            if channel:
                move._incoming_check_flag(channel)
        return moves

    def _incoming_check_flag(self, channel):
        """Flag the vendor bills in ``self`` as arrived through ``channel``.

        Raises the flag again on a bill already checked (a second AI read
        rewrites the lines the person looked at) and keeps the first channel:
        a bill that came by e-mail and was then read by AI came by e-mail.
        """
        for move in self:
            if move.state != "draft" or not move.is_purchase_document(
                include_receipts=True
            ):
                continue
            vals = {}
            if not move.incoming_to_check:
                vals["incoming_to_check"] = True
            if not move.incoming_channel:
                vals["incoming_channel"] = channel
            if vals:
                move.with_context(skip_is_manually_modified=True).write(vals)

    def _extend_with_attachments(self, files_data, new=False):
        """Keep what an e-invoice states about itself, to compare with ours."""
        res = super()._extend_with_attachments(files_data, new=new)
        for move in self.filtered("incoming_to_check"):
            facts = {}
            for file_data in files_data:
                tree = file_data.get("xml_tree")
                if tree is not None:
                    # The first document to state a fact wins; a later one
                    # may still supply what the first left out.
                    facts = {**move._incoming_check_xml_facts(tree), **facts}
            if facts:
                move.with_context(skip_is_manually_modified=True).write(facts)
        return res

    @api.model
    def _incoming_check_xml_facts(self, tree):
        """Values for the ``incoming_document_*`` fields read from a UBL or
        CII document: its tax-inclusive total and its due date."""

        def first(parent, child):
            nodes = tree.xpath(
                "//*[local-name()=$parent]/*[local-name()=$child]",
                parent=parent,
                child=child,
            )
            return (nodes[0].text or "").strip() if nodes else ""

        facts = {}
        total = (
            first("LegalMonetaryTotal", "TaxInclusiveAmount")
            or first("RequestedMonetaryTotal", "TaxInclusiveAmount")
            or first("SpecifiedTradeSettlementHeaderMonetarySummation", "GrandTotalAmount")
        )
        try:
            if math.isfinite(amount := float(total)):
                facts["incoming_document_total"] = amount
        except ValueError:
            pass
        root = etree.QName(tree).localname
        due = (
            first(root, "DueDate")
            or first("PaymentMeans", "PaymentDueDate")
            or first("DueDateDateTime", "DateTimeString")
        )
        if re.fullmatch(r"\d{8}", due):  # CII format 102
            due = "%s-%s-%s" % (due[:4], due[4:6], due[6:])
        try:
            facts["incoming_document_due_date"] = fields.Date.to_date(due[:10]) if due else None
        except ValueError:
            facts["incoming_document_due_date"] = None
        if not facts.get("incoming_document_due_date"):
            facts.pop("incoming_document_due_date", None)
        return facts

    # ------------------------------------------------------------------
    # Lowering the flag
    # ------------------------------------------------------------------
    def _incoming_check_clear(self):
        flagged = self.filtered("incoming_to_check")
        if flagged:
            flagged.with_context(skip_is_manually_modified=True).write(
                {"incoming_to_check": False}
            )
        return flagged

    def action_incoming_mark_checked(self):
        self._incoming_check_clear()
        return True

    def _post(self, soft=True):
        posted = super()._post(soft=soft)
        posted._incoming_check_clear()
        return posted

    def button_cancel(self):
        res = super().button_cancel()
        self._incoming_check_clear()
        return res

    def _autopost_bill(self):
        """A bill waiting for its check is not posted by the supplier's
        "always auto-post" setting: posting lowers the flag, so the bill
        would be booked without anyone having seen it."""
        self.ensure_one()
        if self.incoming_to_check:
            if (
                self.company_id.autopost_bills
                and self.partner_id.autopost_bills == "always"
            ):
                self.message_post(
                    body=_(
                        "Not auto-posted: the bill arrived automatically and "
                        "is waiting to be checked."
                    )
                )
            return None
        return super()._autopost_bill()

    # ------------------------------------------------------------------
    # What to look at
    # ------------------------------------------------------------------
    @api.depends(
        "incoming_to_check",
        "state",
        "partner_id",
        "partner_bank_id",
        "invoice_date",
        "invoice_date_due",
        "amount_total",
        "incoming_document_total",
        "incoming_document_due_date",
        "invoice_line_ids.tax_ids",
    )
    def _compute_incoming_check_warnings(self):
        for move in self:
            warnings = (
                move._incoming_check_collect_warnings()
                if move.incoming_to_check and move.state == "draft"
                else []
            )
            move.incoming_check_warnings = (
                Markup("<ul class='mb-0'>%s</ul>")
                % Markup().join(Markup("<li>%s</li>") % escape(str(w)) for w in warnings)
                if warnings
                else False
            )

    def _incoming_check_collect_warnings(self):
        """Plain-text points a person should look at on this bill.

        Extend to add a point; each one must be something the reader can
        settle by looking at the document. Plain text only: the banner
        escapes every point, markup included.
        """
        self.ensure_one()
        warnings = []
        partner = self.partner_id.commercial_partner_id
        earlier = self.env["account.move"]
        if not partner:
            warnings.append(_("The supplier was not recognised."))
        else:
            earlier = self.search(
                [
                    ("id", "!=", self._origin.id),
                    ("commercial_partner_id", "=", partner.id),
                    ("move_type", "in", self.get_purchase_types(include_receipts=True)),
                    ("state", "=", "posted"),
                    *self._check_company_domain(self.company_id),
                ]
            )
            if not earlier:
                warnings.append(_("This is the first bill from this supplier."))

        bank = self.partner_bank_id
        if bank and not bank.allow_out_payment and bank not in earlier.partner_bank_id:
            warnings.append(
                _(
                    "The bank account %(account)s is new for this supplier: it "
                    "is on no earlier posted bill and is not marked as trusted.",
                    account=bank.acc_number,
                )
            )

        due = self.invoice_date_due
        if due and due < fields.Date.context_today(self):
            warnings.append(
                _(
                    "The due date %(date)s has already passed.",
                    date=format_date(self.env, due),
                )
            )
        stated_due = self.incoming_document_due_date
        if stated_due and stated_due != due:
            warnings.append(
                _(
                    "The document states the due date %(stated)s, the bill "
                    "has %(date)s.",
                    stated=format_date(self.env, stated_due),
                    date=format_date(self.env, due) if due else _("none"),
                )
            )
        term = partner.with_company(self.company_id).property_supplier_payment_term_id
        if (
            due
            and self.invoice_date
            and term.line_ids
            and not self.invoice_payment_term_id
        ):
            expected = max(
                line._get_due_date(self.invoice_date) for line in term.line_ids
            )
            if expected != due:
                warnings.append(
                    _(
                        "The due date %(date)s differs from %(expected)s, the "
                        "date the supplier's payment terms (%(term)s) give.",
                        date=format_date(self.env, due),
                        expected=format_date(self.env, expected),
                        term=term.display_name,
                    )
                )

        stated = self.incoming_document_total
        if stated and self.currency_id.compare_amounts(
            abs(stated), abs(self.amount_total)
        ):
            warnings.append(
                _(
                    "The document states a total of %(stated)s, the bill "
                    "comes to %(computed)s.",
                    stated=self.currency_id.format(abs(stated)),
                    computed=self.currency_id.format(abs(self.amount_total)),
                )
            )

        lines = self.invoice_line_ids.filtered(lambda l: l.display_type == "product")
        if not lines:
            warnings.append(_("The bill has no lines."))
        elif untaxed := len(lines.filtered(lambda l: not l.tax_ids)):
            warnings.append(
                _("Lines without a tax: %(count)s.", count=untaxed)
            )
        return warnings
