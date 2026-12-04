# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The rule registry.

A rule is a record (so a company can switch it off, and so it can be listed,
translated and linked to its findings) backed by one method on
``cssk.guardrail.engine`` named ``_rule_<code in lower case>``. The record
declares WHAT the rule is — scope, level, countries, validity, statute, what
to check, guide page — and the method decides WHETHER it fires. A bridge
module adds a rule by shipping a record and the method together.
"""

from odoo import _, api, fields, models
from odoo.tools import SQL
from odoo.exceptions import ValidationError

SCOPES = [
    ("company", "Company"),
    ("partner", "Partner"),
    ("tax", "Tax"),
    ("fiscal_position", "Fiscal position"),
    ("account", "Account"),
    ("document", "Document"),
    ("payment", "Payment"),
    ("period", "Period"),
    ("filing", "Filing"),
]

#: What a rule is about, so the lists can tell the VAT checks from the
#: checks of the books. ``vat``: the fault makes a VAT filing wrong (the tax
#: on a line, a VAT number, a tax or fiscal position). ``accounting``: the
#: fault makes the books wrong whatever the VAT (the receivable or payable
#: account, an unmatched payment, a bill against a purchase order).
CATEGORIES = [
    ("vat", "VAT"),
    ("accounting", "Accounting"),
]

#: The levels of the design note, § 2. Only ``warn`` rules are candidates for
#: the document banner; ``detect`` rules need context a single record lacks
#: and live in the sweep only.
LEVELS = [
    ("prevent", "Prevent"),
    ("guide", "Guide"),
    ("warn", "Warn"),
    ("detect", "Detect"),
    ("reconcile", "Reconcile"),
    ("remind", "Remind"),
]


class CsskGuardrailRule(models.Model):
    _name = "cssk.guardrail.rule"
    _description = "Statutory check rule"
    _order = "sequence, code"
    _rec_name = "name"

    code = fields.Char(required=True, readonly=True, index=True)
    name = fields.Char(required=True, translate=True)
    description = fields.Text(
        translate=True,
        help="What the rule checks, why it matters, and the legitimate cases "
        "it deliberately leaves alone.")
    sequence = fields.Integer(default=10)
    scope = fields.Selection(SCOPES, required=True)
    category = fields.Selection(
        CATEGORIES, required=True, default="vat", readonly=True,
        help="VAT: the fault makes a VAT filing wrong. Accounting: it makes "
        "the books wrong (a receivable or payable account, an unmatched "
        "payment, a bill against a purchase order). Set by the module that "
        "ships the rule.")
    level = fields.Selection(LEVELS, required=True)
    country_codes = fields.Char(
        string="Countries",
        help="Comma-separated ISO codes of the fiscal countries the rule "
        "applies to (e.g. SK,CZ). Empty: every country.")
    date_from = fields.Date(
        string="Valid from",
        help="The rule judges nothing dated before this day — the statute it "
        "applies was not in force.")
    date_to = fields.Date(string="Valid to")
    statute_ref = fields.Char(
        string="Statute",
        help="The provisions the rule rests on, in the statute's own language.")
    fix_hint = fields.Text(
        string="What to check", translate=True,
        help="Where the cause usually is and how to correct it, one step per "
        "line: the contact, product or fiscal-position setting to fix, then "
        "how to have Odoo recompute the document. An unexpected tax is "
        "nearly always the consequence of a setting, so the steps send the "
        "user to the setting rather than to the tax on the line.")
    guide_anchor = fields.Char(
        help="Anchor of the rule's section on this module's guide page.")
    guide_url = fields.Char(compute="_compute_guide_url")
    banner = fields.Boolean(
        string="Qualified for the banner",
        readonly=True,
        help="The rule may show on the invoice or bill itself once the "
        "company switches the banner on. Set by the module that ships the "
        "rule, and only for rules whose false positives were measured as "
        "rare on real data (under 5 % of their findings); a module update "
        "keeps it as shipped. A company switches a qualified rule off for "
        "itself with 'On the banner'.")
    banner_disabled_company_ids = fields.Many2many(
        "res.company", "cssk_guardrail_rule_banner_off_rel",
        "rule_id", "company_id", string="Off the banner for")
    banner_enabled = fields.Boolean(
        compute="_compute_banner_enabled", inverse="_inverse_banner_enabled",
        string="On the banner",
        help="The rule shows on this company's invoices and bills (when the "
        "company's banner is on). Only rules qualified for the banner can "
        "be put on it.")
    disabled_company_ids = fields.Many2many(
        "res.company", "cssk_guardrail_rule_company_off_rel",
        "rule_id", "company_id", string="Switched off for")
    enabled = fields.Boolean(
        compute="_compute_enabled", inverse="_inverse_enabled",
        string="On for this company",
        help="Rules are on by default for the countries they apply to.")
    applicable = fields.Boolean(
        compute="_compute_enabled",
        string="Applies to this company",
        help="The company's fiscal country is one of the rule's countries.")
    finding_ids = fields.One2many("cssk.guardrail.finding", "rule_id")
    open_finding_count = fields.Integer(compute="_compute_open_finding_count")
    filing_keys = fields.Char(
        string="Filings",
        readonly=True,
        help="Comma-separated keys of the filings whose readiness panel "
        "lists this rule's results for the filing's period: vat_return (VAT "
        "return), control_statement (KV DPH / KH), ec_summary (EC sales "
        "list). Set by the module that ships the rule; the bridge module of "
        "each filing reads it.")
    module = fields.Char(
        readonly=True,
        help="The module that implements the rule, whose guide page explains "
        "it. Set in the rule's data record.")

    _code_uniq = models.Constraint(
        "UNIQUE (code)", "A rule code must be unique.")

    @api.constrains("code")
    def _check_method(self):
        engine = self.env["cssk.guardrail.engine"]
        for rule in self:
            if not hasattr(engine, rule._method_name()):
                raise ValidationError(_(
                    "Rule %(code)s has no implementation (%(method)s).",
                    code=rule.code, method=rule._method_name()))

    def _method_name(self):
        self.ensure_one()
        return "_rule_%s" % (self.code or "").lower()

    def _countries(self):
        self.ensure_one()
        return {c.strip().upper() for c in (self.country_codes or "").split(",")
                if c.strip()}

    def _fix_steps(self):
        """The guidance as a list of steps (one per non-empty line of
        ``fix_hint``), in the current language."""
        self.ensure_one()
        return [line.strip() for line in (self.fix_hint or "").splitlines()
                if line.strip()]

    @api.model
    def _reset_fix_translations(self, module, field_names=("fix_hint",),
                                xmlids=None):
        """Drop every non-English value of the given translated fields on the
        rules ``module`` ships, so the module's catalogues fill them again.

        For a migration script: an upgrade writes the new English source
        from the data file but loads the catalogues with ``overwrite=False``,
        which keeps the OLD Slovak and Czech texts of a changed source.
        Post-migration runs before the catalogues load, so clearing here
        lets the new translations in. Rule texts are shipped, not edited by
        users (read-only on the form), so nothing of a user's is lost.
        ``xmlids``: restrict to these record names of the module.
        """
        for name in field_names:
            field = self._fields[name]
            assert field.translate is True, name
            query = SQL(
                """UPDATE cssk_guardrail_rule r
                      SET %(col)s = jsonb_build_object('en_US', r.%(col)s->'en_US')
                     FROM ir_model_data d
                    WHERE d.model = 'cssk.guardrail.rule' AND d.res_id = r.id
                      AND d.module = %(module)s
                      AND r.%(col)s ? 'en_US'""",
                col=SQL.identifier(name), module=module)
            if xmlids:
                query = SQL("%s AND d.name IN %s", query, tuple(xmlids))
            self.env.cr.execute(query)
        self.invalidate_model(list(field_names))

    def _filing_keys(self):
        self.ensure_one()
        return {k.strip() for k in (self.filing_keys or "").split(",")
                if k.strip()}

    def _applies_to_company(self, company):
        self.ensure_one()
        countries = self._countries()
        if not countries:
            return True
        country = company.account_fiscal_country_id or company.country_id
        return (country.code or "") in countries

    def _enabled_for(self, company):
        self.ensure_one()
        return (self._applies_to_company(company)
                and company not in self.disabled_company_ids)

    def _on_banner_for(self, company):
        """The rule shows on the company's document banner: qualified,
        switched on for the company, and not taken off its banner."""
        self.ensure_one()
        return (self.banner and self._enabled_for(company)
                and company not in self.banner_disabled_company_ids)

    def _valid_in(self, date_from, date_to):
        """The rule's validity overlaps the period (either end may be open)."""
        self.ensure_one()
        if self.date_from and date_to and date_to < self.date_from:
            return False
        if self.date_to and date_from and date_from > self.date_to:
            return False
        return True

    def _valid_on(self, day):
        self.ensure_one()
        if not day:
            return True
        return ((not self.date_from or day >= self.date_from)
                and (not self.date_to or day <= self.date_to))

    @api.depends("guide_anchor")
    def _compute_guide_url(self):
        lang = (self.env.lang or "en")[:2]
        page = {"sk": "index_sk.html", "cs": "index_cs.html"}.get(
            lang, "index.html")
        for rule in self:
            module = rule.module or "l10n_cssk_guardrails"
            rule.guide_url = "/%s/static/description/%s%s" % (
                module, page,
                "#%s" % rule.guide_anchor if rule.guide_anchor else "")

    @api.depends("disabled_company_ids", "country_codes")
    @api.depends_context("company")
    def _compute_enabled(self):
        company = self.env.company
        for rule in self:
            rule.applicable = rule._applies_to_company(company)
            rule.enabled = rule._enabled_for(company)

    def _inverse_enabled(self):
        company = self.env.company
        for rule in self:
            if rule.enabled:
                rule.disabled_company_ids = [fields.Command.unlink(company.id)]
            else:
                rule.disabled_company_ids = [fields.Command.link(company.id)]

    @api.depends("banner", "banner_disabled_company_ids",
                 "disabled_company_ids", "country_codes")
    @api.depends_context("company")
    def _compute_banner_enabled(self):
        company = self.env.company
        for rule in self:
            rule.banner_enabled = rule._on_banner_for(company)

    def _inverse_banner_enabled(self):
        company = self.env.company
        for rule in self:
            if rule.banner_enabled and not rule.banner:
                raise ValidationError(_(
                    "Rule %(code)s has not qualified for the banner: its "
                    "false positives were not measured as rare. It stays in "
                    "the period sweep.", code=rule.code))
            if rule.banner_enabled:
                rule.banner_disabled_company_ids = [
                    fields.Command.unlink(company.id)]
            else:
                rule.banner_disabled_company_ids = [
                    fields.Command.link(company.id)]

    @api.depends_context("company")
    def _compute_open_finding_count(self):
        groups = self.env["cssk.guardrail.finding"]._read_group(
            [("rule_id", "in", self.ids), ("state", "=", "open"),
             ("company_id", "=", self.env.company.id)],
            ["rule_id"], ["__count"])
        counts = {rule.id: count for rule, count in groups}
        for rule in self:
            rule.open_finding_count = counts.get(rule.id, 0)

    def _as_kontroly(self, result):
        """One result in the shape of a filing's ``check_kontroly`` entry."""
        self.ensure_one()
        return {
            "code": self.code,
            "severity": result.get("severity", "warning"),
            "desc": result.get("desc") or self.name,
            "detail": result.get("detail") or "",
        }

    def action_open_findings(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "l10n_cssk_guardrails.action_cssk_guardrail_finding")
        action["domain"] = [("rule_id", "=", self.id)]
        action["context"] = {"search_default_open": 1}
        return action
