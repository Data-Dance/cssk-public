# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The EC sales list adapter: what our engine leaves out, and why.

It mirrors ``cssk.ec.summary.statement._eligible_move_lines`` and
``_compute_line_values`` rather than re-deciding what belongs on the list:
the period is the statement's own ``_cssk_period_move_ids``, a line is in
when one of its taxes carries ``cssk_ec_summary_code`` (and the move line's
``_cssk_ec_transaction_code`` hook returns a code), and the row key is
(commercial partner's country, ``_cssk_ec_partner_vat``, code).
"""

from odoo import _, api, models

from odoo.addons.l10n_cssk_guardrails.models.cssk_guardrail_engine import SALE_TYPES


class CsskGuardrailEngine(models.AbstractModel):
    _inherit = "cssk.guardrail.engine"

    @api.model
    def _tax_untagged_is_expected(self, tax):
        """TAX_NO_TAGS leaves alone a supply the country's return carries on
        no row (a Slovak EU service: súhrnný výkaz only), by the same helper
        the VAT return's readiness panel asks."""
        return (super()._tax_untagged_is_expected(tax)
                or tax._cssk_on_no_vat_return_row())

    @api.model
    def _ec_period_moves(self, company, date_from, date_to, records):
        """The statement's own documents for the period: posted, by the
        statement's period rule, invoices and credit notes only."""
        Move = self.env["account.move"]
        if records is not None:
            moves = records if records._name == "account.move" else Move
            return moves.filtered(lambda m: m.company_id == company
                                  and m.state == "posted"
                                  and m.move_type in SALE_TYPES)
        ids = self.env["cssk.ec.summary.statement"]._cssk_period_move_ids(
            company, date_from, date_to)
        return Move.browse(ids).filtered(lambda m: m.move_type in SALE_TYPES)

    @api.model
    def _ec_included(self, line):
        """The engine's own verdict on one move line."""
        return bool(line.tax_ids.filtered("cssk_ec_summary_code")
                    and line._cssk_ec_transaction_code())

    # ------------------------------------------------------------------
    # EC_NOT_IN_STATEMENT
    # ------------------------------------------------------------------
    @api.model
    def _rule_ec_not_in_statement(self, company, date_from, date_to, records):
        """A sale that looks intra-EU, with lines the statement leaves out.

        "Looks intra-EU": the customer is in another member state (country,
        or VAT prefix where the country is missing) or quotes a VAT number of
        one. A line it leaves out is reported with its reason:

        * a 0 % tax without ``cssk_ec_summary_code`` — the classic setup gap;
        * VAT charged to a customer quoting a foreign EU VAT number (except
          goods delivered to a domestic address, where VAT is right and the
          list rightly excludes them);
        * no tax at all, on a sale to a customer with a foreign EU VAT number.

        Left alone: VAT charged to a customer without a VAT number (a
        consumer, rightly not listed). Not distinguishable, and so said in
        the message: a supply exempt under the domestic exemptions (SK §§ 28
        to 42, CZ §§ 51 to 62) is legitimately 0 % and not listed.
        """
        # Not a copy of the statement's readiness item ``ec_tax_uncoded``
        # (l10n_cssk_ec_summary_base): that one answers "which TAX to fix"
        # for the period, this one "which DOCUMENTS are missing, and why".
        # Two of the three reasons below (VAT charged to an EU business, no
        # tax at all) are cases the readiness check deliberately skips, and
        # the third is read from the engine's own inclusion test
        # (``_ec_included``), not from a second judgement of the tax. Both
        # show on the statement form: the panel names the tax, the button
        # lists the documents.
        home = self._home(company)
        out = []
        for move in self._ec_period_moves(company, date_from, date_to, records):
            partner = move.commercial_partner_id
            foreign_vat = self._foreign_eu_vat(partner, company)
            if not (self._member_state(partner, company) or foreign_vat):
                continue
            shipping = self._shipping_country(move)
            reasons = []
            for line in self._product_lines(move):
                if self._ec_included(line):
                    continue
                taxes = self._flat(line.tax_ids)
                zero = taxes.filtered(self._zero_rate)
                charged = taxes.filtered(self._charged)
                if zero and not charged:
                    reasons.append((line, _(
                        "%s carries no EC sales list code",
                        self._tax_names(zero))))
                elif charged and foreign_vat:
                    if self._line_kind(line) == "goods" and shipping == home:
                        continue
                    reasons.append((line, _(
                        "VAT charged (%s), so it is not an intra-EU supply",
                        self._tax_names(charged))))
                elif not taxes and foreign_vat:
                    reasons.append((line, _("no tax on the line")))
            if not reasons:
                continue
            out.append({
                "record": move, "partner": partner,
                "date": self._move_date(move),
                "severity": "warning",
                "desc": _("Not in the EC sales list"),
                "detail": _(
                    "%(partner)s (%(where)s) — these lines are left out of "
                    "the EC sales list. If the supply is exempt under a "
                    "domestic exemption, that is right; dismiss with that "
                    "reason:\n%(lines)s",
                    partner=partner.display_name,
                    where=foreign_vat or self._member_state(partner, company),
                    lines="\n".join("• %s: %s" % (self._line_label(line), why)
                                    for line, why in reasons)),
                "facts": (foreign_vat, self._lines_facts(
                    self.env["account.move.line"].union(
                        *[line for line, _why in reasons]))),
            })
        return out

    # ------------------------------------------------------------------
    # EC_ROW_WRONG
    # ------------------------------------------------------------------
    @api.model
    def _rule_ec_row_wrong(self, company, date_from, date_to, records):
        """A document the statement includes, on a row that is wrong.

        The row key is (customer's country, VAT number, code). Reported:

        * no VAT number — the export's VIES preflight blocks the whole
          statement on it;
        * no country — the row has no member state;
        * a domestic or third-country customer — the list is for supplies to
          OTHER member states.
        """
        eu = self._eu_codes()
        home = self._home(company)
        out = []
        for move in self._ec_period_moves(company, date_from, date_to, records):
            lines = self._product_lines(move).filtered(self._ec_included)
            if not lines:
                continue
            partner = move.commercial_partner_id
            vat = lines[0]._cssk_ec_partner_vat()
            country = partner.country_id.code or ""
            problems = []
            if not vat:
                problems.append(_("the customer has no VAT number, so the "
                                  "export is blocked"))
            if not country:
                problems.append(_("the customer has no country"))
            elif country == home:
                problems.append(_("the customer is in %s, not in another "
                                  "member state", country))
            elif country not in eu:
                problems.append(_("the customer is in %s, outside the EU",
                                  country))
            if not problems:
                continue
            out.append({
                "record": move, "partner": partner,
                "date": self._move_date(move),
                "severity": "error" if not vat or not country else "warning",
                "desc": _("Wrong row in the EC sales list"),
                "detail": _("%(partner)s: %(problems)s.",
                            partner=partner.display_name,
                            problems="; ".join(problems)),
                "facts": (vat, country, self._lines_facts(lines)),
            })
        return out
