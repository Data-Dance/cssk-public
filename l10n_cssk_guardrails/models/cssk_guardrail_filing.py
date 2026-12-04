# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""What a filing's readiness panel shows of the statutory checks.

The filings (VAT return, control statement, EC sales list) live in modules
this one does not depend on, and they do not depend on this one. A small
auto-install bridge per filing names its filing by a key and asks here; the
rule records say which filings they concern (``cssk.guardrail.rule.
filing_keys``), so a rule shipped later reaches the right panels without the
bridges knowing it.

What the panel gets is the live verdict of those rules on the filing's
company and period, without the results dismissed on unchanged facts and
without the rules switched off for the company or not valid in the period —
one item per rule, in the shape of ``l10n_cssk_core``'s readiness items, and
never blocking: a guardrail informs, the export decides. Nothing is written
on the way; the link to the findings runs the sweep on click.
"""

import logging

from odoo import _, api, models

_logger = logging.getLogger(__name__)

#: The filing states in which the panel lists guardrail results. A submitted
#: filing's period is locked (submission sets the tax lock date), so its
#: documents are corrected by a supplementary filing — a new record, in
#: draft, where the results show again. A cancelled or historical one is a
#: record, not work in progress.
FILING_OPEN_STATES = ("draft", "preview", "exported")

#: How many record names one panel line quotes before "…".
FILING_NAMES_SHOWN = 3


class CsskGuardrailEngine(models.AbstractModel):
    _inherit = "cssk.guardrail.engine"

    # ------------------------------------------------------------------
    # Evaluation
    # ------------------------------------------------------------------
    @api.model
    def _filing_rules(self, filing_key, company, date_from, date_to):
        """The rules concerning ``filing_key`` that are on for the company
        and valid in the period."""
        rules = self.env["cssk.guardrail.rule"].search(
            [("filing_keys", "!=", False)])
        rules = rules.filtered(lambda r: filing_key in r._filing_keys())
        return self._rules_for(company, date_from, date_to, rules)

    @api.model
    def _filing_evaluate(self, rules, company, date_from, date_to):
        """``evaluate`` rule by rule, each behind a savepoint: a failing
        rule is logged and skipped, never allowed to take the filing form
        down (the way the document banner treats one)."""
        results = []
        for rule in rules:
            try:
                with self.env.cr.savepoint(flush=False):
                    results += self.evaluate(rule, company, date_from, date_to)
            except Exception:  # noqa: BLE001 - see docstring
                _logger.exception(
                    "Statutory check %s failed on the readiness of %s, "
                    "%s to %s; left out of the panel", rule.code,
                    company.display_name, date_from, date_to)
        return results

    @api.model
    def filing_results(self, filing_key, company, date_from, date_to,
                       partners=None):
        """``[(rule, result)]`` of the rules concerning ``filing_key`` on the
        company and period, evaluated now, without the ones dismissed on
        unchanged facts and without ``info`` results. Nothing is written.

        ``partners``: when given, a result about a partner is kept only for
        these partners (the EC sales list cares about customers, not about
        the period's suppliers).
        """
        engine = self.with_company(company)
        rules = engine._filing_rules(filing_key, company, date_from, date_to)
        if not rules:
            return []
        results = engine._filing_evaluate(rules, company, date_from, date_to)
        # The banner's severities: an ``info`` result (no VIES check runs in
        # the database at all) is worth a line in the sweep, not one on
        # every filing of every period.
        results = engine._for_banner(results)
        if partners is not None:
            results = [(rule, res) for rule, res in results
                       if res["record"]._name != "res.partner"
                       or res["record"] in partners]
        return engine._without_dismissed(company, rules, results)

    # ------------------------------------------------------------------
    # The panel
    # ------------------------------------------------------------------
    @api.model
    def _filing_noun(self, rule):
        nouns = {
            "document": _("document(s)"),
            "partner": _("partner(s)"),
            "tax": _("tax(es)"),
            "fiscal_position": _("fiscal position(s)"),
            "account": _("account(s)"),
        }
        return nouns.get(rule.scope) or _("record(s)")

    @api.model
    def filing_readiness_items(self, filing_key, company, date_from, date_to,
                               known=(), partners=None, findings_url=False):
        """One advisory readiness item per rule with live results.

        ``known``: ``{(model, res_id)}`` the filing's own readiness items
        already name; a result about one of those records is left out, since
        the filing's own check says the same thing in its form's words (the
        VAT return's untagged-tax item and TAX_NO_TAGS name the same tax).

        ``findings_url``: where "open the findings" leads for a rule with
        more than one record (the bridge's server action on the filing).
        With one record, the item opens that record.
        """
        results = self.filing_results(filing_key, company, date_from,
                                      date_to, partners=partners)
        known = set(known or ())
        groups = {}
        for rule, res in results:
            record = res["record"]
            if (record._name, record.id) in known:
                continue
            groups.setdefault(rule, {})
            # One record, one line: two results on one record (a tax tagged
            # on neither side and the same tax judged again) count once.
            groups[rule].setdefault(record, res)
        items = []
        for rule in sorted(groups, key=lambda r: (r.sequence, r.code)):
            by_record = groups[rule]
            records = sorted(by_record, key=lambda r: r.display_name or "")
            items.append(self._filing_item(rule, records, by_record,
                                           findings_url))
        return items

    @api.model
    def _filing_fix(self, rule):
        """The rule's guidance, kept to one line for the readiness panel:
        the first step (the most likely cause, by the order of the rule's
        steps) and how many more the finding and the banner show."""
        steps = rule._fix_steps()
        if not steps:
            return ""
        if len(steps) == 1:
            return " " + _("What to check: %s", steps[0])
        return " " + _("What to check: %(step)s (and %(count)d more on the "
                       "finding)", step=steps[0], count=len(steps) - 1)

    @api.model
    def _filing_item(self, rule, records, by_record, findings_url):
        count = len(records)
        fix = self._filing_fix(rule)
        if count == 1:
            record = records[0]
            res = by_record[record]
            detail = (res.get("detail") or res.get("desc") or "").strip()
            message = _(
                "Statutory check “%(rule)s”: %(record)s. %(detail)s",
                rule=rule.name, record=record.display_name,
                detail=detail) + fix
            target = {"model": record._name, "res_id": record.id,
                      "label": record.display_name, "url": False}
        else:
            names = ", ".join(r.display_name or "" for r in
                              records[:FILING_NAMES_SHOWN])
            if count > FILING_NAMES_SHOWN:
                names += ", …"
            message = _(
                "Statutory check “%(rule)s”: %(count)d %(noun)s of this "
                "period (%(names)s).",
                rule=rule.name, count=count,
                noun=self._filing_noun(rule), names=names) + fix
            target = {"model": False, "res_id": False,
                      "label": _("the findings (%d)", count) if findings_url
                      else False,
                      "url": findings_url or False}
        return dict({
            "key": "guardrail_%s" % rule.code.lower(),
            "message": message,
            "blocking": False,
            "guardrail_code": rule.code,
            "guardrail_count": count,
        }, **target)

    # ------------------------------------------------------------------
    # The link: the period's findings
    # ------------------------------------------------------------------
    @api.model
    def open_filing_findings(self, filing_key, company, date_from, date_to,
                             partners=None):
        """Bring the findings of the filing's rules up to date for the
        period and open the ones the panel counts, grouped by rule.

        Runs as superuser, like the banner's refresh: findings are the
        system's record of what the rules said, and whoever may read the
        filing may cause them. One failing rule is logged and skipped.
        """
        engine = self.sudo().with_company(company)
        rules = engine._filing_rules(filing_key, company, date_from, date_to)
        results = engine.filing_results(filing_key, company, date_from,
                                        date_to, partners=partners)
        for rule in rules:
            try:
                with self.env.cr.savepoint():
                    engine.run_sweep(company, date_from, date_to, rule)
            except Exception:  # noqa: BLE001 - one rule must not hide the rest
                _logger.exception("Statutory check %s could not sweep %s, "
                                  "%s to %s", rule.code, company.display_name,
                                  date_from, date_to)
        wanted = {(rule.id,) + self._identity(res) for rule, res in results}
        findings = self.env["cssk.guardrail.finding"].search([
            ("company_id", "=", company.id), ("rule_id", "in", rules.ids),
            ("state", "=", "open")]).filtered(
                lambda f: (f.rule_id.id, f.res_model, f.res_id, f.key or "")
                in wanted)
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "l10n_cssk_guardrails.action_cssk_guardrail_finding")
        action["domain"] = [("id", "in", findings.ids)]
        action["context"] = {"search_default_group_rule": 1}
        return action


class CsskGuardrailFilingMixin(models.AbstractModel):
    """The filing side, for a bridge to mix into its filing model.

    The filing model must have ``company_id``, ``date_from``, ``date_to`` and
    ``state``. The bridge sets the two class attributes, adds
    ``_cssk_guardrail_readiness_items(issues)`` to its readiness items and
    lets ``_cssk_readiness_url`` honour an item's ``url``; the methods here
    carry distinct names, so mixing in overrides nothing of the filing.
    """

    _name = "cssk.guardrail.filing.mixin"
    _description = "Statutory checks on a filing's readiness panel"

    #: The filing's key in ``cssk.guardrail.rule.filing_keys``.
    _cssk_guardrail_filing = False
    #: XML id of the bridge's server action opening the period's findings.
    _cssk_guardrail_findings_action = False

    def _cssk_guardrail_applies(self):
        """Whether the panel lists guardrail results for this filing: a
        filing in progress with its period set. Not in Settings (a blank
        record with no period), not on a submitted, cancelled or historical
        filing, and not while the export collects its blocking items
        (context ``cssk_readiness_no_guardrails``): nothing here blocks, so
        the export need not pay for it."""
        self.ensure_one()
        return bool(
            self._cssk_guardrail_filing
            and not self.env.context.get("cssk_readiness_no_guardrails")
            and self.company_id and self.date_from and self.date_to
            and self.state in FILING_OPEN_STATES)

    def _cssk_guardrail_partners(self):
        """The partners whose partner-rule results concern this filing, or
        None for every partner the period traded with."""
        return None

    def _cssk_guardrail_findings_url(self):
        self.ensure_one()
        # ``isinstance(False, int)`` is true: test the id itself as well.
        if not self._cssk_guardrail_findings_action or not self.id \
                or not isinstance(self.id, int):
            return False
        return "/odoo/%s/%s/action-%s" % (
            self._name, self.id, self._cssk_guardrail_findings_action)

    def _cssk_guardrail_readiness_items(self, issues):
        """The advisory items of the statutory checks for this filing's
        period; ``issues`` are the filing's own items, whose records are not
        named twice. Never raises: a failure is logged, the panel goes on
        without these items."""
        self.ensure_one()
        if not self._cssk_guardrail_applies():
            return []
        known = {(i["model"], i["res_id"]) for i in issues
                 if i.get("model") and i.get("res_id")}
        try:
            return self.env["cssk.guardrail.engine"].filing_readiness_items(
                self._cssk_guardrail_filing, self.company_id, self.date_from,
                self.date_to, known=known,
                partners=self._cssk_guardrail_partners(),
                findings_url=self._cssk_guardrail_findings_url())
        except Exception:  # noqa: BLE001 - the form must open regardless
            _logger.exception("Statutory checks left out of the readiness of "
                              "%s %s", self._name, self.id)
            return []

    def _cssk_guardrail_open_findings(self):
        """The server action's target: the period's findings of this
        filing's rules, brought up to date."""
        self.ensure_one()
        self.check_access("read")
        return self.env["cssk.guardrail.engine"].open_filing_findings(
            self._cssk_guardrail_filing, self.company_id, self.date_from,
            self.date_to, partners=self._cssk_guardrail_partners())
