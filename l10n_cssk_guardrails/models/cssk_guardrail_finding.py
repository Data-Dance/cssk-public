# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Findings: what a rule said about one record, kept so it can be answered.

A finding is identified by (company, rule, record, key). ``key`` separates two
findings of the same rule on one record — a fiscal position shadowed by two
different earlier ones, a tax untagged on one side only.

The lifecycle is the design note's § 5:

* ``open`` — the rule fires and nobody has answered it;
* ``dismissed`` — someone accepted it with a reason. The reason, who and when
  are tracked. The finding stays dismissed across sweeps for as long as the
  facts the rule judged stay the same (``fingerprint``); when they change, it
  re-opens, because the person who dismissed it judged different data;
* ``resolved`` — the rule no longer fires on the record (or the record is
  gone). Seen again later, it re-opens.
"""

from odoo import _, api, fields, models
from odoo.exceptions import UserError

SEVERITIES = [("error", "Error"), ("warning", "Warning"), ("info", "Info")]
STATES = [("open", "Open"), ("dismissed", "Dismissed"), ("resolved", "Resolved")]


class CsskGuardrailFinding(models.Model):
    _name = "cssk.guardrail.finding"
    _description = "Statutory check finding"
    _inherit = ["mail.thread"]
    _order = "rule_sequence, date desc, id desc"
    _check_company_auto = True

    company_id = fields.Many2one(
        "res.company", required=True, index=True, readonly=True)
    rule_id = fields.Many2one(
        "cssk.guardrail.rule", required=True, index=True, readonly=True,
        ondelete="cascade")
    rule_code = fields.Char(related="rule_id.code", store=True)
    rule_sequence = fields.Integer(related="rule_id.sequence", store=True)
    scope = fields.Selection(related="rule_id.scope", store=True)
    level = fields.Selection(related="rule_id.level", store=True)
    category = fields.Selection(related="rule_id.category", store=True)
    statute_ref = fields.Char(related="rule_id.statute_ref")
    fix_hint = fields.Text(related="rule_id.fix_hint")
    guide_url = fields.Char(related="rule_id.guide_url")

    res_model = fields.Char(string="Model", required=True, readonly=True,
                            index=True)
    res_id = fields.Integer(string="Record ID", required=True, readonly=True,
                            index=True)
    key = fields.Char(readonly=True, default="")
    record_name = fields.Char(string="Record", readonly=True)
    partner_id = fields.Many2one("res.partner", readonly=True, index=True)
    date = fields.Date(readonly=True, help="The document's date, if any.")

    severity = fields.Selection(SEVERITIES, required=True, default="warning",
                                readonly=True)
    desc = fields.Char(string="Finding", readonly=True)
    detail = fields.Text(readonly=True)
    fingerprint = fields.Char(readonly=True, copy=False,
                              help="Digest of the facts the rule judged.")

    state = fields.Selection(STATES, default="open", required=True,
                             readonly=True, tracking=True, index=True)
    dismiss_reason = fields.Text(readonly=True, tracking=True)
    dismissed_by = fields.Many2one("res.users", readonly=True, tracking=True)
    dismissed_on = fields.Datetime(readonly=True)
    dismissed_fingerprint = fields.Char(readonly=True, copy=False)
    first_seen = fields.Datetime(readonly=True, default=fields.Datetime.now)
    last_seen = fields.Datetime(readonly=True, default=fields.Datetime.now)

    _identity_uniq = models.Constraint(
        "UNIQUE (company_id, rule_id, res_model, res_id, key)",
        "A rule reports a record once per key.")

    @api.depends("rule_id", "record_name")
    def _compute_display_name(self):
        for finding in self:
            finding.display_name = "%s — %s" % (
                finding.rule_id.code or "", finding.record_name or "")

    def _record(self):
        self.ensure_one()
        if self.res_model not in self.env:
            return None
        record = self.env[self.res_model].browse(self.res_id).exists()
        return record or None

    def action_open_record(self):
        self.ensure_one()
        record = self._record()
        if not record:
            raise UserError(_("The record this finding was about no longer exists."))
        return {
            "type": "ir.actions.act_window",
            "res_model": self.res_model,
            "res_id": self.res_id,
            "view_mode": "form",
            "views": [(False, "form")],
            "target": "current",
        }

    def action_dismiss(self):
        return {
            "type": "ir.actions.act_window",
            "name": _("Dismiss finding"),
            "res_model": "cssk.guardrail.dismiss",
            "view_mode": "form",
            "target": "new",
            "context": {"default_finding_ids": self.ids},
        }

    def _dismiss(self, reason):
        if not (reason or "").strip():
            raise UserError(_("A finding is dismissed only with a reason."))
        now = fields.Datetime.now()
        for finding in self:
            if finding.state == "resolved":
                continue
            finding.write({
                "state": "dismissed",
                "dismiss_reason": reason.strip(),
                "dismissed_by": self.env.user.id,
                "dismissed_on": now,
                "dismissed_fingerprint": finding.fingerprint,
            })

    def action_reopen(self):
        for finding in self.filtered(lambda f: f.state == "dismissed"):
            finding.write({"state": "open", "dismissed_fingerprint": False})
            finding.message_post(body=_("Re-opened by hand."))

    def _sync_seen(self, values, now):
        """Apply one sweep's sighting to an existing finding."""
        self.ensure_one()
        reopen = None
        if self.state == "resolved":
            reopen = _("The rule fires on this record again.")
        elif (self.state == "dismissed"
              and values["fingerprint"] != self.dismissed_fingerprint):
            reopen = _("Re-opened: the data the rule judged has changed since "
                       "it was dismissed. Previous reason: %s",
                       self.dismiss_reason or "")
        vals = dict(values, last_seen=now)
        if reopen:
            vals.update(state="open", dismissed_fingerprint=False)
        self.write(vals)
        if reopen:
            self.message_post(body=reopen)

    def _sync_resolved(self, why):
        for finding in self:
            finding.write({"state": "resolved"})
            finding.message_post(body=why)
