import logging
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = "account.move"

    cssk_vat_deduction_date = fields.Date(
        string="VAT period declared",
        copy=False,
        index=True,
        help="Period in which the input-VAT deduction is exercised, when that "
        "differs from the accounting date. CZ § 73 and the SK equivalent allow "
        "the deduction to be claimed later than the supply — typically in the "
        "period the document is received — and the return must then report it "
        "in that later period.\n\n"
        "Also honoured on the OUTPUT side, where it names the period a supply "
        "was actually declared in rather than its tax point — a § 42 "
        "correction is declared when the corrective document reaches the "
        "customer, and a document entered late is declared in the period of "
        "entry. Empty is the normal case there and the tax point governs, so "
        "a document raised in Odoo behaves exactly as before.\n\n"
        "Leave empty for the normal case, where a bill is booked in the period "
        "it is claimed: the accounting date is then used. It matters for "
        "documents booked in one period and claimed in another, and for "
        "accounting history imported from a system that records the two dates "
        "separately.",
    )

    # ------------------------------------------------------------------
    # Slovak sales: an empty taxable supply date becomes the invoice date
    # ------------------------------------------------------------------
    #: Receipts are left out: they carry no § 74 contents of their own.
    CSSK_SUPPLY_DATE_FILL_TYPES = ("out_invoice", "out_refund")

    @api.depends("country_code", "move_type")
    def _compute_taxable_supply_date_placeholder(self):
        """Say on the draft what confirming will do with an empty date."""
        super()._compute_taxable_supply_date_placeholder()
        for move in self:
            if (move.country_code == "SK"
                    and move.move_type in self.CSSK_SUPPLY_DATE_FILL_TYPES):
                move.taxable_supply_date_placeholder = _("Invoice Date")

    # ------------------------------------------------------------------
    # Slovak sales: booked on the day of supply
    # ------------------------------------------------------------------
    def _get_accounting_date_source(self):
        """Book a Slovak customer invoice on its taxable supply date.

        An accounting case happens on the day the supply is fulfilled (§ 2
        ods. 1 of the opatrenie 23054/2002-92) and belongs to the period it
        relates to (§ 3 ods. 1 of Act 431/2002). Core does this for CZ, DE,
        PL, BG and SI; its ``l10n_sk`` only shows the field, so a November
        supply invoiced in December was December revenue.

        Core calls this both while drafting and when a lock date moves the
        document on posting, so a locked period still wins.
        """
        self.ensure_one()
        if self._cssk_books_on_supply_date():
            return self.taxable_supply_date
        return super()._get_accounting_date_source()

    def _cssk_books_on_supply_date(self):
        """Whether the taxable supply date decides the accounting date.

        Not on vendor bills: there it may name the period of the deduction
        (``res.company.cssk_vat_claim_period_basis``).

        Not where the supply comes AFTER the invoice, unlike in core's other
        countries: with an accounting date ahead of today, *Confirm* only
        schedules the document, and an invoice issued on the 5th for a supply
        on the 31st would stay a draft without a number until then.
        """
        self.ensure_one()
        supplied = self.taxable_supply_date
        company = self.company_id
        since = company.cssk_accounting_date_from_supply_since
        return bool(
            supplied
            and self.country_code == "SK"
            and self.move_type in self.CSSK_SUPPLY_DATE_FILL_TYPES
            and company.cssk_accounting_date_from_supply
            and (not since or supplied >= since)
            and supplied <= (self.invoice_date
                             or fields.Date.context_today(self)))

    def _cssk_fill_supply_date(self, soft=True):
        """Give Slovak customer invoices and credit notes about to be posted
        the invoice date as their taxable supply date, where none was entered.

        § 74 ods. 1 písm. d) ZDPH asks for the date of supply only where it
        differs from the issue date, so an empty field already MEANS the issue
        date. Writing it down makes that assumption visible on the document
        and in the lists. 19.0's ``l10n_sk`` leaves the field empty; 20.0
        defaults it while drafting, which keeps a stale date when the invoice
        date moves afterwards. Here the invoice date is final.

        Left empty:

        * vendor bills, where the date may decide the period of the deduction
          (``res.company.cssk_vat_claim_period_basis``);
        * a document whose accounting date is, or is about to be moved by a
          lock date to, another month than its invoice date. An empty date
          reports it in the period of the accounting date; filling it in would
          take it out of the open return and put it in a closed one, unseen.
        * a future document that ``soft`` posting only schedules: it is filled
          when it is posted.

        The accounting date and the currency rate are protected: both are
        computed from this field among others, and a value entered by hand
        must survive.
        """
        today = fields.Date.context_today(self)
        for move in self:
            if (move.country_code != "SK"
                    or move.move_type not in self.CSSK_SUPPLY_DATE_FILL_TYPES
                    or move.state != "draft"
                    or move.taxable_supply_date):
                continue
            # Core sets an empty invoice date to today in the same call, and
            # the accounting date with it.
            supply_date = move.invoice_date or today
            if move.invoice_date:
                if soft and move.date > today:
                    continue
                if (move.date.year, move.date.month) != (
                        supply_date.year, supply_date.month):
                    continue
            if move._get_violated_lock_dates(
                    supply_date, move._affect_tax_report()):
                continue
            protected = [self._fields["date"],
                         self._fields["invoice_currency_rate"]]
            with self.env.protecting(protected, move):
                move.with_context(
                    skip_is_manually_modified=True,
                ).taxable_supply_date = supply_date

    def _post(self, soft=True):
        self._cssk_fill_supply_date(soft=soft)
        return super()._post(soft=soft)

    def _cssk_rate_date(self):
        """The date whose VAT rates governed this document.

        **Not the period date, and the difference is the whole point.**
        ``_cssk_period_move_ids`` answers "which period reports this", and on
        the input side that is deliberately the date the deduction is
        *exercised* — which CZ § 73 and the SK equivalent allow to be months
        after the supply, and therefore, at a rate change, in a different rate
        regime. The RATE is fixed when the tax point arises: a supply of
        December 2024 is taxed at 20 % however late the deduction is claimed.

        So this reads the tax point where the document records one and the
        accounting date otherwise, and it deliberately ignores
        ``cssk_vat_deduction_date`` — that field names a period, never a rate.
        Feeding the period date into a rate lookup would misrate exactly the
        documents that straddle a rate change, which are the only ones where
        any of this matters.

        Unlike ``CSSK_TAX_POINT_MOVE_TYPES``, no move type is excluded here.
        That constant exists because the period basis differs between output
        and input; the rate does not — the supply date determines it on both
        sides, so a vendor bill that records one is rated by it.

        ``taxable_supply_date`` is core in Odoo 19 but came from the country
        modules in 18.0, so its presence is checked rather than assumed.
        """
        self.ensure_one()
        return self._cssk_supply_date() or self.date

    def _cssk_supply_date(self):
        """The date the supply was made, or nothing where none is recorded.

        Ordinarily the tax point. The exception is a received document of a
        company that keeps the VAT PERIOD of its bills in the taxable supply
        date (``res.company.cssk_vat_claim_period_basis``): there that field
        says which return claims the deduction, which may be a period the
        supply was not made in, and the supply itself is recorded in the
        delivery date. So the delivery date is what a control statement prints
        as dátum dodania / DUZP and what a rate lookup reads.

        An advance tax document is left on its tax point: that is the day the
        advance was paid, which is the date the statement wants, and its
        delivery date — where anything fills one in — is the later delivery of
        the goods. The flag belongs to ``purchase_order_advance_invoice``,
        which this module does not depend on, hence the ``getattr``.

        ``taxable_supply_date`` is core in Odoo 19 but came from the country
        modules in 18.0, so its presence is checked rather than assumed.
        """
        self.ensure_one()
        tax_point = (self.taxable_supply_date
                     if "taxable_supply_date" in self._fields else False)
        if (self.company_id.cssk_vat_claim_period_basis == "tax_point"
                and self.is_purchase_document(include_receipts=True)
                and "delivery_date" in self._fields
                and self.delivery_date
                and not getattr(self, "is_advance_purchase_tax_document", False)):
            return self.delivery_date
        return tax_point

    #: Slack around the dates the period rule can possibly key on, for the
    #: candidate search only. One statutory period either side is enough once
    #: the anchors below are right; it was 400 days forward when the anchor was
    #: the tax point alone, which made the search drag in a year of filings and
    #: ask each of them a question costing several full-table move searches.
    CSSK_FOOTPRINT_WINDOW = 62      # days

    #: Refuse to expand rather than grind. Reached only if the anchors are
    #: wrong or a company files far more often than any statute requires, and a
    #: silent partial answer here would read as "not on any filing".
    CSSK_FOOTPRINT_MAX_CANDIDATES = 40

    def _cssk_footprint_anchor_dates(self):
        """Every date the period rule can key on for this document.

        Not one date, because the rule does not use one. ``_cssk_period_move_ids``
        reads the tax point for the output side, the accounting date for the
        claim side, and ``cssk_vat_deduction_date`` in preference to either
        where it is set — which is exactly the case that puts a December supply
        on a March return. Anchoring the candidate window on the tax point
        alone therefore missed late-claimed documents unless the window was
        stretched to a year, so it takes all three and spans them.
        """
        self.ensure_one()
        tax_point = (self.taxable_supply_date
                     if "taxable_supply_date" in self._fields else False)
        dates = {d for d in (tax_point, self.date,
                             self.cssk_vat_deduction_date) if d}
        return (min(dates), max(dates)) if dates else (None, None)

    def _cssk_footprint_filings(self, res_model):
        """Filings of ``res_model`` that actually report this document.

        **Asks the filing, rather than deciding here.** Which period reports a
        document is not a date comparison: the basis differs between the
        output and the input side, a deduction may be exercised periods after
        the supply, and ``cssk_vat_deduction_date`` overrides the tax point on
        both sides. ``_cssk_period_move_ids`` on the submission mixin is the
        one implementation of that rule, and restating it here would make this
        a second reader of it — the exact failure that has already cost this
        codebase a VAT-return footprint that reported no DPH row at all, and
        that the tag-formula parser's own docstring warns about ("ONE parser
        for the grammar, because two read it… They had drifted").

        So the date window is a pre-filter and nothing more: it decides which
        filings are worth ASKING, and each one then answers for itself. That
        asking is not free — each answer costs two or three searches over
        account.move and materialises every move id in the period — so the
        window is kept tight by anchoring it on the dates the rule can
        actually key on rather than by guessing generously.
        """
        self.ensure_one()
        if res_model not in self.env:
            return self.env["account.move"].browse()
        Model = self.env[res_model]
        if not hasattr(Model, "_cssk_period_move_ids"):
            return Model.browse()
        lo, hi = self._cssk_footprint_anchor_dates()
        if not lo:
            return Model.browse()
        slack = timedelta(days=self.CSSK_FOOTPRINT_WINDOW)
        candidates = Model.search(
            [("company_id", "=", self.company_id.id),
             ("date_to", ">=", lo - slack), ("date_from", "<=", hi + slack)],
            limit=self.CSSK_FOOTPRINT_MAX_CANDIDATES + 1)
        if len(candidates) > self.CSSK_FOOTPRINT_MAX_CANDIDATES:
            _logger.warning(
                "cssk footprint: %s has more than %d candidate %s filings "
                "around %s; not resolving, the link is left blank rather than "
                "answered from part of the set.",
                self.name, self.CSSK_FOOTPRINT_MAX_CANDIDATES, res_model, lo)
            return Model.browse()
        hit = Model.browse()
        for filing in candidates:
            move_ids = filing._cssk_period_move_ids(
                filing.company_id, filing.date_from, filing.date_to)
            if self.id in set(move_ids):
                hit |= filing
        return hit

    cssk_footprint_on_drafts = fields.Boolean(
        related="company_id.cssk_footprint_on_drafts")

    def _cssk_footprint_shown(self):
        """A posted document always has a footprint; a draft only where its
        company asks for the preview. A cancelled one feeds nothing."""
        self.ensure_one()
        return self.state == "posted" or (
            self.state == "draft" and self.company_id.cssk_footprint_on_drafts)

    def action_cssk_statutory_footprint(self):
        """Reverse drill: list the statutory report rows this document feeds,
        aggregated over its journal items and de-duplicated.

        On a draft it is a PREVIEW. The contributors get the context key
        ``cssk_footprint_preview``, so a rule that is otherwise kept to posted
        items can answer for the draft as it stands (the control-statement
        section is the one that needs it). No filing is SEARCHED for: every
        filing reads posted documents, so the answer would always be none.
        A filing a contributor names itself is kept: a document reset to
        draft can still sit on an Intrastat declaration made before.
        """
        self.ensure_one()
        if not self._cssk_footprint_shown():
            raise UserError(_(
                "The statutory footprint is shown for posted documents, and "
                "for drafts where Settings allow the preview."))
        preview = self.state == "draft"
        seen = set()
        rows = []
        resolved = {}
        lines = (self.line_ids.with_context(cssk_footprint_preview=True)
                 if preview else self.line_ids)
        for line in lines:
            for fp in line._cssk_statutory_footprint():
                key = (fp["form"], fp["code"])
                if key in seen:
                    continue
                seen.add(key)
                vals = {"form": fp["form"], "code": fp["code"],
                        "name": fp.get("name", "")}
                # ``res_model`` is OPTIONAL in the footprint contract. A
                # contributor that does not supply it produces a row with no
                # filing link and nothing else changes — which is what keeps
                # this from being a breaking change across six modules that
                # have drifted from each other before.
                res_model = fp.get("res_model")
                if res_model and fp.get("res_id"):
                    # A contributor that reached the row THROUGH the filing
                    # already knows which one. Resolving it again would be
                    # both wasted work and a chance to disagree with it.
                    record = self.env[res_model].browse(fp["res_id"])
                    vals.update(filing_res_model=res_model,
                                filing_res_id=record.id, filing_count=1,
                                filing_name=record.display_name)
                elif res_model and not preview:
                    if res_model not in resolved:
                        resolved[res_model] = self._cssk_footprint_filings(
                            res_model)
                    filings = resolved[res_model]
                    vals.update(
                        filing_res_model=res_model,
                        filing_count=len(filings),
                        filing_res_id=filings.id if len(filings) == 1 else 0,
                        filing_name=(
                            filings.display_name if len(filings) == 1
                            else _("%s filings cover this period",
                                   len(filings)) if filings else False),
                    )
                rows.append((0, 0, vals))
        wizard = self.env["cssk.statutory.footprint.wizard"].create({
            "move_id": self.id, "is_preview": preview, "line_ids": rows})
        return {
            "type": "ir.actions.act_window",
            "name": (_("Statutory footprint (preview) — %s") if preview
                     else _("Statutory footprint — %s")) % (
                # A draft has no number yet: "Draft Invoice" says more
                # than an empty title.
                self.name if self.name and self.name != "/"
                else self.display_name),
            "res_model": "cssk.statutory.footprint.wizard",
            "res_id": wizard.id,
            "view_mode": "form",
            "target": "new",
        }

    # NB: the CZ/SK payment symbols (VS/KS/SS) historically lived here; they
    # moved to the dedicated l10n_cssk_payment_symbols module, which also owns
    # their validation, credit-note policy and statement-line counterparts.
    # Core no longer depends on it: a module that uses the symbols declares
    # l10n_cssk_payment_symbols itself.
