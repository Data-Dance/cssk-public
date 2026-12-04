# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Rule evaluation, the period sweep, and the helpers every rule shares.

The rule contract
-----------------
``_rule_<code>(company, date_from, date_to, records)`` returns a list of
result dicts::

    {"record": <one record>,        # what the finding is about (required)
     "key": "",                     # separates two findings on one record
     "severity": "warning",         # error / warning / info
     "desc": "...", "detail": "...",
     "facts": (...),                # what was judged: the fingerprint source
     "date": date | None,           # the document's date, if it has one
     "partner": res.partner | None}

``records`` is None for a sweep of the period, or a recordset to evaluate
regardless of the period: the banner passes one document, and the sweep
passes the records of findings it did not see again, to tell "fixed" from
"merely outside this period". A rule must therefore answer for an explicit
record without the period, and must ignore records of a model it does not
judge.
"""

import hashlib
import logging

from odoo import _, api, fields, models
from odoo.tools import float_is_zero

_logger = logging.getLogger(__name__)

#: The VAT-number prefix differs from the ISO country code in one member state
#: (SK poučenie SVDPHv20 and CZ dphshv_epo2.xsd: Greece is EL).
VAT_PREFIX_OF_COUNTRY = {"GR": "EL"}
#: Northern Ireland: prefix XI, ISO country GB (Windsor Framework, goods).
XI = "XI"

SALE_TYPES = ("out_invoice", "out_refund")
PURCHASE_TYPES = ("in_invoice", "in_refund")


class CsskGuardrailEngine(models.AbstractModel):
    _name = "cssk.guardrail.engine"
    _description = "Statutory checks: rule evaluation"

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    @api.model
    def _rules_for(self, company, date_from=None, date_to=None, rules=None,
                   banner=False):
        rules = rules if rules is not None else self.env["cssk.guardrail.rule"].search([])
        return rules.filtered(
            lambda r: r._enabled_for(company)
            and r._valid_in(date_from, date_to)
            and (not banner or r._on_banner_for(company)))

    @api.model
    def evaluate(self, rules, company, date_from=None, date_to=None,
                 records=None):
        """``[(rule, result)]`` for the given rules on one company."""
        out = []
        for rule in rules:
            method = getattr(self.with_company(company), rule._method_name())
            for result in method(company, date_from, date_to, records) or []:
                if not rule._valid_on(result.get("date")):
                    continue
                out.append((rule, result))
        return out

    @api.model
    def check_kontroly(self, codes, company, date_from, date_to):
        """The named rules' results as filing kontroly dicts.

        For a filing that wants to report a guardrail through its own export
        checks: ``{code, severity, desc, detail}``, the shape
        ``_cssk_enforce_kontroly`` already handles. Dismissed findings are
        left out — the dismissal is the accountant's answer to exactly this.
        """
        return [rule._as_kontroly(res) for rule, res in
                self.live_results(codes, company, date_from, date_to)]

    @api.model
    def live_results(self, codes, company, date_from, date_to, records=None):
        """``[(rule, result)]`` of the named rules, evaluated now, without
        the ones dismissed on unchanged facts. Nothing is written."""
        rules = self.env["cssk.guardrail.rule"].search([("code", "in", list(codes))])
        rules = self._rules_for(company, date_from, date_to, rules)
        results = self.evaluate(rules, company, date_from, date_to, records)
        return self._without_dismissed(company, rules, results)

    @api.model
    def _without_dismissed(self, company, rules, results):
        dismissed = self._dismissed_identities(company, rules)
        return [(rule, res) for rule, res in results
                if (rule.id,) + self._identity(res) + (
                    self._fingerprint(res),) not in dismissed]

    @api.model
    def run_sweep(self, company, date_from, date_to, rules=None):
        """Evaluate the period and bring the findings up to date."""
        rules = self._rules_for(company, date_from, date_to, rules)
        results = self.evaluate(rules, company, date_from, date_to)
        return self._sync(company, rules, results)

    #: Severities the document banner shows. An ``info`` result (VIES not
    #: running in the database at all, a confirmation merely older than the
    #: company's maximum age) is worth a line in the sweep, not a warning on
    #: every invoice of the partner.
    BANNER_SEVERITIES = ("error", "warning")

    @api.model
    def _banner_rules(self, move):
        company = move.company_id
        if not company.cssk_guardrails_banner \
                or not move.is_invoice(include_receipts=False):
            return self.env["cssk.guardrail.rule"]
        day = self._move_date(move)
        return self._rules_for(company, day, day, banner=True)

    @api.model
    def _banner_evaluate(self, move, rules):
        """The banner rules' results on one document and its commercial
        partner, every severity (the banner itself leaves ``info`` out).

        The document is judged as of its own date. Its partner is judged as
        of today, the way the sweep re-asks about a finding it did not see
        in the period: the question on the banner is whether the partner's
        data is in order NOW (is the VAT number confirmed in VIES?), and one
        fingerprint per partner keeps a dismissal from flapping between
        invoices of different dates.
        """
        company = move.company_id
        day = self._move_date(move)
        results = self.evaluate(rules, company, day, day, records=move)
        partner = move.commercial_partner_id
        if partner:
            results += self.evaluate(rules, company, None, None,
                                     records=partner)
        return results

    @api.model
    def _for_banner(self, results):
        return [(rule, res) for rule, res in results
                if (res.get("severity") or "warning")
                in self.BANNER_SEVERITIES]

    @api.model
    def document_results(self, move):
        """What the banner shows for one invoice or bill: the live results of
        the company's banner rules, minus the ones dismissed unchanged.
        Nothing is written."""
        rules = self._banner_rules(move)
        if not rules:
            return []
        return self._for_banner(self._without_dismissed(
            move.company_id, rules, self._banner_evaluate(move, rules)))

    @api.model
    def refresh_document(self, move):
        """Bring the findings of ONE document (and of its commercial partner)
        up to date for the company's banner rules: the per-record
        re-evaluation on save and post (design note § 2, level Warn).

        No sweep: only this document and its partner are judged, and only
        their findings are touched. A finding the rules no longer raise on
        them is resolved; one dismissed on unchanged facts stays dismissed;
        one dismissed on facts that changed re-opens. Returns the open
        findings the banner shows.
        """
        Finding = self.env["cssk.guardrail.finding"]
        rules = self._banner_rules(move)
        if not rules:
            return Finding
        company = move.company_id
        records = [move]
        if move.commercial_partner_id:
            records.append(move.commercial_partner_id)
        findings = self._sync_records(company, rules,
                                      self._banner_evaluate(move, rules),
                                      records)
        return findings.filtered(
            lambda f: f.state == "open"
            and f.severity in self.BANNER_SEVERITIES)

    @api.model
    def _sync_records(self, company, rules, results, records):
        """``_sync`` narrowed to the given records: findings of other records
        are neither read nor resolved. ``results`` must be the complete
        verdict of ``rules`` on ``records``."""
        Finding = self.env["cssk.guardrail.finding"]
        now = fields.Datetime.now()
        domain = [("company_id", "=", company.id), ("rule_id", "in", rules.ids)]
        record_domains = [["&", ("res_model", "=", rec._name),
                           ("res_id", "=", rec.id)] for rec in records]
        domain += ["|"] * (len(record_domains) - 1) + [
            leaf for rd in record_domains for leaf in rd]
        existing = Finding.search(domain)
        by_identity = {(f.rule_id.id, f.res_model, f.res_id, f.key or ""): f
                       for f in existing}
        seen = set()
        to_create = []
        touched = Finding
        for rule, result in results:
            identity = (rule.id,) + self._identity(result)
            if identity in seen:
                continue
            seen.add(identity)
            values = self._finding_values(rule, result)
            finding = by_identity.get(identity)
            if finding:
                finding._sync_seen(values, now)
                touched |= finding
            else:
                to_create.append(dict(
                    values, company_id=company.id, rule_id=rule.id,
                    res_model=identity[1], res_id=identity[2],
                    key=identity[3], first_seen=now, last_seen=now))
        created = Finding.create(to_create) if to_create else Finding
        (existing - touched).filtered(
            lambda f: f.state != "resolved")._sync_resolved(
                _("Resolved: the rule no longer fires on this record."))
        return touched | created

    # ------------------------------------------------------------------
    # Findings
    # ------------------------------------------------------------------
    @api.model
    def _identity(self, result):
        record = result["record"]
        return (record._name, record.id, result.get("key") or "")

    @api.model
    def _fingerprint(self, result):
        facts = result.get("facts")
        if facts is None:
            facts = (result.get("desc"), result.get("detail"))
        return hashlib.sha1(repr(facts).encode()).hexdigest()

    @api.model
    def _dismissed_identities(self, company, rules):
        findings = self.env["cssk.guardrail.finding"].search([
            ("company_id", "=", company.id), ("rule_id", "in", rules.ids),
            ("state", "=", "dismissed")])
        return {(f.rule_id.id, f.res_model, f.res_id, f.key or "",
                 f.dismissed_fingerprint) for f in findings}

    @api.model
    def _finding_values(self, rule, result):
        record = result["record"]
        partner = result.get("partner")
        return {
            "severity": result.get("severity") or "warning",
            "desc": result.get("desc") or rule.name,
            "detail": result.get("detail") or "",
            "fingerprint": self._fingerprint(result),
            "record_name": record.display_name,
            "partner_id": partner.id if partner else False,
            "date": result.get("date") or False,
        }

    @api.model
    def _sync(self, company, rules, results):
        Finding = self.env["cssk.guardrail.finding"]
        now = fields.Datetime.now()
        existing = Finding.search([
            ("company_id", "=", company.id), ("rule_id", "in", rules.ids)])
        by_identity = {(f.rule_id.id, f.res_model, f.res_id, f.key or ""): f
                       for f in existing}
        seen = set()
        to_create = []
        for rule, result in results:
            identity = (rule.id,) + self._identity(result)
            if identity in seen:
                continue
            seen.add(identity)
            values = self._finding_values(rule, result)
            finding = by_identity.get(identity)
            if finding:
                finding._sync_seen(values, now)
            else:
                to_create.append(dict(
                    values, company_id=company.id, rule_id=rule.id,
                    res_model=identity[1], res_id=identity[2],
                    key=identity[3], first_seen=now, last_seen=now))
        created = Finding.create(to_create) if to_create else Finding

        # Not seen in this period: fixed, or only outside the period? Ask the
        # rule about those records directly.
        unseen = existing.filtered(
            lambda f: f.state != "resolved"
            and (f.rule_id.id, f.res_model, f.res_id, f.key or "") not in seen)
        for rule in unseen.rule_id:
            mine = unseen.filtered(lambda f, r=rule: f.rule_id == r)
            still = set()
            gone = Finding
            for model in set(mine.mapped("res_model")):
                group = mine.filtered(lambda f, m=model: f.res_model == m)
                if model not in self.env:
                    gone |= group
                    continue
                records = self.env[model].browse(group.mapped("res_id")).exists()
                gone |= group.filtered(lambda f, ids=set(records.ids): f.res_id not in ids)
                if records:
                    for _rule, result in self.evaluate(
                            rule, company, None, None, records=records):
                        still.add((rule.id,) + self._identity(result))
            gone._sync_resolved(_("Resolved: the record no longer exists."))
            (mine - gone).filtered(
                lambda f: (f.rule_id.id, f.res_model, f.res_id, f.key or "")
                not in still)._sync_resolved(
                    _("Resolved: the rule no longer fires on this record."))
        return existing | created

    # ------------------------------------------------------------------
    # Shared helpers for the rules
    # ------------------------------------------------------------------
    @api.model
    def _home(self, company):
        """The company's fiscal country code: the state "domestic" means."""
        country = company.account_fiscal_country_id or company.country_id
        return country.code or ""

    @api.model
    def _eu_codes(self):
        eu = self.env.ref("base.europe", raise_if_not_found=False)
        return set(eu.country_ids.mapped("code")) if eu else set()

    @api.model
    def _vat_prefix_of(self, country_code):
        return VAT_PREFIX_OF_COUNTRY.get(country_code, country_code)

    @api.model
    def _eu_vat_prefixes(self):
        return {self._vat_prefix_of(c) for c in self._eu_codes()} | {XI}

    @api.model
    def _normalise_vat(self, vat):
        return "".join(ch for ch in (vat or "").upper()
                       if ch.isalnum())

    @api.model
    def _vat_prefix(self, vat):
        vat = self._normalise_vat(vat)
        return vat[:2] if len(vat) > 2 and vat[:2].isalpha() else ""

    @api.model
    def _member_state(self, partner, company):
        """The OTHER member state a partner belongs to, as its VAT prefix
        would name it ('' when domestic, third-country or unknown).

        The country decides; with no country, an EU VAT prefix does. A
        partner in GB with an XI number is Northern Ireland (goods).
        """
        partner = partner.commercial_partner_id
        home = self._home(company)
        eu = self._eu_codes()
        country = partner.country_id.code or ""
        prefix = self._vat_prefix(partner.vat)
        if country in eu:
            return self._vat_prefix_of(country) if country != home else ""
        if country == "GB" and prefix == XI:
            return XI
        if not country and prefix in self._eu_vat_prefixes() \
                and prefix != self._vat_prefix_of(home):
            return prefix
        return ""

    @api.model
    def _foreign_eu_vat(self, partner, company):
        """The partner's VAT number if it is an EU number of ANOTHER member
        state, else ''. A foreign company registered at home quotes a home
        number, and is then a domestic customer for VAT."""
        vat = self._normalise_vat(partner.commercial_partner_id.vat)
        prefix = self._vat_prefix(vat)
        if prefix in self._eu_vat_prefixes() \
                and prefix != self._vat_prefix_of(self._home(company)):
            return vat
        return ""

    @api.model
    def _move_date(self, move):
        return (("taxable_supply_date" in move._fields and move.taxable_supply_date)
                or move.invoice_date or move.date)

    @api.model
    def _period_moves(self, company, date_from, date_to, move_types,
                      records=None):
        """Posted documents of the period; for explicit records, those of
        them that are documents of these types (draft included — the banner
        warns before posting)."""
        Move = self.env["account.move"]
        if records is not None:
            moves = records if records._name == "account.move" else Move
            return moves.filtered(
                lambda m: m.company_id == company
                and m.move_type in move_types
                and m.state in ("draft", "posted"))
        domain = [("company_id", "=", company.id), ("state", "=", "posted"),
                  ("move_type", "in", list(move_types))]
        sales = all(t.startswith("out_") for t in move_types)
        if sales and "taxable_supply_date" in Move._fields:
            # Output VAT belongs to the period of the tax point (DUZP).
            domain += [
                "|",
                "&", "&", ("taxable_supply_date", "!=", False),
                ("taxable_supply_date", ">=", date_from),
                ("taxable_supply_date", "<=", date_to),
                "&", "&", ("taxable_supply_date", "=", False),
                ("date", ">=", date_from), ("date", "<=", date_to),
            ]
        else:
            domain += [("date", ">=", date_from), ("date", "<=", date_to)]
        return Move.search(domain)

    @api.model
    def _period_partners(self, company, date_from, date_to, records=None,
                         move_types=SALE_TYPES + PURCHASE_TYPES):
        """Commercial partners the company invoiced or was billed by in the
        period; for explicit records, the partners among them."""
        if records is not None:
            partners = records if records._name == "res.partner" \
                else self.env["res.partner"]
            return partners.commercial_partner_id
        moves = self._period_moves(company, date_from, date_to, move_types)
        return moves.commercial_partner_id

    @api.model
    def _product_lines(self, move):
        return move.invoice_line_ids.filtered(
            lambda line: line.display_type == "product")

    @api.model
    def _flat(self, taxes):
        return taxes.flatten_taxes_hierarchy()

    @api.model
    def _self_assessed(self, tax):
        """Reverse charge / acquisition: the tax is booked and deducted at
        once, which Odoo models as a repartition with a negative factor."""
        return tax.has_negative_factor

    @api.model
    def _zero_rate(self, tax):
        return (not self._self_assessed(tax)
                and tax.amount_type in ("percent", "division", "fixed")
                and float_is_zero(tax.amount, precision_digits=4))

    @api.model
    def _charged(self, tax):
        """VAT actually charged to the customer on the document."""
        return (not self._self_assessed(tax)
                and tax.amount_type in ("percent", "division")
                and tax.amount > 0)

    @api.model
    def _line_kind(self, line):
        """'goods', 'service' or '' (unknown) for one invoice line.

        The product's type decides; without a product, the tax's scope does
        (Odoo's ``tax_scope``). A line of neither is unknown, and the
        goods-only rules leave it alone rather than guess.
        """
        product = line.product_id
        if product:
            if product.type == "service":
                return "service"
            if product.type in ("consu", "combo"):
                return "goods"
        scopes = set(self._flat(line.tax_ids).mapped("tax_scope")) - {False}
        if scopes == {"service"}:
            return "service"
        if scopes == {"consu"}:
            return "goods"
        return ""

    @api.model
    def _tax_names(self, taxes):
        return ", ".join(taxes.mapped("name")) or _("no tax")

    @api.model
    def _line_label(self, line):
        name = (line.name or line.product_id.display_name or "").splitlines()
        return (name[0] if name else _("line %s", line.id))[:60]

    @api.model
    def _vat_id_problem(self, partner, company, at_date):
        """Why the partner's VAT number cannot carry an intra-EU exemption on
        ``at_date``, or '' when nothing is known against it.

        The condition (SK § 43 ods. 1 písm. b), CZ § 64 odst. 1) is that the
        customer is identified for VAT in a member state other than the one
        where dispatch begins and has given that number. VIES is the evidence,
        not the condition, so only a recorded INVALID answer counts against
        it; a number never checked is rule PARTNER_VIES's business.
        """
        partner = partner.commercial_partner_id
        vat = self._normalise_vat(partner.vat)
        if not vat:
            return _("the customer has no VAT number")
        prefix = self._vat_prefix(vat)
        if prefix not in self._eu_vat_prefixes():
            return _("the VAT number %s is not an EU VAT number", vat)
        if prefix == self._vat_prefix_of(self._home(company)):
            return _("the VAT number %s is from the member state the goods "
                     "are dispatched from, not from another one", vat)
        if not self._vat_format_valid(vat):
            return _("the VAT number %s fails the format and check-digit "
                     "test", vat)
        evidence = self._vies_evidence(partner, company, at_date)
        if evidence["result"] == "invalid":
            return _("VIES answered that %(vat)s is not valid (checked on "
                     "%(date)s)", vat=vat, date=evidence.get("date") or "?")
        return ""

    @api.model
    def _vat_format_valid(self, vat):
        try:
            from stdnum.eu import vat as eu_vat
        except ImportError:  # pragma: no cover - stdnum ships with Odoo
            return True
        try:
            return eu_vat.is_valid(vat)
        except Exception:  # noqa: BLE001 - an unknown prefix is not our call
            return True

    @api.model
    def _vies_evidence(self, partner, company, at_date):
        """What is recorded about the VAT number in VIES, as at ``at_date``.

        ``{"source", "result", "date", "number"}`` with result one of
        ``valid``, ``invalid``, ``unchecked`` (a checking module is present
        but this number was never checked for this company), ``unconfirmed``
        (Odoo's own VIES check is on and does not say valid) or ``off`` (no
        VIES check runs at all).

        With ``l10n_cssk_vies`` (``cssk.vies.check``), the company's own
        answered check for the CURRENT number nearest before the date wins,
        else the first one after it (counted only if VALID); a legacy check without a company stands
        in when the company has none. Without it, Odoo's ``vies_valid`` flag
        is all there is, and it carries no date.
        """
        partner = partner.commercial_partner_id
        vat = self._normalise_vat(partner.vat)
        if "cssk.vies.check" in self.env:
            checks = self.env["cssk.vies.check"].sudo().search(
                [("partner_id", "=", partner.id), ("result", "!=", "fault")],
                order="check_date asc, id asc")
            checks = checks.filtered(
                lambda c: not c.vat or self._normalise_vat(c.vat) == vat)
            pool = (checks.filtered(lambda c: c.company_id == company)
                    or checks.filtered(lambda c: not c.company_id))
            if not pool:
                return {"source": "cssk", "result": "unchecked"}
            chosen = pool[-1]
            result = chosen.result
            if at_date:
                before = pool.filtered(
                    lambda c: c.check_date.date() <= at_date)
                chosen = before[-1] if before else pool[0]
                result = chosen.result
                if not before and result == "invalid":
                    # A number found invalid only AFTER the date says nothing
                    # about the date: it may have been deregistered since. A
                    # later VALID answer is kept as evidence, since checking
                    # now is how an older period's finding gets answered.
                    result = "unchecked"
            return {"source": "cssk", "result": result,
                    "date": chosen.check_date.date(),
                    "number": chosen.consultation_number or ""}
        if "vies_valid" in partner._fields and "vat_check_vies" in company._fields:
            if company.vat_check_vies:
                return {"source": "base_vat",
                        "result": "valid" if partner.vies_valid else "unconfirmed"}
        return {"source": None, "result": "off"}
