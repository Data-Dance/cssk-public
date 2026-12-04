# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Partner rules (design note § 3 B, and the VAT-prefix rule of § 3 B/D).

Every partner rule judges only the partners the company actually traded with
in the period. A sweep over every contact in the address book would report
prospects, website sign-ups and archived suppliers, which is the noise that
gets a sweep ignored.
"""

from datetime import timedelta

from odoo import _, api, fields, models

from .cssk_guardrail_engine import XI


class CsskGuardrailEngine(models.AbstractModel):
    _inherit = "cssk.guardrail.engine"

    # ------------------------------------------------------------------
    # PARTNER_VAT_PREFIX — the VAT prefix names another state than the
    # partner's country
    # ------------------------------------------------------------------
    @api.model
    def _rule_partner_vat_prefix(self, company, date_from, date_to, records):
        """A VAT number is identified by its prefix; the EC sales list takes
        the member state from it. A prefix that contradicts the country puts
        the row under the wrong state, or VIES under the wrong registry.

        Fires on: an EU prefix that is not the country's own for a partner in
        the EU (Greece is EL, so GR is always wrong; XI only with country GB),
        and an unprefixed
        number on a partner in ANOTHER member state. Left alone: unprefixed
        numbers of domestic partners (in SK the DIČ of a non-payer is often
        kept there, legitimately), non-EU numbers, whose formats this rule
        does not know, and a non-EU partner with an EU number (registered for
        VAT in that state; measured on prod data: a US vendor with an Irish
        number).
        """
        eu = self._eu_codes()
        eu_prefixes = self._eu_vat_prefixes()
        home = self._home(company)
        out = []
        for partner in self._period_partners(company, date_from, date_to, records):
            vat = self._normalise_vat(partner.vat)
            if not vat:
                continue
            country = partner.country_id.code or ""
            prefix = self._vat_prefix(vat)
            problem = ""
            if prefix == "GR":
                problem = _("Greek VAT numbers carry the prefix EL, not GR.")
            elif prefix in eu_prefixes and country in eu | {"GB"}:
                # A partner OUTSIDE the EU quoting an EU number is a company
                # registered for VAT there (a US software vendor with an Irish
                # number): legitimate, and not this rule's business.
                expected = {self._vat_prefix_of(country)}
                if country == "GB":
                    expected.add(XI)
                if prefix not in expected:
                    problem = _(
                        "The VAT number %(vat)s is %(prefix)s, but the "
                        "partner's country is %(country)s.",
                        vat=vat, prefix=prefix, country=country)
            elif not prefix and country in eu and country != home:
                problem = _(
                    "The VAT number %(vat)s of a partner in %(country)s has "
                    "no member-state prefix (expected %(prefix)s…).",
                    vat=vat, country=country,
                    prefix=self._vat_prefix_of(country))
            if problem:
                out.append({
                    "record": partner, "partner": partner,
                    "severity": "warning",
                    "desc": _("VAT number prefix does not match the country"),
                    "detail": problem,
                    "facts": (vat, country),
                })
        return out

    # ------------------------------------------------------------------
    # PARTNER_VIES — VIES not valid, or not checked
    # ------------------------------------------------------------------
    @api.model
    def _rule_partner_vies(self, company, date_from, date_to, records):
        """An EU trading partner whose VAT number VIES did not confirm.

        Only partners with an EU VAT number of ANOTHER member state are
        judged; one without any number is the intra-EU rules' concern. The
        check is "as at" the end of the period (or today for a single
        record), and a confirmation older than the company's maximum age
        counts as not checked (SK § 43 ods. 1 písm. b), CZ § 64 odst. 1:
        the evidence that the customer is identified for VAT).
        """
        max_age = company.cssk_guardrails_vies_max_age or 0
        at_date = date_to or fields.Date.context_today(self)
        out = []
        for partner in self._period_partners(company, date_from, date_to, records):
            vat = self._foreign_eu_vat(partner, company)
            if not vat or not self._member_state(partner, company):
                continue
            ev = self._vies_evidence(partner, company, at_date)
            result = ev["result"]
            severity, detail = "warning", ""
            if result == "invalid":
                detail = _("VIES answered that %(vat)s is not valid (checked on "
                           "%(date)s).", vat=vat, date=ev.get("date") or "?")
            elif result == "unchecked":
                detail = _("%s has never been checked in VIES by this company.",
                           vat)
            elif result == "unconfirmed":
                detail = _("Odoo's VIES check does not confirm %s as valid.", vat)
            elif result == "off":
                severity = "info"
                detail = _("No VIES check runs in this database, so nothing "
                           "records that %s is valid.", vat)
            elif (result == "valid" and max_age and ev.get("date") and at_date
                  and ev["date"] < at_date - timedelta(days=max_age)):
                severity = "info"
                result = "stale"
                detail = _("%(vat)s was last confirmed in VIES on %(date)s, more "
                           "than %(days)s days before %(at)s.",
                           vat=vat, date=ev["date"], days=max_age, at=at_date)
            if detail:
                out.append({
                    "record": partner, "partner": partner,
                    "severity": severity,
                    "desc": _("VAT number not confirmed in VIES"),
                    "detail": detail,
                    "facts": (vat, result),
                })
        return out

    # ------------------------------------------------------------------
    # PARTNER_EU_NO_COUNTRY
    # ------------------------------------------------------------------
    @api.model
    def _rule_partner_eu_no_country(self, company, date_from, date_to, records):
        """A trading partner with an EU VAT number and no country.

        Every filing that lists a partner by member state reads the country:
        our EC sales list groups by it, Odoo's selects by it, and a fiscal
        position never matches a partner without one.
        """
        eu_prefixes = self._eu_vat_prefixes()
        out = []
        for partner in self._period_partners(company, date_from, date_to, records):
            vat = self._normalise_vat(partner.vat)
            if partner.country_id or self._vat_prefix(vat) not in eu_prefixes:
                continue
            out.append({
                "record": partner, "partner": partner,
                "severity": "warning",
                "desc": _("EU partner without a country"),
                "detail": _("%s has an EU VAT number but no country.", vat),
                "facts": (vat,),
            })
        return out
