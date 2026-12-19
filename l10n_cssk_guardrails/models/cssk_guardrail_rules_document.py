# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Document rules: intra-EU sales (design note § 3 D) and EU purchases (§ 3 E).

Each is built to the NARROWER reading wherever the verification notes say the
broad one fires on legitimate documents; the docstrings say what is left alone
and why.
"""

from odoo import _, api, models

from .cssk_guardrail_engine import PURCHASE_TYPES, SALE_TYPES, XI


class CsskGuardrailEngine(models.AbstractModel):
    _inherit = "cssk.guardrail.engine"

    @api.model
    def _shipping_country(self, move):
        if "partner_shipping_id" in move._fields and move.partner_shipping_id:
            return move.partner_shipping_id.country_id.code or ""
        return ""

    @api.model
    def _lines_detail(self, lines):
        return "\n".join(
            "• %s: %s" % (self._line_label(line),
                          self._tax_names(self._flat(line.tax_ids)))
            for line in lines)

    @api.model
    def _lines_facts(self, lines):
        return tuple(sorted(
            (line.id, tuple(sorted(line.tax_ids.ids)),
             line.product_id.id or 0, round(line.balance, 2))
            for line in lines))

    # ------------------------------------------------------------------
    # SALE_DOMESTIC_VAT_EU — domestic VAT charged to an EU business
    # ------------------------------------------------------------------
    @api.model
    def _rule_sale_domestic_vat_eu(self, company, date_from, date_to, records):
        """Domestic VAT on a sale to a customer that quotes a VAT number of
        another member state.

        For goods dispatched to that state the supply is exempt (SK § 43
        ods. 1, CZ § 64 odst. 1); for a B2B service the place of supply is the
        customer's state (SK § 15 ods. 1, CZ § 9 odst. 1). Either way the
        domestic VAT is wrong, and the document is missing from the EC sales
        list.

        Left alone, because domestic VAT is right there:

        * goods delivered to a domestic address (they never leave the state);
        * a customer quoting a HOME VAT number (a foreign company registered
          here);
        * a document under a fiscal position with a foreign VAT number (OSS
          or a foreign registration: the tax there is that state's);
        * a customer without a VAT number (a consumer);
        * a customer whose VAT number VIES answered INVALID on or before the
          document date (``_vies_evidence`` result ``invalid``, the same
          evidence PARTNER_VIES reports): the customer is then not shown to
          be identified for VAT, the exemption cannot be applied, and the
          domestic VAT Odoo chose is right. PARTNER_VIES reports the number.
          A number never checked, or Odoo's own unconfirmed flag (which
          cannot tell a failed check from no check), still fires.

        Not distinguishable from the data and therefore stated in the
        message: services whose place of supply stays domestic by a special
        rule (immovable property, admission to events, short-term hire).
        """
        home = self._home(company)
        out = []
        for move in self._period_moves(company, date_from, date_to, SALE_TYPES,
                                       records):
            partner = move.commercial_partner_id
            vat = self._foreign_eu_vat(partner, company)
            state = self._member_state(partner, company)
            if not vat or not state:
                continue
            if move.fiscal_position_id.foreign_vat:
                continue
            shipping = self._shipping_country(move)
            hits = self.env["account.move.line"]
            for line in self._product_lines(move):
                charged = self._flat(line.tax_ids).filtered(
                    lambda t: self._charged(t) and t.country_id.code == home)
                if not charged:
                    continue
                if self._line_kind(line) == "goods" and shipping == home:
                    continue
                hits |= line
            if hits and self._vies_evidence(
                    partner, company,
                    move.invoice_date or move.date)["result"] == "invalid":
                hits = self.env["account.move.line"]
            if hits:
                detail = _(
                    "%(partner)s quotes the %(state)s VAT number %(vat)s, "
                    "yet these lines carry %(home)s VAT. Goods dispatched "
                    "to another member state are exempt, and a service "
                    "to a business there is taxed where the customer is, "
                    "unless a special place-of-supply rule keeps it here "
                    "(immovable property, admission to events, "
                    "short-term hire):\n%(lines)s",
                    partner=partner.display_name, state=state, vat=vat,
                    home=home, lines=self._lines_detail(hits))
                cause = self._domestic_delivery_cause(move, partner, home)
                if cause:
                    detail = "%s\n\n%s" % (detail, cause)
                out.append({
                    "record": move, "partner": partner,
                    "date": self._move_date(move),
                    "severity": "warning",
                    "desc": _("Domestic VAT charged to an EU business"),
                    "detail": detail,
                    "facts": (vat, state, shipping, self._lines_facts(hits)),
                })
        return out

    @api.model
    def _domestic_delivery_cause(self, move, partner, home):
        """Name the delivery address when it, not the customer, made the
        document domestic.

        Odoo picks the fiscal position from the DELIVERY address
        (``address_get(['delivery'])``), so a delivery contact in the home
        country gives a customer of another member state the domestic
        position and domestic VAT. The customer's own record is then right
        in every field, which is what makes the cause hard to find: an ISP
        that files each rack or circuit end as a delivery address under the
        customer charges domestic VAT to every foreign customer it serves
        here. Whether such an address is a fixed establishment of the
        customer is a question for the accountant, so the message names the
        record and the position and asks; it does not decide.
        """
        if "partner_shipping_id" not in move._fields:
            return ""
        address = move.partner_shipping_id
        if not address or address == partner:
            return ""
        if (address.country_id.code or "") != home:
            return ""
        if (partner.country_id.code or "") == home:
            return ""
        position = move.fiscal_position_id
        return _(
            "The delivery address %(address)s is in %(home)s, and Odoo takes "
            "the fiscal position from the delivery address, not from the "
            "customer: this document got %(position)s. If the customer has "
            "no fixed establishment at that address, correct the address "
            "(for example as an address of another type) or the document's "
            "fiscal position.",
            address=address.display_name, home=home,
            position=(_("the fiscal position %s", position.display_name)
                      if position else _("no fiscal position")),
        )

    # ------------------------------------------------------------------
    # SALE_EU_GOODS_NO_VAT_ID — intra-EU 0 % goods without a valid VAT ID
    # ------------------------------------------------------------------
    @api.model
    def _rule_sale_eu_goods_no_vat_id(self, company, date_from, date_to,
                                      records):
        """A 0 % sale of GOODS to another member state, to a customer whose
        VAT number cannot carry the exemption.

        Since 1. 1. 2020 the customer's VAT identification in another member
        state is a material condition of the exemption (Art. 138(1)(b) of
        Directive 2006/112/EC as amended by Directive 2018/1910; SK § 43
        ods. 1 písm. b), CZ § 64 odst. 1).

        Goods only, by the verification note: a B2B service to another state
        is not an exemption at all, its place of supply is abroad. A line
        whose kind is unknown (no product, no tax scope) is left alone.
        Third-country destinations are exports, not this rule. VIES counts
        only where it answered INVALID — a number never checked is reported
        by PARTNER_VIES instead.
        """
        eu = self._eu_codes()
        home = self._home(company)
        out = []
        for move in self._period_moves(company, date_from, date_to, SALE_TYPES,
                                       records):
            partner = move.commercial_partner_id
            shipping = self._shipping_country(move)
            if shipping and shipping != home and shipping not in eu \
                    and not (shipping == "GB"
                             and self._vat_prefix(partner.vat) == XI):
                continue  # dispatched outside the EU: an export
            if shipping == home:
                continue
            destination = (self._vat_prefix_of(shipping) if shipping in eu
                           else self._member_state(partner, company))
            if not destination:
                continue
            lines = self._product_lines(move).filtered(
                lambda line: self._line_kind(line) == "goods"
                and any(self._zero_rate(t) for t in self._flat(line.tax_ids))
                and not any(self._charged(t) for t in self._flat(line.tax_ids)))
            if not lines:
                continue
            day = move.invoice_date or move.date
            problem = self._vat_id_problem(partner, company, day)
            if not problem:
                continue
            out.append({
                "record": move, "partner": partner,
                "date": self._move_date(move),
                "severity": "warning",
                "desc": _("Intra-EU 0 % goods without a valid VAT number"),
                "detail": _(
                    "Goods to %(state)s at 0 %%, but %(problem)s. The "
                    "exemption needs the customer's VAT identification in "
                    "another member state:\n%(lines)s",
                    state=destination, problem=problem,
                    lines=self._lines_detail(lines)),
                "facts": (self._normalise_vat(partner.vat), destination,
                          problem, self._lines_facts(lines)),
            })
        return out

    # ------------------------------------------------------------------
    # PURCHASE_EU_NO_SELF_ASSESSMENT — EU supplier's bill without
    # self-assessed VAT
    # ------------------------------------------------------------------
    @api.model
    def _rule_purchase_eu_no_self_assessment(self, company, date_from, date_to,
                                             records):
        """A bill from a supplier with a VAT number of another member state,
        whose lines carry neither self-assessed VAT nor any VAT at all.

        An intra-EU acquisition of goods, or a service whose place of supply
        is here, is taxed by the recipient (SK § 69 ods. 2, 3 and 6 with
        § 11; CZ § 108 odst. 2 and 3 with §§ 24 and 25). A line with no
        self-assessing tax leaves the acquisition out of the VAT return.

        Left alone:

        * lines with VAT charged (the supplier registered here and charged
          our VAT);
        * lines booked with an explicit 0 % purchase tax: the accountant has
          classified the purchase as outside the scope of domestic VAT or
          exempt (CZ "0% NA" — plnění nepodléhající dani; an exempt import;
          the Czech middle person's acquisition in triangular trade, which
          is not taxed). That is the place to answer the two causes of the
          false positives measured on real data (2026-11-30, 3 of 7
          findings): passenger transport, whose place of supply is where it
          takes place (SK § 16 ods. 4, CZ § 10a), and a service connected
          with immovable property abroad with the supplier's own VAT charged
          (a motorway vignette; SK § 16 ods. 1, CZ § 10). The same reading as
          TAX_NO_TAGS, which already treats a 0 % purchase tax as outside
          the scope of VAT;
        * suppliers without an EU VAT number of another state.

        NOT distinguishable from the data, and so the reason this rule stays
        in the sweep: the same purchases booked with NO tax at all, which
        looks exactly like a forgotten self-assessment.
        """
        out = []
        for move in self._period_moves(company, date_from, date_to,
                                       PURCHASE_TYPES, records):
            partner = move.commercial_partner_id
            vat = self._foreign_eu_vat(partner, company)
            state = self._member_state(partner, company)
            if not vat or not state:
                continue
            lines = self._product_lines(move).filtered(
                lambda line: not any(
                    self._self_assessed(t) or self._charged(t)
                    or self._zero_rate(t)
                    for t in self._flat(line.tax_ids)))
            if not lines:
                continue
            out.append({
                "record": move, "partner": partner,
                "date": move.date,
                "severity": "warning",
                "desc": _("EU supplier's bill without self-assessed VAT"),
                "detail": _(
                    "%(partner)s (%(vat)s) is a supplier from %(state)s, and "
                    "these lines carry no tax at all. If the supply is taxed "
                    "abroad (passenger transport, a hotel, fuel, a motorway "
                    "vignette or a conference abroad, with the supplier's "
                    "own VAT), book the lines with a 0 %% purchase tax for "
                    "supplies outside the scope of domestic VAT, or dismiss "
                    "with that reason:\n%(lines)s",
                    partner=partner.display_name, vat=vat, state=state,
                    lines=self._lines_detail(lines)),
                "facts": (vat, state, self._lines_facts(lines)),
            })
        return out
