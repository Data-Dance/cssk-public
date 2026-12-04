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
        (``_is_advance_deduction``), and lines on a receivable or payable
        account (a set-off). PURCHASE_EU_NO_SELF_ASSESSMENT
        may report the same line of an EU supplier's bill in the sweep, with
        its own reason.
        """
        out = []
        for move in self._documents(company, date_from, date_to, records):
            day = self._move_date(move)
            if not self._vat_payer_on(company, day):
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
                if proposed is None or set(proposed.ids) == set(
                        line.tax_ids.ids):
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
