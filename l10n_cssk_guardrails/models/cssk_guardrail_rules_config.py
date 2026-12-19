# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Configuration rules (design note § 3 C): taxes and fiscal positions.

Engine-neutral by construction. Odoo's own tax reports select journal items
by TAX TAG, so an untagged tax is invisible to them whatever any other module
thinks; that is the one fact the tax rule reads. What a particular filing of
ours additionally needs from a tax (a KV/KH section, an EC code) belongs to
that filing's readiness check, not here.
"""

from odoo import _, api, models


class CsskGuardrailEngine(models.AbstractModel):
    _inherit = "cssk.guardrail.engine"

    # ------------------------------------------------------------------
    # TAX_NO_TAGS — a tax used in the period that no tax report sees
    # ------------------------------------------------------------------
    @api.model
    def _period_taxes(self, company, date_from, date_to, records):
        """Taxes on the period's posted journal items (as base or as tax),
        with their usage count; group taxes are replaced by their children,
        which are what carries the repartition."""
        Tax = self.env["account.tax"]
        if records is not None:
            taxes = records if records._name == "account.tax" else Tax
            taxes = taxes.filtered(lambda t: t.company_id.root_id == company.root_id)
            return {tax: 0 for tax in self._flat(taxes)}
        Line = self.env["account.move.line"]
        domain = [("company_id", "=", company.id),
                  ("parent_state", "=", "posted"),
                  ("date", ">=", date_from), ("date", "<=", date_to)]
        usage = {}
        for tax, count in Line._read_group(
                domain + [("tax_ids", "!=", False)], ["tax_ids"], ["__count"]):
            usage[tax] = usage.get(tax, 0) + count
        for tax, count in Line._read_group(
                domain + [("tax_line_id", "!=", False)], ["tax_line_id"],
                ["__count"]):
            usage[tax] = usage.get(tax, 0) + count
        flat = {}
        for tax, count in usage.items():
            for child in self._flat(tax):
                flat[child] = flat.get(child, 0) + count
        return flat

    @api.model
    def _tax_untagged_is_expected(self, tax):
        """A tax that legitimately carries no tag at all. Here: a 0 %
        purchase tax (outside the scope of VAT). The EC sales list bridge
        adds the supplies a country's return leaves out altogether."""
        return tax.type_tax_use == "purchase" and self._zero_rate(tax)

    @api.model
    def _rule_tax_no_tags(self, company, date_from, date_to, records):
        """A tax used in the period whose repartition lines carry no tax tag,
        on one side or both.

        Fires on: no tag on any invoice or refund repartition line (the tax
        reaches no report line at all — the empty-return case), and a tag on
        one side only (credit notes, or invoices, vanish from the return).

        Left alone (``_tax_untagged_is_expected``): a 0 % PURCHASE tax without
        tags. Purchases outside the scope of VAT are legitimately unreported,
        and Odoo's own Czech chart ships its "0 % not subject" tax exactly
        so. A 0 % SALE tax is judged, except where the EC sales list bridge
        knows the return leaves the supply out (a Slovak EU service).
        """
        out = []
        for tax, count in self._period_taxes(
                company, date_from, date_to, records).items():
            if tax.amount_type == "group":
                continue
            inv = tax.invoice_repartition_line_ids.tag_ids
            ref = tax.refund_repartition_line_ids.tag_ids
            if not inv and not ref:
                if self._tax_untagged_is_expected(tax):
                    continue
                detail = _("No repartition line of %(tax)s carries a tax tag, "
                           "so Odoo's tax reports leave out all %(count)s "
                           "journal items that use it.", tax=tax.display_name,
                           count=count) if count else _(
                    "No repartition line of %s carries a tax tag, so Odoo's "
                    "tax reports leave it out.", tax.display_name)
                key = "none"
            elif not ref:
                detail = _("%s is tagged on invoices but not on credit notes: "
                           "a credit note with this tax reaches no report "
                           "line.", tax.display_name)
                key = "refund"
            elif not inv:
                detail = _("%s is tagged on credit notes but not on invoices: "
                           "an invoice with this tax reaches no report line.",
                           tax.display_name)
                key = "invoice"
            else:
                continue
            out.append({
                "record": tax, "key": key,
                "severity": "error" if key == "none" else "warning",
                "desc": _("Tax without tax tags"),
                "detail": detail,
                "facts": (key, tuple(sorted(inv.ids)), tuple(sorted(ref.ids))),
            })
        return out

    # ------------------------------------------------------------------
    # FPOS_ORDER — fiscal positions 19.0's first match never reaches
    # ------------------------------------------------------------------
    @api.model
    def _fpos_countries(self, fpos):
        """The countries a position can match, or None for every country."""
        if fpos.country_id:
            return {fpos.country_id.id}
        if fpos.country_group_id:
            return set(fpos.country_group_id.country_ids.ids)
        return None

    @api.model
    def _fpos_covers(self, first, later):
        """Every partner ``later`` matches is matched by ``first`` too, by
        the criteria of ``account.fiscal.position._get_fpos_validation_functions``
        (VAT required, VAT absent for a non-payer position, zip range,
        states, country, country group)."""
        if first.vat_required and not later.vat_required:
            return False
        # A position for partners who are not VAT payers (l10n_cssk_core)
        # matches only those WITHOUT a VAT number, so it covers no position
        # that also takes partners with one.
        if "cssk_vat_non_payer" in first._fields and first.cssk_vat_non_payer \
                and not later.cssk_vat_non_payer:
            return False
        c_first, c_later = self._fpos_countries(first), self._fpos_countries(later)
        if c_first is not None and (c_later is None or not c_later <= c_first):
            return False
        if first.zip_from and first.zip_to:
            if not (later.zip_from and later.zip_to
                    and first.zip_from <= later.zip_from
                    and later.zip_to <= first.zip_to):
                return False
        if first.state_ids:
            if not later.state_ids or not later.state_ids <= first.state_ids:
                return False
        excluded = first.country_group_id.exclude_state_ids \
            if "exclude_state_ids" in first.country_group_id._fields else None
        if excluded and not (later.state_ids and not (later.state_ids & excluded)):
            return False
        return True

    @api.model
    def _rule_fpos_order(self, company, date_from, date_to, records):
        """Odoo 19 applies the FIRST automatic fiscal position that matches,
        by sequence (``_get_first_matching_fpos``); 18.0 preferred a
        VAT-required one whatever its sequence. Two findings:

        * a position that an earlier one always pre-empts — worst when the
          earlier one does not require a VAT number and the later one does:
          every EU business then gets the consumer treatment (found on prod
          after the 19.0 upgrade: 23 % VAT to a Czech business);
        * an automatic position for EU partners that maps a sale tax to 0 %
          without requiring a VAT number, which gives the exemption to
          consumers as well.
        """
        FPos = self.env["account.fiscal.position"]
        if records is not None and records._name != "account.fiscal.position":
            return []
        positions = FPos.search(FPos._check_company_domain(company)
                                + [("auto_apply", "=", True)])
        ordered = positions.sorted(
            key=lambda f: (-len(f.company_id.sudo().parent_ids), f.sequence, f.id))
        judged = records if records is not None else ordered
        eu = set(self.env.ref("base.europe").country_ids.ids) \
            if self.env.ref("base.europe", raise_if_not_found=False) else set()
        home_id = (company.account_fiscal_country_id or company.country_id).id
        out = []
        for index, later in enumerate(ordered):
            if later not in judged:
                continue
            for first in ordered[:index]:
                if not self._fpos_covers(first, later):
                    continue
                if later.vat_required and not first.vat_required:
                    detail = _(
                        "%(later)s requires a VAT number, but %(first)s comes "
                        "before it and matches the same partners with or "
                        "without one, so a business never gets %(later)s. "
                        "Give %(later)s the lower sequence.",
                        later=later.display_name, first=first.display_name)
                else:
                    detail = _(
                        "%(later)s is never applied automatically: %(first)s "
                        "comes before it and matches every partner it would.",
                        later=later.display_name, first=first.display_name)
                out.append({
                    "record": later, "key": "shadow:%s" % first.id,
                    "severity": "error" if later.vat_required else "warning",
                    "desc": _("Fiscal position never reached"),
                    "detail": detail,
                    "facts": (first.id, first.sequence, later.sequence,
                              first.vat_required, later.vat_required),
                })
                break
            countries = self._fpos_countries(later)
            reaches_eu = countries is not None and bool(
                (countries & eu) - {home_id})
            # Only a CHARGED tax mapped to 0 % grants an exemption. Odoo's
            # Slovak chart maps its domestic 0 % to a 0 % goods variant inside
            # the EU-consumer position; that maps nothing away and is right.
            zero_sale = later.tax_ids.filtered(
                lambda t: t.type_tax_use == "sale" and self._zero_rate(t)
                and any(self._charged(o) for o in t.original_tax_ids))
            if reaches_eu and zero_sale and not later.vat_required:
                out.append({
                    "record": later, "key": "eu_zero",
                    "severity": "warning",
                    "desc": _("EU fiscal position without “VAT required”"),
                    "detail": _(
                        "%(fpos)s applies automatically to EU partners and "
                        "maps sales to %(taxes)s, but does not require a VAT "
                        "number: a consumer gets the intra-EU exemption too.",
                        fpos=later.display_name,
                        taxes=self._tax_names(zero_sale)),
                    "facts": (tuple(sorted(zero_sale.ids)),),
                })
        return out
