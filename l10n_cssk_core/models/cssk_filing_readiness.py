# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Filing readiness: what a company still lacks for a form to export.

ONE source of truth for the master-data preconditions of every statutory
export. ``_cssk_readiness_issues`` lists them as items; the export's own
``_cssk_preflight_export`` raises on the **blocking** ones through the same
list, so the panel on the form can never call a company ready that the export
would refuse on its master data, and the export never refuses something the
panel did not name.

An item is a dict::

    {"key": "sk_tax_office",          # stable, for tests and overrides
     "message": "...",                # the text the export raises / shows
     "blocking": True,                # the export refuses while it stands
     "model": "res.company", "res_id": 1, "label": "My Company"}  # to fix

Blocking items are exactly the preconditions the export enforced before this
existed, moved here unchanged. Everything new is **advisory**: shown, never
refusing — a tax that reaches no row of the form, a person type that is not
set. They are the faults that produce a wrong filing rather than none.

What stays OUT of this list: checks on the statement's own content (a row
without the counterparty's VAT number, a document reference too long, the
kontrolné pravidlá). They are about documents, need the computed rows, and
still raise at export as before. So the panel promises one thing only: the
company's master data and the configuration of the taxes it used are what this
form needs.
"""
import logging
from collections import defaultdict

from dateutil.relativedelta import relativedelta
from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

from odoo.addons.l10n_cssk_core.tools import is_valid_ico


def _readiness_depends(model):
    return [name for name in ("company_id", "date_from", "date_to",
                              "period_type", "version_id", "state")
            if name in model._fields]


class CSSKStatutorySubmissionMixin(models.AbstractModel):
    _inherit = "cssk.statutory.submission.mixin"

    #: Whether this form shows its readiness (the panel, the Settings line).
    #: Opt-in, because the panel is a promise: its "blocks export" items must
    #: be exactly what the form's export refuses, and a form whose export
    #: does its own identification checks without going through
    #: ``_cssk_raise_readiness`` cannot make it. The export side is NOT
    #: opt-in: the base ``_cssk_preflight_export`` raises the blocking items
    #: for every form that calls it.
    _cssk_readiness_enabled = False

    cssk_readiness_html = fields.Html(
        compute="_compute_cssk_readiness", sanitize=False,
        string="Filing readiness")
    cssk_readiness_count = fields.Integer(compute="_compute_cssk_readiness")
    cssk_readiness_blocking = fields.Boolean(
        compute="_compute_cssk_readiness")

    @api.depends(_readiness_depends)
    def _compute_cssk_readiness(self):
        for rec in self:
            issues = [] if (not rec._cssk_readiness_enabled
                            or rec.state == "legacy" or not rec.company_id) else (
                rec._cssk_readiness_issues())
            rec.cssk_readiness_count = len(issues)
            rec.cssk_readiness_blocking = any(i["blocking"] for i in issues)
            rec.cssk_readiness_html = (
                rec._cssk_readiness_render(issues) if issues else False)

    # ------------------------------------------------------------------
    # items
    # ------------------------------------------------------------------
    @api.model
    def _cssk_readiness_item(self, key, message, record=None, blocking=False):
        return {
            "key": key, "message": message, "blocking": bool(blocking),
            "model": record._name if record else False,
            "res_id": record.id if record else False,
            "label": record.display_name if record else False,
        }

    def _cssk_readiness_issues(self):
        """Every readiness item of this filing, blocking ones included.

        Overrides extend the list and call ``super``. Keep the work cheap:
        this runs on every read of the form.
        """
        self.ensure_one()
        company = getattr(self, "company_id", None)
        if not company:
            return []
        issues = []
        if company.account_fiscal_country_id.code not in ("SK", "CZ"):
            issues.append(self._cssk_readiness_item(
                "fiscal_country",
                _("The fiscal country of %(company)s is %(country)s. Czech "
                  "and Slovak filings are made by a company whose fiscal "
                  "country is the Czech Republic or Slovakia; set it on the "
                  "company (Accounting settings → Fiscal country).",
                  company=company.display_name,
                  country=company.account_fiscal_country_id.display_name
                  or _("not set")),
                company))
        if not company.vat and self._cssk_filer_needs_company_vat():
            issues.append(self._cssk_readiness_item(
                "company_vat",
                _("Company '%(company)s' has no VAT number set, but the "
                  "exported XML must carry it as the filer identification. "
                  "Set the 'Tax ID' (VAT) field on the company (Settings → "
                  "Users & Companies → Companies → %(company)s) and export "
                  "again.", company=company.display_name),
                company, blocking=True))
        if self._cssk_readiness_needs_ico():
            ico = company.company_registry or ""
            if not ico or not is_valid_ico(ico):
                issues.append(self._cssk_readiness_item(
                    "company_ico",
                    _("Company '%(company)s' has no valid IČO (Company ID): "
                      "%(value)s. The form identifies the company by it.",
                      company=company.display_name,
                      value=ico or _("not set")),
                    company))
        if (self._cssk_readiness_needs_person_type()
                and not company.l10n_cssk_person_type_id):
            issues.append(self._cssk_readiness_item(
                "person_type",
                _("Company '%(company)s' has no entity type (legal entity or "
                  "natural person). The form differs between the two; set "
                  "'Entity Type' on the company.",
                  company=company.display_name),
                company))
        issues += self._cssk_readiness_vat_period_issues()
        return issues

    def _cssk_readiness_needs_ico(self):
        """Whether this form identifies the filer by its IČO. Off by
        default; the financial statements and the income-tax return say
        yes."""
        return False

    def _cssk_readiness_needs_person_type(self):
        """Whether this form differs between a legal entity and a natural
        person. Off by default; a country or a form says yes."""
        return False

    # ------------------------------------------------------------------
    # the company's VAT period
    # ------------------------------------------------------------------
    def _cssk_readiness_follows_vat_period(self):
        """Whether this filing is made for the company's VAT period (the VAT
        return itself, a control statement). The EC sales list is not: its
        period follows the kind of supply."""
        return False

    def _cssk_company_vat_period(self):
        """``(period_type, return)`` of the company's last VAT return before
        this filing, or ``(False, None)``. There is no VAT-period field on a
        Community company; the returns filed say what it is."""
        self.ensure_one()
        if "cssk.vat.return" not in self.env or not self.company_id:
            return False, None
        VatReturn = self.env["cssk.vat.return"]
        domain = VatReturn._cssk_period_history_domain(self.company_id)
        if self._name == "cssk.vat.return" and self.id:
            domain.append(("id", "!=", self.id))
        date_from = getattr(self, "date_from", False)
        if date_from:
            domain.append(("date_from", "<", date_from))
        last = VatReturn.search(domain, order="date_from desc, id desc",
                                limit=1)
        return last.period_type, last

    def _cssk_readiness_vat_period_issues(self):
        self.ensure_one()
        if (not self._cssk_readiness_follows_vat_period()
                or "period_type" not in self._fields or not self.period_type):
            return []
        period_type, last = self._cssk_company_vat_period()
        if not period_type or period_type == self.period_type:
            return []
        labels = dict(self._fields["period_type"]._description_selection(
            self.env))
        return [self._cssk_readiness_item(
            "vat_period",
            _("This filing is %(this)s, but the company's previous VAT return "
              "(%(last)s) is %(other)s. Check that the company's VAT period "
              "really changed.",
              this=labels.get(self.period_type, self.period_type).lower(),
              other=labels.get(period_type, period_type).lower(),
              last=last.display_name),
            last)]

    # ------------------------------------------------------------------
    # taxes used in the period
    # ------------------------------------------------------------------
    def _cssk_readiness_window(self):
        """The period whose documents the tax checks read: the filing's own,
        or the last twelve months for a filing not yet given one (Settings).
        """
        self.ensure_one()
        date_from = getattr(self, "date_from", False)
        date_to = getattr(self, "date_to", False)
        if date_from and date_to:
            return date_from, date_to
        today = fields.Date.context_today(self)
        return today.replace(day=1) - relativedelta(months=12), today

    def _cssk_readiness_period_lines(self, domain=None):
        """Posted base and tax lines of the window, by the filing's own
        period rule."""
        self.ensure_one()
        date_from, date_to = self._cssk_readiness_window()
        move_ids = self._cssk_period_move_ids(self.company_id, date_from,
                                              date_to)
        if not move_ids:
            return self.env["account.move.line"]
        return self.env["account.move.line"].search([
            ("move_id", "in", move_ids),
            ("company_id", "=", self.company_id.id),
            "|", ("tax_ids", "!=", False), ("tax_line_id", "!=", False),
        ] + (domain or []))

    @staticmethod
    def _cssk_lines_taxes(lines):
        """``{tax: lines}`` of the taxes on ``lines``, group taxes flattened.

        Built from ids and browsed once per tax: adding lines to a recordset
        one at a time copies it on every step, which over a year of posted
        lines (tens of thousands) took half a minute on each Settings load.
        A period uses few distinct tax combinations, so each is flattened once.
        """
        flattened = {}
        line_ids = defaultdict(list)
        for line in lines:
            combo = (line.tax_ids._ids, line.tax_line_id.id)
            tax_ids = flattened.get(combo)
            if tax_ids is None:
                tax_ids = flattened[combo] = (
                    line.tax_ids | line.tax_line_id
                ).flatten_taxes_hierarchy()._ids
            for tax_id in tax_ids:
                line_ids[tax_id].append(line.id)
        Tax = lines.env["account.tax"]
        return {Tax.browse(tax_id): lines.browse(ids)
                for tax_id, ids in line_ids.items()}

    # ------------------------------------------------------------------
    # enforcement and rendering
    # ------------------------------------------------------------------
    def _cssk_raise_readiness(self):
        """Raise the blocking items of this filing, one message per item."""
        for rec in self:
            blocking = [i for i in rec._cssk_readiness_issues()
                        if i["blocking"]]
            if len(blocking) == 1:
                raise UserError(blocking[0]["message"])
            if blocking:
                raise UserError("\n".join(
                    "• %s" % i["message"] for i in blocking))
        return True

    @api.model
    def _cssk_readiness_url(self, item):
        if not item["model"] or not item["res_id"]:
            return False
        return "/odoo/%s/%s" % (item["model"], item["res_id"])

    def _cssk_readiness_render(self, issues):
        rows = []
        for item in sorted(issues, key=lambda i: not i["blocking"]):
            badge = (Markup('<span class="badge text-bg-danger me-1">%s</span>')
                     % _("Blocks export") if item["blocking"] else
                     Markup('<span class="badge text-bg-warning me-1">%s</span>')
                     % _("Check"))
            url = self._cssk_readiness_url(item)
            link = (Markup(' <a href="%s" target="_blank" rel="noopener noreferrer">%s</a>') % (
                url, _("Open %s", item["label"])) if url else Markup(""))
            rows.append(Markup("<li>%s%s%s</li>") % (
                badge, escape(item["message"]), link))
        return Markup(
            '<div class="o_cssk_readiness"><b>%s</b><ul class="mb-0">%s</ul>'
            '</div>') % (
                _("What this company still lacks for this form:"),
                Markup("").join(rows))

    # ------------------------------------------------------------------
    # Settings: one line per installed form
    # ------------------------------------------------------------------
    @api.model
    def _cssk_readiness_form_models(self):
        """The concrete filing models installed, by technical name."""
        registry = self.env.registry
        seen, todo = set(), ["cssk.statutory.submission.mixin"]
        while todo:
            for child in registry[todo.pop()]._inherit_children:
                if child not in seen:
                    seen.add(child)
                    todo.append(child)
        return sorted(name for name in seen
                      if not registry[name]._abstract
                      and not registry[name]._transient)

    @api.model
    def _cssk_readiness_summary(self, company):
        """``[(form label, issues)]`` for ``company``, one per form."""
        out = []
        for name in self._cssk_readiness_form_models():
            Model = self.env[name].with_company(company)
            if (not Model._cssk_readiness_enabled
                    or not Model._cssk_readiness_in_settings()):
                continue
            label = self.env._(Model._cssk_form_label)
            try:
                with self.env.cr.savepoint():
                    issues = Model.new(
                        {"company_id": company.id})._cssk_readiness_issues()
            except Exception as exc:  # noqa: BLE001 - one form must not hide the rest
                # Shown, not swallowed: a form whose checks cannot run on a
                # blank record says so on its line.
                _logger.warning("readiness of %s for %s failed", name,
                                company.display_name, exc_info=True)
                issues = [self._cssk_readiness_item(
                    "readiness_failed",
                    _("The checks of this form could not run here: %s", exc))]
            out.append((label, issues))
        return out

    @api.model
    def _cssk_readiness_in_settings(self):
        """Whether this form gets a line in Settings. A form that is only a
        part of another one (an annex rendered inside its parent) says no."""
        return True

    @api.model
    def _cssk_readiness_summary_html(self, company):
        """The Settings block: one line per installed form. Its tax checks
        read the last twelve months, as no filing period is chosen there."""
        lines = []
        for label, issues in self._cssk_readiness_summary(company):
            if not issues:
                lines.append(Markup(
                    '<li><i class="fa fa-check text-success me-1"/>'
                    '<b>%s</b>: %s</li>') % (
                        label, _("nothing missing in the master data")))
                continue
            blocking = sum(1 for i in issues if i["blocking"])
            items = Markup("").join(
                Markup("<li>%s%s</li>") % (
                    escape(i["message"]),
                    Markup(' <a href="%s" target="_blank" rel="noopener noreferrer">%s</a>') % (
                        self._cssk_readiness_url(i), _("Open"))
                    if self._cssk_readiness_url(i) else Markup(""))
                for i in sorted(issues, key=lambda i: not i["blocking"]))
            head = (_("%(n)d item(s), %(b)d of them block the export",
                      n=len(issues), b=blocking) if blocking
                    else _("%(n)d item(s) to check", n=len(issues)))
            icon = "fa-times-circle text-danger" if blocking else (
                "fa-exclamation-triangle text-warning")
            lines.append(Markup(
                '<li><details><summary><i class="fa %s me-1"/><b>%s</b>: %s'
                '</summary><ul>%s</ul></details></li>') % (
                    icon, label, head, items))
        if not lines:
            return False
        return Markup('<ul class="list-unstyled mb-0">%s</ul>') % Markup(
            "").join(lines)
