# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import logging

from markupsafe import Markup, escape
from psycopg2.errors import UniqueViolation

from odoo import _, api, fields, models

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = "account.move"

    #: A write touching one of these re-evaluates the banner rules on the
    #: document. ``state`` covers posting and resetting to draft (``_post``
    #: and ``button_draft`` both write it); the rest are what the document
    #: rules judge. Anything else (payment state, chatter) leaves the verdict
    #: as it was and costs nothing. ``is_move_sent``, ``delivery_date`` and
    #: ``cssk_vat_deduction_date`` (l10n_cssk_core) are there for
    #: SUPPLY_DATE_MISMATCH. A delivery date Odoo computes from a transfer is
    #: not written through ``write``; the sweep brings that finding up to date.
    _CSSK_GUARDRAIL_TRIGGERS = frozenset({
        "state", "move_type", "partner_id", "partner_shipping_id",
        "fiscal_position_id", "invoice_line_ids", "line_ids",
        "invoice_date", "date", "taxable_supply_date", "company_id",
        "delivery_date", "is_move_sent", "cssk_vat_deduction_date",
    })

    cssk_guardrail_banner = fields.Html(
        compute="_compute_cssk_guardrail_banner", sanitize=False,
        string="Statutory warnings")

    def _compute_cssk_guardrail_banner(self):
        """The banner rules' live verdict on this document.

        Evaluated on read, so it reflects the document as saved. Empty unless
        the company switched the banner on, which it is not by default (§ 6
        of the design note: a rule reaches the banner only once its false
        positives were measured on real data), and then only for the rules
        qualified for it.

        A failing rule must not take the invoice form down with it, so an
        error is logged and the banner stays empty.
        """
        engine = self.env["cssk.guardrail.engine"]
        for move in self:
            move.cssk_guardrail_banner = False
            if not move.id or not move.is_invoice(include_receipts=False):
                continue
            if not move.company_id.cssk_guardrails_banner:
                continue
            try:
                results = engine.document_results(move)
            except Exception:  # noqa: BLE001 - see docstring
                _logger.exception("Statutory checks failed on move %s", move.id)
                continue
            if results:
                move.cssk_guardrail_banner = self._cssk_guardrail_render(results)

    def _cssk_guardrail_render(self, results):
        """The banner's HTML. The field is ``sanitize=False``, so every piece
        of text, the rule data and the result alike, goes through the
        ``Markup`` formatting, which escapes it."""
        if not self.env.lang:
            # ``_()`` then falls back to the user's language; the rule texts
            # (translated fields) must follow it, or a Slovak banner lists
            # English steps.
            lang = self.env["res.users"].context_get().get("lang")
            results = [(rule.with_context(lang=lang), res)
                       for rule, res in results]
        items = Markup("").join(
            Markup("<li data-cssk-rule='%s'><strong>%s</strong> "
                   "<span class='text-muted'>(%s)</span><br/>%s%s</li>") % (
                rule.code, res.get("desc") or rule.name,
                rule.statute_ref or rule.code,
                Markup("<br/>").join(escape(part) for part in
                                     (res.get("detail") or "").splitlines()),
                self._cssk_guardrail_render_steps(rule))
            for rule, res in results)
        return Markup("<p class='mb-1'>%s</p><ul class='mb-0'>%s</ul>") % (
            _("Statutory checks found something on this document that does "
              "not add up. Do not overwrite the tax or the account on the "
              "line by hand: Odoo chose them from the settings of the "
              "contact, the product, the fiscal position and the accounts, "
              "and the mistake is usually there. Correct the setting and "
              "recompute the document, or dismiss the finding with a reason "
              "if the document is right."), items)

    def _cssk_guardrail_render_steps(self, rule):
        """The rule's "What to check" steps as a bulleted list."""
        steps = rule._fix_steps()
        if not steps:
            return Markup("")
        return Markup(
            "<div class='mt-1 fw-semibold' data-cssk-steps='%s'>%s</div>"
            "<ul class='mb-1'>%s</ul>") % (
            rule.code, _("What to check:"),
            Markup("").join(Markup("<li>%s</li>") % step for step in steps))

    # ------------------------------------------------------------------
    # Re-evaluation on save and post
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        moves._cssk_guardrail_refresh()
        return moves

    def write(self, vals):
        res = super().write(vals)
        if self._CSSK_GUARDRAIL_TRIGGERS.intersection(vals):
            self._cssk_guardrail_refresh()
        return res

    def unlink(self):
        ids = self.ids
        res = super().unlink()
        if ids:
            findings = self.env["cssk.guardrail.finding"].sudo().search([
                ("res_model", "=", "account.move"), ("res_id", "in", ids),
                ("state", "!=", "resolved")])
            findings._sync_resolved(_("Resolved: the record no longer exists."))
        return res

    def _cssk_guardrail_refresh(self):
        """Bring the banner findings of these documents up to date.

        Per document and its partner only, never a sweep; nothing at all
        happens for a company whose banner is off, so installing or updating
        the module changes nothing until the company switches it on. Run as
        superuser: findings are the system's record of what the rules said,
        and whoever may save the invoice may cause them. A failure is logged
        and rolled back to a savepoint, never allowed to block the save.
        """
        if self.env.context.get("cssk_guardrail_no_refresh"):
            return
        moves = self.filtered(
            lambda m: m.company_id.cssk_guardrails_banner
            and m.is_invoice(include_receipts=False))
        if not moves:
            return
        engine = self.env["cssk.guardrail.engine"].sudo()
        for move in moves.sudo():
            try:
                with self.env.cr.savepoint():
                    engine.with_company(move.company_id).refresh_document(
                        move.with_company(move.company_id))
            except UniqueViolation:
                # Two invoices of one partner saved at the same moment both
                # created the partner's finding; the other transaction has
                # it, and the next save brings this one up to date.
                _logger.info("Statutory checks: concurrent refresh of move "
                             "%s, left to the other transaction", move.id)
            except Exception:  # noqa: BLE001 - see docstring
                _logger.exception(
                    "Statutory checks could not refresh move %s", move.id)

    # ------------------------------------------------------------------
    # Banner actions
    # ------------------------------------------------------------------
    def _cssk_guardrail_open_findings(self):
        """The open findings the banner shows for this document, brought up
        to date first (the company may have switched the banner on after the
        document was last saved)."""
        self.ensure_one()
        engine = self.env["cssk.guardrail.engine"].sudo().with_company(
            self.company_id)
        found = engine.refresh_document(
            self.sudo().with_company(self.company_id))
        return self.env["cssk.guardrail.finding"].browse(found.ids)

    def action_cssk_guardrail_dismiss(self):
        """Dismiss the banner's findings with a reason: the same wizard and
        the same finding records as the findings list, so the dismissal is
        tracked there, and re-opens if the document changes."""
        findings = self._cssk_guardrail_open_findings()
        if not findings:
            return {"type": "ir.actions.client", "tag": "soft_reload"}
        return {
            "type": "ir.actions.act_window",
            "name": _("Dismiss with a reason"),
            "res_model": "cssk.guardrail.dismiss",
            "view_mode": "form",
            "views": [(self.env.ref(
                "l10n_cssk_guardrails.cssk_guardrail_dismiss_view_form").id,
                "form")],
            "target": "new",
            "context": {"default_finding_ids": findings.ids},
        }

    def action_cssk_guardrail_findings(self):
        """Every finding about this document and its partner, dismissed and
        resolved ones included."""
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "l10n_cssk_guardrails.action_cssk_guardrail_finding")
        partner = self.commercial_partner_id
        action["domain"] = [
            ("company_id", "=", self.company_id.id),
            "|", "&", ("res_model", "=", "account.move"),
            ("res_id", "=", self.id),
            "&", ("res_model", "=", "res.partner"),
            ("res_id", "=", partner.id or 0),
        ]
        action["context"] = {}
        return action
