# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Accounting rules: the errors an accountant meets most often, whatever the
VAT (owner request 2026-12-01, from the accountant's own list).

Her principle, which every message and step follows: Odoo is always right.
An unexpected result means a wrong setting on the contact, the product, the
fiscal position or the account, so the rules name the setting and send the
user to fix it and have Odoo recompute, never to overwrite the document by
hand.

Core ``account`` fields only: the rules must work in Community with OCA's
``account_reconcile_oca`` as well as with Odoo's ``account_accountant``.
"""

from collections import Counter

from odoo import _, api, models

from .cssk_guardrail_engine import PURCHASE_TYPES, SALE_TYPES

RECEIVABLE = "asset_receivable"
PAYABLE = "liability_payable"
#: Which account type a document's amount due belongs on.
TERM_TYPE = {t: RECEIVABLE for t in SALE_TYPES} | {
    t: PAYABLE for t in PURCHASE_TYPES}


class CsskGuardrailEngine(models.AbstractModel):
    _inherit = "cssk.guardrail.engine"

    # ------------------------------------------------------------------
    # Shared
    # ------------------------------------------------------------------
    @api.model
    def _documents(self, company, date_from, date_to, records,
                   move_types=SALE_TYPES + PURCHASE_TYPES):
        """``_period_moves`` for sales and purchases separately, so that
        sales keep their tax-point period (DUZP) and purchases their
        accounting date."""
        sales = tuple(t for t in move_types if t in SALE_TYPES)
        purchases = tuple(t for t in move_types if t in PURCHASE_TYPES)
        moves = self.env["account.move"]
        if sales:
            moves |= self._period_moves(company, date_from, date_to, sales,
                                        records)
        if purchases:
            moves |= self._period_moves(company, date_from, date_to,
                                        purchases, records)
        return moves

    # ------------------------------------------------------------------
    # PARTNER_ACCOUNT_TYPE — the contact's receivable / payable account is
    # not of the receivable / payable type
    # ------------------------------------------------------------------
    @api.model
    def _rule_partner_account_type(self, company, date_from, date_to,
                                   records):
        """A trading partner whose receivable account (as set for this
        company) is not of the type *Receivable*, or whose payable account
        is not of the type *Payable*; and the same for the company's
        default, which every contact without its own account takes.

        The domain on the two fields (``account/models/partner.py``) only
        filters the drop-down: an import, a write from code, or an account
        retyped later in the chart gets through. In 19.0 a NEW invoice to
        such a contact cannot be saved at all
        (``account.move.line._check_payable_receivable``: "Any journal item
        on a receivable account must have a due date and vice versa", which
        does not name the contact's setting), verified on 2026-12-01; the
        documents posted before an account was retyped show as paid at once
        (the accountant: "Faktúra po vystavení je hneď Paid"), which
        INVOICE_NO_RECEIVABLE reports on the document.

        Judged: the partners the company invoiced or was billed by in the
        period (as every partner rule), and the company's default only in a
        sweep or when the company itself is asked about. Empty fields are
        left alone: Odoo then falls back to the company default.
        """
        out = []
        fields_types = (
            ("property_account_receivable_id", RECEIVABLE, "receivable"),
            ("property_account_payable_id", PAYABLE, "payable"),
        )
        if records is None or (records._name == "res.company"
                               and company in records):
            Default = self.env["ir.default"].sudo()
            for field, expected, key in fields_types:
                account_id = Default._get("res.partner", field,
                                          company_id=company.id)
                account = self.env["account.account"].browse(
                    account_id).exists() if account_id else None
                if account and account.account_type != expected:
                    out.append(self._partner_account_result(
                        company, company, account, expected, key, True))
        for partner in self._period_partners(company, date_from, date_to,
                                             records):
            own = partner.with_company(company)
            for field, expected, key in fields_types:
                account = own[field]
                if account and account.account_type != expected:
                    out.append(self._partner_account_result(
                        company, partner, account, expected, key, False))
        return out

    @api.model
    def _partner_account_result(self, company, record, account, expected,
                                key, default):
        types = dict(self.env["account.account"]._fields[
            "account_type"]._description_selection(self.env))
        if default:
            detail = _(
                "The default %(which)s account of contacts in this company "
                "is %(account)s, of the type %(type)s instead of %(expected)s. "
                "Every contact without its own account takes it: Odoo "
                "refuses to save a new invoice to them and does not track "
                "what is due on the account.",
                which=types.get(expected), account=account.display_name,
                type=types.get(account.account_type, account.account_type),
                expected=types.get(expected))
        else:
            detail = _(
                "The %(which)s account of %(partner)s is %(account)s, of the "
                "type %(type)s instead of %(expected)s. Odoo refuses to save "
                "a new invoice to the contact, and the documents posted "
                "before show as paid with nothing left to pay or collect.",
                which=types.get(expected), partner=record.display_name,
                account=account.display_name,
                type=types.get(account.account_type, account.account_type),
                expected=types.get(expected))
        return {
            "record": record, "key": key,
            "partner": record if record._name == "res.partner" else None,
            "severity": "error" if default else "warning",
            "desc": _("Receivable or payable account of the wrong type"),
            "detail": detail,
            "facts": (key, account.id, account.account_type),
        }

    # ------------------------------------------------------------------
    # INVOICE_NO_RECEIVABLE — an invoice whose amount due Odoo does not
    # track
    # ------------------------------------------------------------------
    @api.model
    def _rule_invoice_no_receivable(self, company, date_from, date_to,
                                    records):
        """An invoice or bill with a non-zero total whose amount due is not
        on a receivable (sales) or payable (purchases) account.

        Odoo sums what is left to pay from the lines of the type
        ``payment_term`` alone, and only for an account it reconciles
        (``account.move._compute_amount``,
        ``account.move.line._compute_amount_residual``). A payment-term line
        on another account, or no such line at all, leaves nothing to pay:
        the invoice is *Paid* as soon as it is posted, and stays out of the
        follow-up and the payment run.

        Odoo 19 refuses to SAVE such a document
        (``_check_payable_receivable``), so it arises afterwards or around
        the ORM: the receivable or payable account retyped in the chart
        after posting (allowed while nothing on it is reconciled), or an
        import that writes the lines directly.

        Drafts are judged when the banner asks (warned before posting); the
        sweep reads posted documents. A zero total is left alone: there is
        nothing to pay.
        """
        out = []
        for move in self._documents(company, date_from, date_to, records):
            currency = move.currency_id or company.currency_id
            if currency.is_zero(move.amount_total):
                continue
            expected = TERM_TYPE[move.move_type]
            terms = move.line_ids.filtered(
                lambda line: line.display_type == "payment_term")
            wrong = terms.filtered(
                lambda line, e=expected: line.account_id.account_type != e
                or not line.account_id.reconcile)
            if terms and not wrong:
                continue
            types = dict(self.env["account.account"]._fields[
                "account_type"]._description_selection(self.env))
            if wrong:
                detail = _(
                    "The amount due is booked on %(accounts)s, which is not "
                    "a %(expected)s account, so Odoo sees nothing to pay on "
                    "the document: it drops out of the payment run and the "
                    "follow-up, and shows as paid once Odoo recomputes it, "
                    "although nobody paid it.",
                    accounts=", ".join(wrong.account_id.mapped("display_name")),
                    expected=types.get(expected))
            else:
                detail = _(
                    "The document has no line with the amount due, so Odoo "
                    "sees nothing to pay on it: it drops out of the payment "
                    "run and the follow-up, and shows as paid, although "
                    "nobody paid it.")
            out.append({
                "record": move, "partner": move.commercial_partner_id or None,
                "date": self._move_date(move),
                "severity": "error",
                "desc": _("Invoice paid as soon as it is posted"),
                "detail": detail,
                "facts": (expected, tuple(sorted(wrong.account_id.ids)),
                          bool(terms), currency.round(move.amount_total)),
            })
        return out

    # ------------------------------------------------------------------
    # LINE_NO_TAX — an invoice line with no tax at all
    # ------------------------------------------------------------------
    @api.model
    def _vat_payer_on(self, company, day):
        """Whether the company charges VAT on ``day``.

        Our registration modules record the registration and its date
        (``l10n_sk_vat_registration``, ``l10n_cz_vat_registration``): when
        one of them knows the company's category or date, it decides — a
        § 7 / § 7a registrant or an identifikovaná osoba is not a payer, and
        nothing before the registration date is taxed. Without them, a VAT
        number on the company is the sign, which errs towards checking: a
        Czech neplátce also holds a DIČ in the VAT field. Override to
        decide otherwise.
        """
        partner = company.partner_id
        for prefix in ("l10n_sk", "l10n_cz"):
            since_f = "%s_vat_payer_since" % prefix
            category_f = "%s_vat_registration_category" % prefix
            full_f = "%s_is_full_vat_payer" % prefix
            if since_f not in partner._fields:
                continue
            since = partner[since_f]
            category = partner[category_f] if category_f in partner._fields \
                else False
            if category and full_f in partner._fields \
                    and not partner[full_f]:
                return False
            if since:
                return not day or day >= since
            if category:
                return True
        return bool(company.vat)

    @api.model
    def _untaxed_lines(self, move):
        """Product lines with no tax and a non-zero amount, without the
        lines that are no supply at all: a rounding difference
        (``_is_rounding_line``), a down payment or an advance deducted
        (``_is_advance_deduction``), and a line on a receivable or payable
        account (a set-off)."""
        currency = move.currency_id or move.company_id.currency_id
        lines = self._product_lines(move)
        return lines.filtered(
            lambda line: not line.tax_ids
            and not currency.is_zero(line.price_subtotal)
            and line.account_id.account_type not in (RECEIVABLE, PAYABLE)
            and not self._is_rounding_line(line, lines)
            and not self._is_advance_deduction(line))

    @api.model
    def _is_rounding_line(self, line, lines):
        """A rounding difference booked as a line of its own: no product and
        an amount within half a cent per line of the document plus two
        cents. That is the band within which the AI bill extraction
        (``account_invoice_ai_extract``) absorbs a printed total's per-line
        rounding with a "Rounding difference (invoice total)" line, and the
        same shape as one typed by hand. Matched by amount, not by the
        label, which is written in the language of whoever created it.
        Odoo's own cash rounding is a line of type ``rounding``, never a
        product line."""
        if line.product_id:
            return False
        band = 0.005 * len(lines) + 0.02
        currency = line.currency_id or line.company_currency_id
        return currency.compare_amounts(abs(line.price_subtotal), band) <= 0

    @api.model
    def _is_advance_deduction(self, line):
        """A down payment or an advance deducted on the final document: a
        line Odoo marks as a down payment (``is_downpayment``, also our
        advance-invoice modules' deductions), or a NEGATIVE line without a
        product, which is how a supplier's deduction of an advance paid is
        booked from its invoice ("Odpočet zálohy VS …", gross). It settles a
        payment rather than describing a supply. Left out with it: a
        product-less negative line that is really an untaxed discount, which
        the data cannot tell apart."""
        if "is_downpayment" in line._fields and line.is_downpayment:
            return True
        return not line.product_id and line.price_subtotal < 0

    @api.model
    def _rule_line_no_tax(self, company, date_from, date_to, records):
        """An invoice or bill line with no tax at all, in a company that
        charges VAT (``_vat_payer_on``).

        A line with no tax reaches no row of the VAT return or the control
        statement (the accountant: "faktúra, ktorá nejde do DP"). The cause
        is nearly always the product (no sales or purchase tax) or the
        contact's fiscal position, and Odoo puts the right tax back on its
        own once the setting is fixed. A supply that is genuinely outside
        the scope of VAT, or exempt, still takes a tax: the 0 % tax for it,
        which every chart ships, so that the return and the books say what
        it is.

        Left alone: lines of zero amount, section and note lines, cash
        rounding (not product lines), a rounding difference booked as a line
        (``_is_rounding_line``), a down payment or an advance deducted
        (``_is_advance_deduction``), lines on a receivable or payable
        account (a set-off), and the bill of a supplier the data marks as no
        VAT payer (``_non_payer_supplier``). PURCHASE_EU_NO_SELF_ASSESSMENT
        may report the same line of an EU supplier's bill in the sweep, with
        its own reason.
        """
        out = []
        for move in self._documents(company, date_from, date_to, records):
            day = self._move_date(move)
            if not self._vat_payer_on(company, day):
                continue
            if move.move_type in PURCHASE_TYPES \
                    and self._non_payer_supplier(move):
                # A bill without VAT from a supplier the data marks as no
                # VAT payer is right as it stands: such a supplier has no
                # VAT to charge, so every line has the same answer.
                continue
            lines = self._untaxed_lines(move)
            if not lines:
                continue
            out.append({
                "record": move, "partner": move.commercial_partner_id or None,
                "date": day,
                "severity": "warning",
                "desc": _("Invoice line without a tax"),
                "detail": _(
                    "These lines carry no tax, so the VAT return and the "
                    "control statement leave them out:\n%s",
                    "\n".join("• %s" % self._line_label(line)
                              for line in lines)),
                "facts": tuple(sorted(
                    (line.id, line.product_id.id or 0,
                     line.company_currency_id.round(line.balance))
                    for line in lines)),
            })
        return out

    # ------------------------------------------------------------------
    # Suppliers who are not VAT payers
    # ------------------------------------------------------------------
    @api.model
    def _non_payer_fpos(self, move):
        """The document's fiscal position, when it is one for partners who
        are not VAT payers (``cssk_vat_non_payer``, ``l10n_cssk_core``);
        empty otherwise, and wherever that module is not installed."""
        fpos = move.fiscal_position_id
        if fpos and "cssk_vat_non_payer" in fpos._fields \
                and fpos.cssk_vat_non_payer:
            return fpos
        return fpos.browse()

    @api.model
    def _registry_vat_payer(self, partner):
        """What the state register said about the partner's VAT
        registration when it was last asked (``l10n_cssk_registry_verify``):
        True, False, or None when it was never answered."""
        if "cssk_registry_vat_registered" not in partner._fields \
                or partner.cssk_registry_outcome != "verified":
            return None
        return bool(partner.cssk_registry_vat_registered)

    @api.model
    def _non_payer_supplier(self, move):
        """Why the data says the supplier of this bill is not a VAT payer,
        or "": the bill's fiscal position is one for non-payers, or the
        state register found no VAT registration. Never the mere absence of
        a VAT number, which is just as often a number nobody typed in."""
        fpos = self._non_payer_fpos(move)
        if fpos:
            return _("the bill's fiscal position %s is the one for suppliers "
                     "who are not VAT payers", fpos.display_name)
        if self._registry_vat_payer(move.commercial_partner_id) is False:
            return _("the state register shows no VAT registration of "
                     "the supplier")
        return ""

    @api.model
    def _rule_bill_vat_from_non_payer(self, company, date_from, date_to,
                                      records):
        """A bill that deducts VAT from a supplier who is not a VAT payer.

        Only a VAT payer charges VAT, and only the VAT a payer charged can be
        deducted (SK § 49 ods. 1, § 51 ods. 1 písm. a) ZDPH; CZ § 72
        odst. 1, § 73 odst. 1 ZDPH): the tax office takes such a deduction
        back, with a penalty. Either the bill is booked with the wrong tax,
        or the supplier has registered for VAT since and the contact (or
        the register check) is out of date. Reported when the bill's fiscal
        position is one for non-payers or the register found no VAT
        registration (``_non_payer_supplier``), and a line carries VAT
        charged by the supplier (``_charged``); a self-assessed tax is the
        buyer's own and is left alone.
        """
        out = []
        for move in self._documents(company, date_from, date_to, records,
                                    move_types=PURCHASE_TYPES):
            day = self._move_date(move)
            if not self._vat_payer_on(company, day):
                continue
            why = self._non_payer_supplier(move)
            if not why:
                continue
            lines = self._product_lines(move).filtered(
                lambda line: any(self._charged(tax)
                                 for tax in self._flat(line.tax_ids)))
            if not lines:
                continue
            out.append({
                "record": move, "partner": move.commercial_partner_id or None,
                "date": day,
                "severity": "error" if self._non_payer_fpos(move)
                else "warning",
                "desc": _("VAT deducted from a supplier who is not a VAT "
                          "payer"),
                "detail": _(
                    "These lines deduct VAT, but %(why)s:\n%(lines)s",
                    why=why, lines="\n".join(
                        "• %s (%s)" % (self._line_label(line), ", ".join(
                            line.tax_ids.mapped("name")))
                        for line in lines)),
                "facts": tuple(sorted(
                    (line.id, tuple(sorted(line.tax_ids.ids)))
                    for line in lines)),
            })
        return out

    @api.model
    def _rule_bill_non_payer_fpos_vat_payer(self, company, date_from,
                                            date_to, records):
        """A bill booked under the fiscal position for non-payers from a
        supplier who is a VAT payer: his VAT is not deducted.

        The position applies on its own only to a contact WITHOUT a VAT
        number, so this is a position chosen by hand on the contact or the
        bill, or a contact that got its VAT number after the bill was
        made. Not wrong towards the tax office, but money left on the
        table, and the next bill will be booked the same way. Reported when
        the contact has a VAT number or the state register showed a VAT
        registration; for a Czech contact only the register counts, since
        a Czech neplátce holds a DIČ in the VAT field as well.
        """
        out = []
        for move in self._documents(company, date_from, date_to, records,
                                    move_types=PURCHASE_TYPES):
            fpos = self._non_payer_fpos(move)
            if not fpos:
                continue
            day = self._move_date(move)
            if not self._vat_payer_on(company, day):
                continue
            partner = move.commercial_partner_id
            vat = partner.vat if partner.vat and partner.vat != "/" else ""
            if partner.country_id.code == "CZ":
                # A Czech neplátce holds a DIČ in the same field, so only
                # the register can tell (see _vat_payer_on).
                vat = ""
            if not vat and not self._registry_vat_payer(partner):
                continue
            if vat:
                detail = _(
                    "%(partner)s has the VAT number %(vat)s, but the bill "
                    "uses %(fpos)s, the fiscal position for suppliers who are "
                    "not VAT payers, so the VAT on it is not deducted.",
                    partner=partner.display_name, vat=vat,
                    fpos=fpos.display_name)
            else:
                detail = _(
                    "The state register shows a VAT registration of "
                    "%(partner)s, but the bill uses %(fpos)s, the fiscal "
                    "position for suppliers who are not VAT payers, so the "
                    "VAT on it is not deducted.",
                    partner=partner.display_name, fpos=fpos.display_name)
            out.append({
                "record": move, "partner": partner or None,
                "date": day,
                "severity": "warning",
                "desc": _("Bill from a VAT payer booked as from a non-payer"),
                "detail": detail,
                "facts": (fpos.id, vat, bool(
                    self._registry_vat_payer(partner))),
            })
        return out

    # ------------------------------------------------------------------
    # LINE_TAX_OVERRIDDEN — the tax on a line is not the one Odoo proposes
    # ------------------------------------------------------------------
    @api.model
    def _proposed_taxes(self, line):
        """The taxes Odoo itself puts on the line from its product and the
        document's fiscal position (``account.move.line._get_computed_taxes``,
        the computation behind "Update Taxes and Accounts"), or None when
        the product has no tax of its own for the document's side."""
        company = line.move_id.company_id
        domain = self.env["account.tax"]._check_company_domain(company)
        product = line.product_id.sudo()
        own = (product.taxes_id if line.move_id.is_sale_document(
            include_receipts=True) else product.supplier_taxes_id)
        if not own.filtered_domain(domain):
            return None
        return line._get_computed_taxes() or self.env["account.tax"]

    # Fields of account.tax that name, order or scope a tax but change
    # nothing it books or reports. tax_scope is here on purpose: a chart's
    # service and goods variants of one rate ("23% S" / "23% T") differ only
    # in it. is_domestic only says which fiscal positions offer the tax.
    # price_include_override is compared through its effect, price_include
    # (an explicit "Tax Excluded" and the company default of "excluded" are
    # the same tax).
    _CSSK_TAX_COSMETIC_FIELDS = frozenset((
        "id", "name", "description", "invoice_label", "sequence", "active",
        "tax_scope", "is_domestic", "price_include_override",
        "create_date", "write_date", "display_name", "create_uid",
        "write_uid", "company_id",
    ))

    @api.model
    def _tax_signature(self, tax):
        """What a tax does to the books and to every report, as one string:
        its computation, each repartition line's factor, account and tax
        grids, every stored scalar setting of the tax itself (which is where
        the statutory modules keep their own markers, such as the EC sales
        list code or a reverse-charge flag) and every record it points to
        (a source-tax pointer, the cash-basis account, the tax group),
        except the cosmetic and scoping ones. Fiscal positions and the
        taxes a tax replaces only say where Odoo offers it, so they are not
        part of it."""
        scalar = ("char", "selection", "boolean", "float", "integer",
                  "monetary")
        own = []
        for fname, field in tax._fields.items():
            if (not field.store or field.translate
                    or fname in self._CSSK_TAX_COSMETIC_FIELDS):
                continue
            if field.type in scalar:
                own.append((fname, tax[fname]))
            elif field.type == "many2one":
                own.append((fname, tax[fname].id or 0))
        own.append(("price_include", bool(tax.price_include)))
        legs = sorted(
            repr((rep.document_type, rep.repartition_type,
                  rep.factor_percent, rep.account_id.id or 0,
                  tuple(sorted(rep.tag_ids.ids)),
                  bool(rep.use_in_tax_closing)))
            for rep in (tax.invoice_repartition_line_ids
                        | tax.refund_repartition_line_ids))
        children = [self._tax_signature(child)
                    for child in tax.children_tax_ids.sorted("sequence")]
        return repr((sorted(own), legs, children))

    @api.model
    def _taxes_equivalent(self, taxes, others):
        """True when the two sets of taxes book and report a line the same
        way, although they are different records: a chart that splits a
        rate into service and goods taxes (Slovak "23%" vs "23% S"), or a
        renamed copy. Such a line is not wrong, so it is no finding: the
        rule is about taxes that change the books or a return. Compared as
        multisets of signature strings (values of mixed types do not
        order)."""
        if set(taxes.ids) == set(others.ids):
            return True
        if len(taxes) != len(others):
            return False
        return (Counter(self._tax_signature(t) for t in taxes.sudo())
                == Counter(self._tax_signature(t) for t in others.sudo()))

    @api.model
    def _rule_line_tax_overridden(self, company, date_from, date_to,
                                  records):
        """A product line whose taxes are not the ones Odoo proposes for its
        product under the document's fiscal position.

        Odoo's own computation decides (``_proposed_taxes``), so the rule
        cannot disagree with Odoo about the mapping. A difference means
        either a setting is wrong (the product's tax or the contact's fiscal
        position), and Odoo will keep proposing the wrong tax on every
        document until it is fixed, or the tax was overwritten by hand and
        Odoo's proposal was right. Either way the steps fix the setting, not
        the line.

        Judged only when the product carries a tax of its own for the
        document's side (sales tax on a sale, purchase tax on a bill). Odoo
        falls back to the account's default taxes otherwise, which is no
        opinion about the product, and on bills it is common: a generic
        product ("Services", "Material") without a purchase tax of its own
        on a bill read by AI extraction or from an e-invoice, whose taxes
        come from the supplier's document. Those would be noise. A generic
        product that does carry a purchase tax is judged, and on prod data
        that is where most of the bills' findings are (the EU services tax
        chosen by hand where the EU fiscal position maps the product's tax to
        the goods-acquisition one).

        Left alone too: lines without a product, lines with no tax at all
        (LINE_NO_TAX reports those, with steps of its own), down-payment
        lines (they copy the order's taxes, not the deposit product's), and
        companies that do not charge VAT.

        Judged against the settings as they are NOW: a posted document is
        compared with what Odoo would propose today, so a fiscal position or
        product tax changed after posting makes the older documents differ
        too (measured on prod data, 2026-12-01: a domestic fiscal position
        given a goods-tax mapping on 2026-11-22 made every earlier domestic
        sale of a service differ). That is the setting the rule is there to
        question, but it is why the sweep of an old period can be long.
        A tax that books and reports exactly like the proposed one
        (``_taxes_equivalent``: a chart's "23%" vs "23% S") is no finding,
        so moving the products to such a twin leaves the old documents
        alone.
        """
        out = []
        for move in self._documents(company, date_from, date_to, records):
            day = self._move_date(move)
            if not self._vat_payer_on(company, day):
                continue
            hits = []
            for line in self._product_lines(move):
                if not line.product_id or not line.tax_ids:
                    continue
                if "is_downpayment" in line._fields and line.is_downpayment:
                    continue
                proposed = self._proposed_taxes(line)
                if proposed is None or self._taxes_equivalent(
                        proposed, line.tax_ids):
                    continue
                hits.append((line, proposed))
            if not hits:
                continue
            out.append({
                "record": move, "partner": move.commercial_partner_id or None,
                "date": day,
                "severity": "warning",
                "desc": _("Tax differs from the one Odoo proposes"),
                "detail": _(
                    "From the product and the fiscal position Odoo proposes "
                    "another tax than the line carries:\n%s",
                    "\n".join(
                        _("• %(line)s: %(taxes)s, Odoo proposes %(proposed)s",
                          line=self._line_label(line),
                          taxes=self._tax_names(line.tax_ids),
                          proposed=self._tax_names(proposed))
                        for line, proposed in hits)),
                "facts": tuple(sorted(
                    (line.id, tuple(sorted(line.tax_ids.ids)),
                     tuple(sorted(proposed.ids)), line.product_id.id,
                     move.fiscal_position_id.id or 0)
                    for line, proposed in hits)),
            })
        return out

    # ------------------------------------------------------------------
    # PAYMENT_UNMATCHED — a payment left on the receivable / payable account
    # while the partner has an open invoice
    # ------------------------------------------------------------------
    @api.model
    def _unmatched_payment_lines(self, company, date_from, date_to, records):
        """Posted receivable / payable lines of bank statement lines and
        payments with something left unmatched."""
        Line = self.env["account.move.line"]
        domain = [("company_id", "=", company.id),
                  ("parent_state", "=", "posted"),
                  ("account_id.account_type", "in", (RECEIVABLE, PAYABLE)),
                  ("reconciled", "=", False),
                  ("amount_residual", "!=", 0.0),
                  "|", ("move_id.statement_line_id", "!=", False),
                  ("move_id.origin_payment_id", "!=", False)]
        if records is not None:
            if records._name != "account.move":
                return Line
            return Line.search(domain + [("move_id", "in", records.ids)])
        return Line.search(domain + [("date", ">=", date_from),
                                     ("date", "<=", date_to)])

    @api.model
    def _open_documents(self, company, partners):
        """``{(commercial partner, account type, sign): invoice lines}`` of
        the partners' open posted invoices and bills (what is left on their
        receivable / payable lines)."""
        Line = self.env["account.move.line"]
        if not partners:
            return {}
        lines = Line.search([
            ("company_id", "=", company.id),
            ("parent_state", "=", "posted"),
            ("move_id.move_type", "in", SALE_TYPES + PURCHASE_TYPES),
            ("account_id.account_type", "in", (RECEIVABLE, PAYABLE)),
            ("reconciled", "=", False),
            ("amount_residual", "!=", 0.0),
            ("partner_id", "child_of", partners.ids),
        ])
        out = {}
        for line in lines:
            key = (line.partner_id.commercial_partner_id,
                   line.account_id.account_type,
                   1 if line.amount_residual > 0 else -1)
            out.setdefault(key, Line)
            out[key] |= line
        return out

    @api.model
    def _rule_payment_unmatched(self, company, date_from, date_to, records):
        """A payment or bank statement line whose receivable or payable line
        is left (wholly or partly) unmatched while the same partner has an
        open invoice or bill it could be matched with.

        The accountant: the bank line is booked to 311 / 321 without the
        document, and the partner ledger does not agree; Odoo 19's automatic
        matching does it when a payment is not the full amount. Matching
        part of an invoice is right (the rest stays open on the invoice);
        leaving the payment beside it is the error.

        Judged: posted receivable / payable lines of a move that comes from
        a bank statement line or a payment, not fully reconciled, dated in
        the period, against the partner's open posted invoices and bills on
        the same kind of account with the opposite sign (a customer's
        payment against what the customer owes). Such a line without any
        partner is reported always: no partner ledger can show it.

        Left alone: a payment with nothing open to match (an advance before
        the invoice, an overpayment to be refunded). Not distinguishable,
        and so a sweep rule: an advance for another order of a partner who
        also has an unrelated open invoice.
        """
        lines = self._unmatched_payment_lines(company, date_from, date_to,
                                              records)
        if not lines:
            return []
        partners = lines.partner_id.commercial_partner_id
        open_docs = self._open_documents(company, partners)
        by_move = {}
        for line in lines:
            partner = line.partner_id.commercial_partner_id
            if not partner:
                by_move.setdefault(line.move_id, []).append((line, None))
                continue
            key = (partner, line.account_id.account_type,
                   -1 if line.amount_residual > 0 else 1)
            docs = open_docs.get(key)
            if docs:
                by_move.setdefault(line.move_id, []).append((line, docs))
        out = []
        for move, hits in by_move.items():
            parts = []
            for line, docs in hits:
                amount = line.company_currency_id.round(
                    abs(line.amount_residual))
                if docs is None:
                    parts.append(_(
                        "• %(account)s: %(amount)s unmatched, without a "
                        "partner", account=line.account_id.display_name,
                        amount=amount))
                    continue
                names = docs.move_id.sorted("date").mapped("name")
                shown = ", ".join(names[:3]) + (", …" if len(names) > 3
                                                else "")
                parts.append(_(
                    "• %(account)s: %(amount)s unmatched, while %(partner)s "
                    "has open documents: %(docs)s",
                    account=line.account_id.display_name, amount=amount,
                    partner=line.partner_id.commercial_partner_id.display_name,
                    docs=shown))
            partner = hits[0][0].partner_id.commercial_partner_id
            out.append({
                "record": move, "partner": partner or None,
                "date": move.date,
                "severity": "warning",
                "desc": _("Payment not matched with the invoice"),
                "detail": _(
                    "The payment sits on the receivable or payable account "
                    "instead of being matched with the document it pays, so "
                    "the partner ledger does not agree:\n%s",
                    "\n".join(parts)),
                "facts": tuple(sorted(
                    (line.id,
                     line.company_currency_id.round(line.amount_residual),
                     docs is None) for line, docs in hits)),
            })
        return out
