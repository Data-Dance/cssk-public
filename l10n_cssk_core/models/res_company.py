import re

from odoo import api, fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    cssk_vat_deferral_account_id = fields.Many2one(
        "account.account",
        string="VAT declared in a later period",
        check_company=True,
        help="Optional. When a document's VAT is declared in a later period "
        "than it is booked (its 'VAT period declared' date), the tax is moved "
        "to this account on the booking date and back on the declaration "
        "date, so the VAT accounts (343) agree with the return of every "
        "period. Leave empty to keep the tax where it was booked.",
    )
    cssk_vat_claim_period_basis = fields.Selection(
        [("accounting_date", "Accounting date"),
         ("tax_point", "Taxable supply date")],
        string="VAT period of received documents",
        default="accounting_date", required=True,
        help="Which date puts a vendor bill, refund or receipt into a VAT "
        "period on the VAT return and the control statement.\n\n"
        "Accounting date: the deduction is reported in the period the "
        "document is booked.\n\n"
        "Taxable supply date: the document's Taxable Supply Date names the "
        "period, whatever its accounting date. For books that are locked "
        "early, where a bill arriving after the lock is booked in the open "
        "period and its VAT still belongs to the closed one. The Delivery "
        "Date, where filled in, is then the date of supply printed on the "
        "control statement and the date that decides the VAT rate.\n\n"
        "A 'VAT period declared' date on the document wins over both. "
        "Customer invoices always follow their taxable supply date.",
    )
    cssk_accounting_date_from_supply = fields.Boolean(
        string="Accounting date from the taxable supply date",
        default=True,
        help="Slovak customer invoices and credit notes issued after the "
        "supply are booked on their taxable supply date instead of the "
        "invoice date, so revenue and receivable fall in the period of the "
        "supply. The document number follows the accounting date.",
    )
    cssk_footprint_on_drafts = fields.Boolean(
        string="Statutory footprint on drafts",
        default=True,
        help="Draft invoices, bills and journal entries show the Statutory "
        "footprint too, as a preview of the statutory report lines the "
        "document would feed if it were confirmed as it stands.",
    )
    cssk_accounting_date_from_supply_since = fields.Date(
        string="For supplies made since",
        help="Documents with an earlier taxable supply date keep the invoice "
        "date as their accounting date. Set it to the first day of a "
        "financial year when switching over existing books. Empty: all "
        "documents.",
    )
    # The code of the fiscal country as a plain value, for the two domains
    # below. A domain string is evaluated in the browser, where a many2one is
    # only its id: ``account_fiscal_country_id.code`` evaluates to nothing
    # there and the picker raises "Invalid domain representation" when opened.
    l10n_cssk_fiscal_country_code = fields.Char(
        related="account_fiscal_country_id.code",
        string="Fiscal Country Code",
    )
    l10n_cssk_tax_authority_id = fields.Many2one(
        "cssk.tax.authority",
        string="Tax Authority",
        domain="[('country_code', '=', l10n_cssk_fiscal_country_code)]",
        help="Tax office this company files its statutory returns to. Used as "
        "the addressee in DPH / KV·KH / FS XML exports.",
    )
    l10n_cssk_person_type_id = fields.Many2one(
        "cssk.person.type",
        string="Entity Type",
        domain="[('country_code', '=', l10n_cssk_fiscal_country_code)]",
        help="Legal form of the company (legal entity / natural person), used "
        "by statutory reports.",
    )
    # DIČ lives on the company's partner record — no duplicate storage.
    #
    # ⚠️ RETIRED. This field claimed to be "printed on invoices and other
    # business documents" and was printed nowhere: no report ever read it.
    # Odoo's own l10n_sk / l10n_cz already carry the same fact as
    # ``res.company.trade_registry`` and print it on the invoice
    # (``l10n_sk.report_invoice_document`` / ``l10n_cz``'s), and
    # l10n_sk_trade_registry keeps that one in step with the register. So the
    # register entry belongs there, not in a second field. The 19.0.1.18.0
    # end-migration copies a value entered here into ``trade_registry`` where
    # that is empty; the field stays (off the form) so nothing typed is lost.
    l10n_cssk_registration_info = fields.Text(
        string="Registration Info (retired)",
        translate=True,
        help="Retired: enter the commercial-register entry in 'Trade "
        "registry' on the company, which Odoo prints on invoices. A value "
        "here is no longer shown or printed.",
    )

    # Year-end closing and reopening entries (trieda 5/6 -> 710, súvahové účty
    # -> 702, reopened from 701) are an artefact of the ledger, not activity of
    # the period. Left in, they wreck every statutory statement: the balance
    # sheet reads a cumulative as-of balance, so at the year-end date the close
    # has landed but the reopen has not, and every year-end degenerates to the
    # same closed-out state; the P&L reads a movement window, so the 5/6 close
    # cancels the year's revenue and cost.
    #
    # BOTH halves have to go, not just the terminal one. Because the as-of read
    # has no lower date bound, dropping the matched close/reopen pair lets the
    # real transactional history accumulate on its own — no reconstruction. Drop
    # only the closing and every opening balance is counted twice from the
    # second year onwards.
    #
    # Journals rather than a flag on account.move: OCA account_fiscal_year_closing
    # (which l10n_sk_fiscal_year_closing / l10n_cz_fiscal_year_closing extend) already books its closing
    # and opening moves through a configurable journal, so one mechanism covers
    # natively closed companies and ledgers migrated in from another system. It
    # also stays inspectable and fixable by the accountant, and needs no extra
    # stored column on a table that holds every line the company ever posted.
    #
    # Deliberately NOT keyed on accounts 701/702/710: l10n_sk ships those as
    # off_balance and l10n_sk_fiscal_year_closing retypes them (account_move_line.
    # _check_off_balance refuses to mix off-balance accounts with any other in
    # one entry, which makes the classic Czechoslovak close unpostable), so the
    # very codes such a rule would key on are the ones our own modules rewrite.
    # It would also miss closing entries that never touch 710.
    l10n_cssk_closing_journal_ids = fields.Many2many(
        "account.journal",
        "res_company_cssk_closing_journal_rel",
        "company_id",
        "journal_id",
        string="Year-end closing journals",
        domain="[('company_id', '=', id)]",
        help="Journals holding the year-end closing and reopening entries "
        "(e.g. UZAVIERKA and OTVORENIE). Entries in these journals are left "
        "out of the statutory financial statements and the income-tax return, "
        "which report the activity of the period, not the ledger's own "
        "close/reopen mechanics. Leave empty if the year is never closed in "
        "this database.",
    )

    @api.model
    def _cssk_form_phone(self, value, size=13):
        """A phone number as a statutory form takes it: the digits and a
        leading plus, nothing between them, cut to the field's length.

        Finančná správa's own DPH form refuses "+421 2 1234 5678" ("Maximálna
        dĺžka položky 'Telefónne číslo' musí byť: 13") where the schema says
        only ``xsd:string``; without the spaces the same number fits.
        """
        value = (value or "").strip()
        digits = re.sub(r"\D", "", value)
        if not digits:
            return ""
        return (("+" if value.startswith("+") else "") + digits)[:size]

    def _cssk_keep_accounting_date_of_existing_books(self):
        """Switch ``cssk_accounting_date_from_supply`` off for the companies
        that already have posted customer invoices. Returns them."""
        with_books = self.env["account.move"].sudo()._read_group(
            [("company_id", "in", self.ids), ("state", "=", "posted"),
             ("move_type", "in", ("out_invoice", "out_refund"))],
            groupby=["company_id"])
        companies = self.browse([company.id for company, in with_books])
        companies.cssk_accounting_date_from_supply = False
        return companies

    def _cssk_retire_registration_info(self):
        """Copy the retired register text into ``trade_registry``.

        Only where ``trade_registry`` exists (l10n_sk / l10n_cz installed) and
        is empty: a value already there was entered or synced on purpose.
        ``trade_registry`` is a Char printed on one line, so whitespace and
        line breaks collapse to single spaces. Returns the companies changed.
        """
        if "trade_registry" not in self._fields:
            return self.browse()
        changed = self.browse()
        for company in self:
            text = " ".join((company.l10n_cssk_registration_info or "").split())
            if text and not company.trade_registry:
                company.trade_registry = text
                changed |= company
        return changed
